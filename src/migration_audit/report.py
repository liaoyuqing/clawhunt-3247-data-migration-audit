"""Render audit results to CSV and Markdown evidence files."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path


ACTIVITY_CSV_HEADERS = [
    "activity_id", "org_id", "site_id", "activity_type_source",
    "activity_type_migrated", "start_time_source", "start_time_migrated",
    "registered_count_source", "registered_count_migrated",
    "checked_in_count_source", "checked_in_count_migrated", "status",
    "max_severity",
]

INTERACTION_CSV_HEADERS = [
    "interaction_id", "org_id", "site_id", "company_name_source",
    "company_name_migrated", "contact_name_source", "contact_name_migrated",
    "interaction_type_source", "interaction_type_migrated",
    "occurred_at_source", "occurred_at_migrated", "recorder_source",
    "recorder_migrated", "status", "max_severity",
]


def _diffs_by_field(rec):
    return {d["field"]: d for d in rec["field_diffs"]}


def write_activity_csv(result, source_by_id, migrated_by_id, path):
    p = Path(path)
    with p.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(ACTIVITY_CSV_HEADERS)
        for rec in result["results"]:
            rid = rec["record_id"]
            s = source_by_id.get(rid, {})
            m = migrated_by_id.get(rid, {})
            diffs = _diffs_by_field(rec)
            writer.writerow([
                rid, s.get("org_id", ""), s.get("site_id", ""),
                s.get("activity_type", ""), m.get("activity_type", ""),
                s.get("start_time", ""), m.get("start_time", ""),
                s.get("registered_count", ""), m.get("registered_count", ""),
                s.get("checked_in_count", ""), m.get("checked_in_count", ""),
                rec["status"], rec["max_severity"] or "",
            ])
    return p


def write_interaction_csv(result, source_by_id, migrated_by_id, path):
    p = Path(path)
    with p.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(INTERACTION_CSV_HEADERS)
        for rec in result["results"]:
            rid = rec["record_id"]
            s = source_by_id.get(rid, {})
            m = migrated_by_id.get(rid, {})
            writer.writerow([
                rid, s.get("org_id", ""), s.get("site_id", ""),
                s.get("company_name", ""), m.get("company_name", ""),
                s.get("contact_name", ""), m.get("contact_name", ""),
                s.get("interaction_type", ""), m.get("interaction_type", ""),
                s.get("occurred_at", ""), m.get("occurred_at", ""),
                s.get("recorder", ""), m.get("recorder", ""),
                rec["status"], rec["max_severity"] or "",
            ])
    return p


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def write_markdown(activity_result, interaction_result, health_result,
                   issues, summary, meta, path):
    """Write the consolidated Markdown audit record + issue list."""
    lines = []
    lines.append("# 活动与互动记录迁移抽样核对报告")
    lines.append("")
    lines.append(f"- 生成时间：{_now()}")
    lines.append(f"- 数据环境：{meta.get('environment', '测试环境')}，全部为虚构脱敏数据")
    lines.append(f"- 核对对象：PostgreSQL 16 迁移后表（activities / interactions / health_scores），核对脚本直接查询数据库")
    lines.append("- 健康分重算：从 PG interactions 表读取迁移后互动，独立重算含历史/不含历史分数，仅与 health_scores.score_migrated 比较")
    lines.append(f"- 抽样种子：{meta.get('sample_seed')}")
    lines.append(f"- 活动抽样：{activity_result['sample_size']} 场")
    lines.append(f"- 互动抽样：{interaction_result['sample_size']} 条")
    lines.append("")
    lines.append("## 一、活动核对汇总")
    lines.append("")
    lines.append(f"- 抽样场次：{activity_result['sample_size']}")
    lines.append(f"- 完全一致：{activity_result['matched']}")
    lines.append(f"- 存在差异：{activity_result['mismatched']}")
    lines.append(f"- 迁移后缺失：{len(activity_result['missing_in_migrated'])}")
    lines.append("")
    lines.append("| 活动ID | 状态 | 最高级别 | 差异字段 |")
    lines.append("| --- | --- | --- | --- |")
    for rec in activity_result["results"]:
        fields = "、".join(d["field"] for d in rec["field_diffs"]) or "-"
        lines.append(f"| {rec['record_id']} | {rec['status']} | {rec['max_severity'] or '-'} | {fields} |")
    lines.append("")
    lines.append("## 二、互动核对汇总")
    lines.append("")
    lines.append(f"- 抽样条数：{interaction_result['sample_size']}")
    lines.append(f"- 完全一致：{interaction_result['matched']}")
    lines.append(f"- 存在差异：{interaction_result['mismatched']}")
    lines.append(f"- 迁移后缺失：{len(interaction_result['missing_in_migrated'])}")
    lines.append("")
    lines.append("| 互动ID | 状态 | 最高级别 | 差异字段 |")
    lines.append("| --- | --- | --- | --- |")
    for rec in interaction_result["results"]:
        fields = "、".join(d["field"] for d in rec["field_diffs"]) or "-"
        lines.append(f"| {rec['record_id']} | {rec['status']} | {rec['max_severity'] or '-'} | {fields} |")
    lines.append("")
    lines.append("## 三、健康分检查结论")
    lines.append("")
    lines.append(f"- 受检企业数：{health_result['checked_orgs']}")
    lines.append(f"- 确认使用了历史互动的企业数：{health_result['uses_history_count']}")
    lines.append(f"- 疑似未使用历史互动的企业：{', '.join(health_result['not_using_history']) or '无'}")
    lines.append("")
    total = health_result['checked_orgs']
    used = health_result['uses_history_count']
    if total > 0 and used == total:
        lines.append("结论：抽样范围内，迁移后健康分计算**均使用**了历史互动记录，未发现漏算。")
    else:
        lines.append("结论：抽样范围内存在**未使用**历史互动的企业，需 S2-IMP 团队核查健康分重算逻辑。")
    lines.append("")
    lines.append("## 四、问题清单")
    lines.append("")
    lines.append(f"- 问题总数：{summary['total']}")
    lines.append(f"- 按级别：P1={summary['by_severity'].get('P1', 0)}，"
                 f"P2={summary['by_severity'].get('P2', 0)}，"
                 f"P3={summary['by_severity'].get('P3', 0)}")
    cat_txt = "、".join(f"{k} {v}" for k, v in summary['by_category'].items()) or "无"
    lines.append(f"- 按类别：{cat_txt}")
    by_cause = summary.get("by_cause", {})
    cause_txt = "、".join(f"{k} {v}" for k, v in sorted(by_cause.items(), key=lambda kv: (-kv[1], kv[0]))) or "无"
    lines.append(f"- 按原因类别：{cause_txt}")
    lines.append("")
    lines.append("下表每条问题均标注原因类别；原因说明指向导入映射/清洗/时间转换/健康分重算的具体规则。")
    lines.append("")
    lines.append("| 级别 | 类别 | 记录ID | 字段 | 源值 | 迁移值 | 原因类别 | 现象与原因说明 |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for it in issues:
        cause = it.get("cause_category", "未分类")
        detail = it.get("cause_detail", "")
        explanation = it["description"] + (f"；原因：{detail}" if detail else "")
        lines.append(f"| {it['severity']} | {it['category']} | {it['record_id']} | "
                     f"{it['field']} | {it['source_value']} | {it['migrated_value']} | "
                     f"{cause} | {explanation} |")
    lines.append("")
    p = Path(path)
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return p