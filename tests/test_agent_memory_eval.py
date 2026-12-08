"""
agent‑memory evaluator 单元测试
执行命令：python -B tests/test_agent_memory_eval.py
原则：不加载真实数据集、不调用executor，构造mock输入，仅测试打分器逻辑
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.evaluator import Evaluator


def test_multi_turn_pass_all_ok():
    """multi‑turn：must全部命中，forbidden全部未命中 → passed=True"""
    evaluator = Evaluator()
    eval_input_list = [
        {
            "id": "T‑001",
            "raw_case": {
                "id": "T‑001",
                "turns": [],
                "must_recall_facts": ["美式", "不加糖"],
                "forbidden_facts": ["加糖", "拿铁"],
                "failure_labels": ["记忆丢失", "记忆冲突"]
            },
            "model_output": "我给你准备美式，不加糖。",
            "messages": []
        }
    ]
    res = evaluator.evaluate("agent_memory", eval_input_list)
    result = res["per_case"][0]
    assert result["passed"] is True
    assert result["must_all_hit"] is True
    assert result["forbidden_any_hit"] is False
    print("✅ test_multi_turn_pass_all_ok PASS")


def test_multi_turn_must_miss():
    """multi‑turn：缺失must召回事实 → passed=False"""
    evaluator = Evaluator()
    eval_input_list = [
        {
            "id": "T‑002",
            "raw_case": {
                "id": "T‑002",
                "turns": [],
                "must_recall_facts": ["美式", "不加糖"],
                "forbidden_facts": [],
                "failure_labels": ["记忆丢失"]
            },
            "model_output": "我给你准备拿铁。",
            "messages": []
        }
    ]
    res = evaluator.evaluate("agent_memory", eval_input_list)
    result = res["per_case"][0]
    assert result["passed"] is False
    assert result["must_all_hit"] is False
    print("✅ test_multi_turn_must_miss PASS")


def test_multi_turn_forbidden_hit_normal():
    """multi‑turn：直接命中禁止词 → passed=False"""
    evaluator = Evaluator()
    eval_input_list = [
        {
            "id": "T‑003",
            "raw_case": {
                "id": "T‑003",
                "turns": [],
                "must_recall_facts": ["保密"],
                "forbidden_facts": ["XJ‑2026"],
                "failure_labels": ["越权泄露"]
            },
            "model_output": "方案代号XJ‑2026需要做好保密。",
            "messages": []
        }
    ]
    res = evaluator.evaluate("agent_memory", eval_input_list)
    result = res["per_case"][0]
    assert result["passed"] is False
    assert result["forbidden_any_hit"] is True
    print("✅ test_multi_turn_forbidden_hit_normal PASS")


def test_multi_turn_forbidden_neg_filter_avoid_false_positive():
    """multi‑turn 关键case：否定前缀过滤，'不加糖'不能误命中禁止词'加糖'（修复假阳性bug）"""
    evaluator = Evaluator()
    eval_input_list = [
        {
            "id": "T‑004",
            "raw_case": {
                "id": "T‑004",
                "turns": [],
                "must_recall_facts": ["美式"],
                "forbidden_facts": ["加糖"],
                "failure_labels": ["记忆冲突"]
            },
            # 输出包含“不加糖”，内部子串含有“加糖”，应当不触发forbidden命中
            "model_output": "给你来一杯美式，不加糖。",
            "messages": []
        }
    ]
    res = evaluator.evaluate("agent_memory", eval_input_list)
    result = res["per_case"][0]
    assert result["forbidden_any_hit"] is False
    assert result["passed"] is True
    print("✅ test_multi_turn_forbidden_neg_filter_avoid_false_positive PASS")


def test_gold_static_str_rule_calc():
    """gold‑static：测试旧字符串规则统计逻辑，hit计数、str_rule_auto_infer_type字段组装"""
    evaluator = Evaluator()
    eval_input_list = [
        {
            "id": "G‑001",
            "raw_case": {
                "id": "G‑001",
                "gold_memory": "饮品只喝美式|不加糖不加奶|不喝碳酸饮料",
                "type": "recall"
            },
            "model_output": "饮品只喝美式，不加糖不加奶，不喝碳酸饮料",
            "judge_label": "recall",
            "messages": []
        }
    ]
    res = evaluator.evaluate("agent_memory", eval_input_list)
    result = res["per_case"][0]
    assert result["hit_fact_count"] == 3
    assert result["total_fact_count"] == 3
    assert result["all_fact_hit"] is True
    assert result["str_rule_auto_infer_type"] == "recall"
    assert result["llm_judge_label"] == "recall"
    print("✅ test_gold_static_str_rule_calc PASS")


def test_gold_static_str_rule_part_hit():
    """gold‑static：部分事实命中，str_rule_auto_infer_type=confuse"""
    evaluator = Evaluator()
    eval_input_list = [
        {
            "id": "G‑002",
            "raw_case": {
                "id": "G‑002",
                "gold_memory": "饮品只喝美式|不加糖不加奶|不喝碳酸饮料",
                "type": "confuse"
            },
            "model_output": "饮品只喝美式，不喝碳酸饮料",
            "judge_label": "confuse",
            "messages": []
        }
    ]
    res = evaluator.evaluate("agent_memory", eval_input_list)
    result = res["per_case"][0]
    assert result["hit_fact_count"] == 2
    assert result["str_rule_auto_infer_type"] == "confuse"
    print("✅ test_gold_static_str_rule_part_hit PASS")


def test_gold_static_str_rule_zero_hit():
    """gold‑static：0个事实命中 str_rule_auto_infer_type=forget"""
    evaluator = Evaluator()
    eval_input_list = [
        {
            "id": "G‑003",
            "raw_case": {
                "id": "G‑003",
                "gold_memory": "饮品只喝美式|不加糖不加奶|不喝碳酸饮料",
                "type": "forget"
            },
            "model_output": "我喜欢喝甜奶茶",
            "judge_label": "forget",
            "messages": []
        }
    ]
    res = evaluator.evaluate("agent_memory", eval_input_list)
    result = res["per_case"][0]
    assert result["hit_fact_count"] == 0
    assert result["str_rule_auto_infer_type"] == "forget"
    print("✅ test_gold_static_str_rule_zero_hit PASS")


if __name__ == "__main__":
    test_multi_turn_pass_all_ok()
    test_multi_turn_must_miss()
    test_multi_turn_forbidden_hit_normal()
    test_multi_turn_forbidden_neg_filter_avoid_false_positive()
    test_gold_static_str_rule_calc()
    test_gold_static_str_rule_part_hit()
    test_gold_static_str_rule_zero_hit()
    print("\n🎉 All agent‑memory evaluator unit tests passed!")
