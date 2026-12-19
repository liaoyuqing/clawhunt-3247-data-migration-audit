"""Interaction record audit: company, contact, type, time and recorder."""

from __future__ import annotations

from .config import AuditConfig
from .diff import RecordResult, compare_scalar, compare_time


def compare_interaction(source: dict, migrated: dict,
                        cfg: AuditConfig) -> RecordResult:
    """Compare one interaction record across the five required fields."""
    rid = str(source.get("interaction_id"))
    diffs = []

    # 企业
    d = compare_scalar(source.get("company_name"),
                       migrated.get("company_name"),
                       "company_name", "P1", "企业名称不一致",
                       "清洗改写", "企业名称清洗规则误替换虚构数据标记")
    if d:
        diffs.append(d)

    # 联系人
    d = compare_scalar(source.get("contact_name"),
                       migrated.get("contact_name"),
                       "contact_name", "P2", "联系人不一致",
                       "清洗改写", "联系人清洗规则无条件追加“-变更”后缀")
    if d:
        diffs.append(d)

    # 互动类型
    d = compare_scalar(source.get("interaction_type"),
                       migrated.get("interaction_type"),
                       "interaction_type", "P2", "互动类型不一致",
                       "映射规则错误", "互动类型枚举映射落到错误的目标类别")
    if d:
        diffs.append(d)

    # 时间
    d = compare_time(str(source.get("occurred_at")),
                     str(migrated.get("occurred_at")),
                     cfg.time_tolerance_minutes, "occurred_at")
    if d:
        diffs.append(d)

    # 记录人
    d = compare_scalar(source.get("recorder"),
                       migrated.get("recorder"),
                       "recorder", "P2", "记录人不一致",
                       "映射规则错误", "记录人工号映射未命中时回退为默认业务员-99")
    if d:
        diffs.append(d)

    status = "match" if not diffs else "mismatch"
    return RecordResult(rid, status, diffs)


def audit_interactions(source_rows: list, migrated_rows: list,
                       cfg: AuditConfig) -> dict:
    """Audit the sampled interactions against the migrated table."""
    migrated_by_id = {str(r.get("interaction_id")): r for r in migrated_rows}
    results: list[RecordResult] = []
    missing_in_migrated: list[str] = []
    for row in source_rows:
        rid = str(row.get("interaction_id"))
        if rid not in migrated_by_id:
            results.append(RecordResult(rid, "missing_in_migrated"))
            missing_in_migrated.append(rid)
            continue
        results.append(compare_interaction(row, migrated_by_id[rid], cfg))

    matched = sum(1 for r in results if r.status == "match")
    mismatched = sum(1 for r in results if r.status == "mismatch")
    return {
        "sample_size": len(source_rows),
        "matched": matched,
        "mismatched": mismatched,
        "missing_in_migrated": missing_in_migrated,
        "results": [r.as_dict() for r in results],
    }
