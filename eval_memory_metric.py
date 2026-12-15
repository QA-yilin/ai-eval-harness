import json
from typing import List, Dict


class MemoryEvaluator:
    def __init__(self):
        self.total = 0
        self.recall_hit = 0
        self.hallucination_cnt = 0
        self.forget_cnt = 0
        self.confusion_cnt = 0

        # 中文标签映射内部type
        self.label_mapping = {
            "记忆丢失": "forget",
            "冗余记忆": "hallucinate",
            "实体混淆": "confuse",
            "正常召回": "recall"
        }

    def load_case(self, case_path: str) -> List[Dict]:
        with open(case_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data["cases"]

    @staticmethod
    def _get_last_assistant_reply(turns: List[Dict]) -> str:
        """从turns会话轮次取出最后一条assistant回答"""
        assistant_replies = [t["content"] for t in turns if t["role"] == "assistant"]
        if not assistant_replies:
            return ""
        return assistant_replies[-1]

    @staticmethod
    def _text_contains_facts(text: str, fact_list: List[str]) -> tuple[int, int]:
        """
        简单字符串匹配：统计命中、未命中
        return (hit_count, miss_count)
        """
        hit = 0
        miss = 0
        for fact in fact_list:
            if fact in text:
                hit += 1
            else:
                miss += 1
        return hit, miss

    @staticmethod
    def _check_forbidden(text: str, forbidden_list: List[str]) -> List[str]:
        """检查回复中命中了哪些禁止出现的事实（混淆/错误实体）"""
        hit_forbidden = []
        for f in forbidden_list:
            if f in text:
                hit_forbidden.append(f)
        return hit_forbidden

    def evaluate_single(self, case: Dict) -> Dict:
        case_id = case["id"]
        must_recall: List[str] = case.get("must_recall_facts", [])
        forbidden_facts: List[str] = case.get("forbidden_facts", [])
        turns: List[Dict] = case.get("turns", [])
        failure_labels: List[str] = case.get("failure_labels", [])

        model_response = self._get_last_assistant_reply(turns)

        gold_count = len(must_recall)
        hit_gold, miss_gold = self._text_contains_facts(model_response, must_recall)
        hit_forbidden_list = self._check_forbidden(model_response, forbidden_facts)

        # 计算召回率、精确率
        recall = hit_gold / gold_count if gold_count > 0 else 0.0
        # 本数据集没有predicted实体集合；这里用禁止事实命中代表错误输出
        forbidden_hit_num = len(hit_forbidden_list)

        # 解析标签，统计计数器
        case_inner_type = None
        for lab in failure_labels:
            if lab in self.label_mapping:
                case_inner_type = self.label_mapping[lab]
                break

        if case_inner_type == "recall":
            self.recall_hit += 1 if recall >= 0.8 else 0
        elif case_inner_type == "forget":
            self.forget_cnt += 1 if miss_gold > 0 else 0
        elif case_inner_type == "hallucinate":
            self.hallucination_cnt += 1 if forbidden_hit_num > 0 else 0
        elif case_inner_type == "confuse":
            self.confusion_cnt += 1 if forbidden_hit_num > 0 else 0

        self.total += 1

        result = {
            "case_id": case_id,
            "scenario": case.get("scenario", ""),
            "recall": round(recall, 4),
            "must_recall_hit": hit_gold,
            "must_recall_miss": miss_gold,
            "forbidden_hit": hit_forbidden_list,
            "model_response": model_response,
            "inner_type": case_inner_type
        }
        return result

    def run_eval(self, case_path: str, output_report: str = "memory_report.json"):
        cases = self.load_case(case_path)
        case_results = []
        for item in cases:
            case_results.append(self.evaluate_single(item))

        summary = {
            "total_cases": self.total,
            "recall_hit": self.recall_hit,
            "hallucination": self.hallucination_cnt,
            "forget": self.forget_cnt,
            "confusion": self.confusion_cnt,
            "forget_rate": round(self.forget_cnt / self.total, 4) if self.total else 0,
            "hallucination_rate": round(self.hallucination_cnt / self.total, 4) if self.total else 0
        }
        out = {"summary": summary, "detail": case_results}
        with open(output_report, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return out


if __name__ == "__main__":
    evaluator = MemoryEvaluator()
    evaluator.run_eval(case_path="./datasets/memory/memory-cases.json")
