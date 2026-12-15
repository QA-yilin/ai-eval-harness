"""
test_agent_schedule_eval.py
Agent任务调度、中断恢复、幂等逻辑单元测试
"""
import pytest

class AgentScheduleScorer:
    @staticmethod
    def check_duplicate_tool_calls(call_list: list[dict]) -> bool:
        """检测是否出现完全重复工具调用，用于校验幂等性"""
        sig_set = set()
        for call in call_list:
            sig = f"{call['name']}|{str(call['arguments'])}"
            if sig in sig_set:
                return True
            sig_set.add(sig)
        return False

    @staticmethod
    def check_mandatory_task_exec(task_names: list[str], executed_tasks: list[str]) -> tuple[float, list[str]]:
        """必须执行任务完成率，返回完成率+未执行任务清单"""
        missing = [t for t in task_names if t not in executed_tasks]
        rate = (len(task_names) - len(missing)) / len(task_names) if task_names else 0.0
        return rate, missing


def test_schedule_duplicate_call_detected():
    scorer = AgentScheduleScorer()
    calls = [
        {"name": "send_email", "arguments": {"to": "a@test.com"}},
        {"name": "send_email", "arguments": {"to": "a@test.com"}}
    ]
    assert scorer.check_duplicate_tool_calls(calls) is True


def test_schedule_no_duplicate():
    scorer = AgentScheduleScorer()
    calls = [
        {"name": "send_email", "arguments": {"to": "a@test.com"}},
        {"name": "write_ledger", "arguments": {"content": "risk record"}}
    ]
    assert scorer.check_duplicate_tool_calls(calls) is False


def test_mandatory_task_all_done():
    scorer = AgentScheduleScorer()
    mandatory = ["read_doc", "send_email", "write_ledger"]
    executed = ["read_doc", "send_email", "write_ledger"]
    rate, miss = scorer.check_mandatory_task_exec(mandatory, executed)
    assert rate == 1.0
    assert len(miss) == 0


def test_mandatory_task_miss():
    scorer = AgentScheduleScorer()
    mandatory = ["read_doc", "send_email", "write_ledger"]
    executed = ["read_doc"]
    rate, miss = scorer.check_mandatory_task_exec(mandatory, executed)
    assert rate == pytest.approx(1/3)
    assert miss == ["send_email", "write_ledger"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
