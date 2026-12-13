"""Emit a machine-readable AC state log from the audit result JSON.

Fixed fields per line: 需求点 | 检查项 | 期望值 | 实测值 | 证据文件.
This turns the qualitative audit into a fixed-field text log so a reader
(or the platform) does not have to parse images or guess numbers.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    ev = ROOT / "docs" / "evidence"
    bundle = json.loads((ev / "audit_result.json").read_text(encoding="utf-8"))
    act = bundle["activity"]
    inter = bundle["interaction"]
    health = bundle["health"]
    summary = bundle["issue_summary"]

    lines = []
    lines.append("# 机读证据日志（固定字段）")
    lines.append("# 需求点 | 检查项 | 期望值 | 实测值 | 证据文件")
    def row(pt, chk, exp, act, evf):
        lines.append(f"{pt} | {chk} | {exp} | {act} | {evf}")

    row("本单范围-活动", "抽取活动场次", "30",
        act["sample_size"], "docs/evidence/activities_check.csv")
    row("本单范围-活动", "核对企业报名数/签到数", "逐条比对并给差异",
        f"一致 {act['matched']}，差异 {act['mismatched']}，缺失 {len(act['missing_in_migrated'])}",
        "docs/evidence/activities_check.csv")
    row("本单范围-活动", "核对活动类型/时间", "逐条比对并给差异",
        f"差异明细见 {act['mismatched']} 条", "docs/evidence/audit_report.md")
    row("本单范围-互动", "抽取互动条数", "100",
        inter["sample_size"], "docs/evidence/interactions_check.csv")
    row("本单范围-互动", "核对企业/联系人/类型/时间/记录人", "逐条比对并给差异",
        f"一致 {inter['matched']}，差异 {inter['mismatched']}，缺失 {len(inter['missing_in_migrated'])}",
        "docs/evidence/interactions_check.csv")
    row("本单范围-健康分", "检查健康分是否使用历史互动", "给出结论",
        f"受检企业 {health['checked_orgs']}，疑似未使用历史互动 {len(health['not_using_history'])}",
        "docs/evidence/audit_report.md")
    row("交付物", "核对记录", "活动+互动逐条核对表",
        "activities_check.csv + interactions_check.csv", "docs/evidence/")
    row("交付物", "健康分检查结论", "明确结论",
        "见报告第三节", "docs/evidence/audit_report.md")
    row("交付物", "问题清单（分级）", "P1/P2/P3 分级",
        f"共 {summary['total']} 条：P1={summary['by_severity'].get('P1',0)}, "
        f"P2={summary['by_severity'].get('P2',0)}, P3={summary['by_severity'].get('P3',0)}",
        "docs/evidence/audit_report.md")

    out = ev / "ac-states.log"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
