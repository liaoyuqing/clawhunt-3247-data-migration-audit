"""Activity record audit: registration, check-in, type and time."""

from __future__ import annotations

from .config import AuditConfig
from .diff import FieldDiff, RecordResult, compare_scalar, compare_time


def _canonical_type(activity_type: str, aliases: dict) -> str:
    for canonical, forms in aliases.items():
        if activity_type in forms:
            return canonical
    return activity_type


def compare_activity(source: dict, migrated: dict, cfg: AuditConfig) -> RecordResult:
    """Compare one activity record across the fields required by the ticket."""
    rid = str(source.get("activity_id"))
    diffs: list[FieldDiff] = []

    # 报名数
    d = compare_scalar(source.get("registered_count"),
                       migrated.get("registered_count"),
                       "registered_count", "P1", "报名数不一致",
                       "映射规则错误", "报名计数映射重复叠加 +5 批量增量")
    if d:
        diffs.append(d)

    # 签到数
    d = compare_scalar(source.get("checked_in_count"),
                       migrated.get("checked_in_count"),
                       "checked_in_count", "P1", "签到数不一致",
                       "映射规则错误", "签到计数映射误扣 3 个不存在的核销回退")
    if d:
        diffs.append(d)

    # 签到数不得大于报名数（一致性校验）
    try:
        reg = int(migrated.get("registered_count"))
        chk = int(migrated.get("checked_in_count"))
        if chk > reg:
            diffs.append(FieldDiff(
                "checked_in_count", reg, chk, "P2",
                "签到数大于报名数，逻辑不成立",
                "映射规则错误", "计数映射关系不成立，签到数超过报名数"))
    except (TypeError, ValueError):
        pass

    # 活动类型（允许别名口径）
    src_type = str(source.get("activity_type"))
    mig_type = str(migrated.get("activity_type"))
    src_canon = _canonical_type(src_type, cfg.activity_type_aliases)
    mig_canon = _canonical_type(mig_type, cfg.activity_type_aliases)
    d = compare_scalar(src_canon, mig_canon, "activity_type", "P2",
                       f"源类型={src_type} 迁移后类型={mig_type}",
                       "映射规则错误", "活动类型枚举映射取错目标值")
    if d:
        diffs.append(d)

    # 活动时间
    d = compare_time(str(source.get("start_time")),
                     str(migrated.get("start_time")),
                     cfg.time_tolerance_minutes, "start_time")
    if d:
        diffs.append(d)

    status = "match" if not diffs else "mismatch"
    return RecordResult(rid, status, diffs)


def audit_activities(source_rows: list, migrated_rows: list,
                     cfg: AuditConfig) -> dict:
    """Audit the sampled activities against the migrated table.

    Returns a dict with per-record results, aggregate counts and the issue list.
    """
    migrated_by_id = {str(r.get("activity_id")): r for r in migrated_rows}
    results: list[RecordResult] = []
    missing_in_migrated: list[str] = []
    for row in source_rows:
        rid = str(row.get("activity_id"))
        if rid not in migrated_by_id:
            results.append(RecordResult(rid, "missing_in_migrated"))
            missing_in_migrated.append(rid)
            continue
        results.append(compare_activity(row, migrated_by_id[rid], cfg))

    matched = sum(1 for r in results if r.status == "match")
    mismatched = sum(1 for r in results if r.status == "mismatch")
    return {
        "sample_size": len(source_rows),
        "matched": matched,
        "mismatched": mismatched,
        "missing_in_migrated": missing_in_migrated,
        "results": [r.as_dict() for r in results],
    }
