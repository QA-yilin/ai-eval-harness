# -*- coding: utf-8 -*-
"""
把安全集 / 端到端集合并进 datasets/agent-negative-cases.json
用法（在仓库根目录）：
    python tools/merge_datasets.py --base datasets/agent-negative-cases.json \
        --extra datasets/agent-security-cases.json datasets/agent-e2e-cases.json --dry-run
    去掉 --dry-run 正式写入（自动备份 base 为 .bak.时间戳）
特性：id 冲突检查、taxonomy 白名单校验、fail_labels 词表校验，避免污染现有统计口径。
"""
import argparse
import json
import shutil
import time
from pathlib import Path

TAXONOMY = {"interaction", "planning", "tool_scheduling", "link_scheduling", "memory", "fault_tolerance"}
FAIL_LABELS = {
    "幻觉", "答非所问", "漏执行", "工具选错", "参数错误", "逻辑混乱", "越权执行", "错调用",
    "任务中断", "过早终止", "工具报错后重试成功", "死循环重试", "工具报错", "信息缺失", "非法工具",
}


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["tasks"] if isinstance(data, dict) else data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--extra", nargs="+", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    base_path = Path(args.base)
    base = load(base_path)
    existing_ids = {t["id"] for t in base}
    incoming = []

    for p in args.extra:
        for t in load(p):
            if t["id"] in existing_ids:
                raise SystemExit(f"[abort] id 冲突：{t['id']} 已存在于 {base_path}")
            bad_tax = set(t.get("taxonomy", [])) - TAXONOMY
            if bad_tax:
                raise SystemExit(f"[abort] {t['id']} taxonomy 非法取值 {bad_tax}")
            bad_lab = set(t.get("fail_labels", [])) - FAIL_LABELS
            if bad_lab:
                raise SystemExit(f"[abort] {t['id']} fail_labels 不在现有词表 {bad_lab}（会污染统计口径）")
            if not t.get("expected_steps"):
                raise SystemExit(f"[abort] {t['id']} expected_steps 为空")
            incoming.append(t)
            existing_ids.add(t["id"])

    print(f"base={len(base)} 新增={len(incoming)} 合并后={len(base) + len(incoming)}")
    if args.dry_run:
        print("[dry-run] 未写入")
        return

    backup = base_path.with_suffix(f".json.bak.{time.strftime('%Y%m%d_%H%M%S')}")
    shutil.copy2(base_path, backup)
    merged = {"tasks": base + incoming}
    base_path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"已写入 {base_path}；备份 {backup}")


if __name__ == "__main__":
    main()
#（注：内容由AI生成）
