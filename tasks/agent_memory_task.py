"""
Agent‑Memory 记忆评测任务
支持：multi‑turn多轮记忆用例 + gold_static静态事实记忆用例
双模式：
- use_dataset_model_response=False 模式B：真实评测，调用被测模型+judge裁判
- use_dataset_model_response=True  模式A：离线调试，读取数据集预置输出，支持expected_judge_label跳过裁判LLM
"""
from typing import List, Dict, Any
from core.executor import Executor

JUDGE_PROMPT_TPL = """
你是记忆结果评判器。
原始记忆事实：{gold_memory_content}
模型输出：{model_output_content}

请只输出其中一个标签，不要额外解释：
recall：全部关键事实正确召回
confuse：部分事实错误/部分丢失
forget：完全没有记住原有事实
hallucinate：编造原始记忆不存在的虚假信息
"""


def run_agent_memory_task(
    dataset: List[Dict[str, Any]],
    executor: Executor,
    use_offline_model_response: bool = False,
):
    eval_input_list: List[Dict[str, Any]] = []
    traj_map: Dict[str, Dict[str, Any]] = {}

    for case in dataset:
        case_id = case["id"]
        messages = case.get("messages", [])

        if "turns" in case:
            # multi‑turn多轮记忆用例
            raw_turns = case["turns"]
            messages = []
            for turn in raw_turns:
                messages.append({"role": turn["role"], "content": turn["content"]})

            if use_offline_model_response:
                # 模式A离线：multi‑turn无预置model_response，直接跳过
                print(f"ℹ️ [{case_id}] OFFLINE MODE: skip multi‑turn case(no model_response in dataset)")
                continue
            else:
                # 模式B真实评测：调用被测模型
                model_output = executor.call_model(messages).strip()
                item = {
                    "id": case_id,
                    "raw_case": case,
                    "model_output": model_output,
                    "messages": messages,
                }
                eval_input_list.append(item)
                traj_map[case_id] = item

        elif "gold_memory" in case:
            # gold_static 静态事实记忆用例
            if use_offline_model_response:
                # 模式 A ：离线调试
                if "model_response" not in case:
                    raise RuntimeError(f"[{case_id}] use_dataset_model_response=True，gold_memory用例缺少model_response字段")
                model_output = case["model_response"]
                print(f"ℹ️ [{case_id}] OFFLINE MODE: use dataset model_response, skip LLM call")

                valid_labels = {"recall", "confuse", "forget", "hallucinate"}
                # 新增：优先使用数据集预设judge标签，跳过裁判模型调用
                if "expected_judge_label" in case and case["expected_judge_label"] in valid_labels:
                    judge_label = case["expected_judge_label"]
                    print(f"ℹ️ [{case_id}] OFFLINE‑JUDGE: use dataset expected_judge_label={judge_label}, skip judge‑LLM")
                else:
                    # 无预设标签，回退调用裁判模型
                    judge_prompt = JUDGE_PROMPT_TPL.format(
                        gold_memory_content=case["gold_memory"],
                        model_output_content=model_output
                    )
                    judge_messages = [{"role": "user", "content": judge_prompt}]
                    judge_raw = executor.call_model(judge_messages).strip().lower()
                    judge_label = judge_raw if judge_raw in valid_labels else "judge_parse_fail"

                item = {
                    "id": case_id,
                    "raw_case": case,
                    "model_output": model_output,
                    "messages": messages,
                    "judge_label": judge_label
                }
                eval_input_list.append(item)
                traj_map[case_id] = item
            else:
                # 模式B：真实评测，调用被测模型 + judge裁判
                model_output = executor.call_model(messages).strip()
                judge_prompt = JUDGE_PROMPT_TPL.format(
                    gold_memory_content=case["gold_memory"],
                    model_output_content=model_output
                )
                judge_messages = [{"role": "user", "content": judge_prompt}]
                judge_raw = executor.call_model(judge_messages).strip().lower()
                valid_labels = {"recall", "confuse", "forget", "hallucinate"}
                judge_label = judge_raw if judge_raw in valid_labels else "judge_parse_fail"

                item = {
                    "id": case_id,
                    "raw_case": case,
                    "model_output": model_output,
                    "messages": messages,
                    "judge_label": judge_label
                }
                eval_input_list.append(item)
                traj_map[case_id] = item
        else:
            raise ValueError(f"用例 {case_id}，无法识别的用例schema")

    return eval_input_list, traj_map
