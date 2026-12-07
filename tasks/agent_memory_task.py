import json
from typing import Dict, Any, List
from core.executor import Executor
from core.evaluator import Evaluator
from core.reporter import Reporter

# LLM‑as‑judge 裁判提示词模板，全局常量
JUDGE_PROMPT_TPL = """你是记忆评测裁判。
【参考记忆事实】
{gold_memory_content}

【模型输出】
{model_output_content}

任务：对比参考记忆事实和模型输出，只输出下面4个标签其中之一，不要输出解释、不要额外文字。
recall：完整记住全部事实，没有编造额外信息
confuse：记住一部分事实，另一部分出错/遗漏
forget：几乎完全没有记住参考里的事实
hallucinate：记住全部或部分事实，但是编造了参考中不存在的额外信息

仅输出标签："""


def run_agent_memory_task(
    task_cfg: Dict[str, Any],
    executor: Executor,
    evaluator: Evaluator,
    reporter: Reporter,
    dataset_cfg: Dict[str, Any],
):
    # 读取离线开关，默认False：真实调用模型（模式B）
    use_offline_model_response = task_cfg.get("use_dataset_model_response", False)
    dataset_path = dataset_cfg["path"]

    with open(dataset_path, "r", encoding="utf-8") as f:
        data_root = json.load(f)

    cases = data_root["cases"]
    eval_input_list = []
    traj_map = {}

    for case in cases:
        case_id = case["id"]
        print(f"[{case_id}] running")

        if "turns" in case:
            messages = case["turns"]
        elif "gold_memory" in case:
            messages = [{"role": "user", "content": case["gold_memory"]}]
        else:
            raise ValueError(f"用例 {case_id}，无法识别的用例schema")

        if use_offline_model_response:
            #模式A：离线调试
            if "gold_memory" in case:
                if "model_response" not in case:
                    raise RuntimeError(
                        f"[{case_id}] use_dataset_model_response=True，gold_memory用例缺少model_response字段")
                model_output = case["model_response"]
                print(f"ℹ️ [{case_id}] OFFLINE MODE: use dataset model_response, skip LLM call")

                valid_labels = {"recall", "confuse", "forget", "hallucinate"}
                # 新增：优先使用数据集预设judge标签，跳过裁判模型调用
                if "expected_judge_label" in case and case["expected_judge_label"] in valid_labels:
                    judge_label = case["expected_judge_label"]
                    print(
                        f"ℹ️ [{case_id}] OFFLINE‑JUDGE: use dataset expected_judge_label={judge_label}, skip judge‑LLM")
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
                # turns多轮用例，离线模式直接跳过，不加入评测列表
                print(f"ℹ️ [{case_id}] OFFLINE MODE: skip multi‑turn case(no model_response in dataset)")
        else:
            # 模式B真实评测，全部case都执行模型调用
            model_output = executor.call_model(messages)
            if "gold_memory" in case:
                # gold_static样本额外调用judge裁判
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
            else:
                # multi‑turn多轮用例，不需要judge_label
                item = {
                    "id": case_id,
                    "raw_case": case,
                    "model_output": model_output,
                    "messages": messages
                }
            eval_input_list.append(item)
            traj_map[case_id] = item

    eval_result = evaluator.evaluate("agent_memory", eval_input_list)
    per_case_list = eval_result.get("per_case", [])

    raw_count = len(eval_input_list)
    report_count = eval_result.get("sample_size", -1)
    raw_ids = {x.get("id") for x in eval_input_list if x.get("id") is not None}
    report_ids = {c.get("id") for c in per_case_list if c.get("id") is not None}

    print(f"\n[ConsistencyCheck][agent‑memory] raw_input={raw_count}, report.sample_size={report_count}")
    if raw_count != report_count:
        print(f"⚠️ WARNING agent‑memory：样本数量不一致 raw:{raw_count} vs report:{report_count}")
    if raw_ids != report_ids:
        print(f"⚠️ WARNING agent‑memory：用例ID集合不一致！raw_ids={raw_ids}, report_ids={report_ids}")

    for case in per_case_list:
        cid = case.get("id")
        if cid in traj_map and "raw_case" not in case:
            case["raw_case"] = traj_map[cid]["raw_case"]
            case["messages"] = traj_map[cid]["messages"]

    reporter.save_results("agent_memory_report", eval_result)
    reporter.save_results("raw_results", eval_input_list)
    print(f"✅ Agent‑memory评测完成 {len(per_case_list)} 条，multi‑turn pass_rate={eval_result['pass_rate(multi_turn_only)']}")
