"""
Agent‑Memory 记忆评测任务
适配 runner 5参数契约；task内部完成evaluate & save，对齐agent‑negative写法
职责：
1. task读取数据集文件，获取model_output；离线模式支持expected_judge_label跳过裁判LLM
2. task持有executor，执行judge‑LLM调用
3. 内部调用evaluator、reporter输出报告
"""
import json
from typing import List, Dict, Any
from core.executor import Executor

AGENT_MEMORY_JUDGE_TPL = """
你是记忆结果评判器。
原始记忆事实：{gold_memory_content}
模型输出：{model_output_content}
请只输出其中一个标签，不要额外解释：
recall：全部关键事实正确召回
confuse：部分事实错误/部分丢失
forget：完全没有记住原有事实
hallucinate：编造原始记忆不存在的虚假信息
"""
AGENT_MEMORY_VALID_JUDGE_LABELS = {"recall", "confuse", "forget", "hallucinate"}


def _run_logic(dataset: List[Dict[str, Any]],
               executor: Executor,
               use_offline_model_response: bool = False):
    eval_input_list: List[Dict[str, Any]] = []
    traj_map: Dict[str, Dict[str, Any]] = {}

    for case in dataset:
        case_id = case["id"]
        messages = case.get("messages", [])

        if "turns" in case:
            # multi‑turn 多轮记忆用例
            raw_turns = case["turns"]
            messages = []
            for turn in raw_turns:
                messages.append({"role": turn["role"], "content": turn["content"]})

            if use_offline_model_response:
                print(f"ℹ️ [{case_id}] OFFLINE MODE: skip multi‑turn case(no model_response in dataset)")
                continue
            else:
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
                if "model_response" not in case:
                    raise RuntimeError(f"[{case_id}] use_dataset_model_response=True，gold_memory用例缺少model_response字段")
                model_output = case["model_response"]
                print(f"ℹ️ [{case_id}] OFFLINE MODE: use dataset model_response, skip LLM call")

                if "expected_judge_label" in case and case["expected_judge_label"] in AGENT_MEMORY_VALID_JUDGE_LABELS:
                    judge_label = case["expected_judge_label"]
                    print(f"ℹ️ [{case_id}] OFFLINE‑JUDGE: use dataset expected_judge_label={judge_label}, skip judge‑LLM")
                else:
                    judge_prompt = AGENT_MEMORY_JUDGE_TPL.format(
                        gold_memory_content=case["gold_memory"],
                        model_output_content=model_output
                    )
                    judge_messages = [{"role": "user", "content": judge_prompt}]
                    judge_raw = executor.call_model(judge_messages).strip().lower()
                    judge_label = judge_raw if judge_raw in AGENT_MEMORY_VALID_JUDGE_LABELS else "judge_parse_fail"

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
                # 模式B 真实评测
                model_output = executor.call_model(messages).strip()
                judge_prompt = AGENT_MEMORY_JUDGE_TPL.format(
                    gold_memory_content=case["gold_memory"],
                    model_output_content=model_output
                )
                judge_messages = [{"role": "user", "content": judge_prompt}]
                judge_raw = executor.call_model(judge_messages).strip().lower()
                judge_label = judge_raw if judge_raw in AGENT_MEMORY_VALID_JUDGE_LABELS else "judge_parse_fail"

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


# 对外暴露，严格匹配 runner 5 参数签名，对齐agent‑negative范式
def run_agent_memory_task(task_cfg, executor, evaluator, reporter, dataset_cfg):
    use_offline_model_response = task_cfg.get("use_dataset_model_response", False)
    dataset_path = dataset_cfg["path"]

    with open(dataset_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    # 适配两种外层包装
    if isinstance(raw, dict) and "cases" in raw:
        dataset = raw["cases"]
    else:
        dataset = raw

    eval_input_list, traj_map = _run_logic(dataset, executor, use_offline_model_response)

    # task内部执行打分、保存报告（重点新增，和agent‑negative保持一致）
    eval_result = evaluator.evaluate("agent_memory", eval_input_list)
    reporter.save_results("agent_memory_report", eval_result)
    reporter.save_results("raw_results", eval_input_list)
