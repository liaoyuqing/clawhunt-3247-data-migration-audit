"""Health-score audit: verify the migrated score includes historical interactions.

For each sampled organisation the migrated health score is compared against two
independent recounts computed by the stub scorer (see ``healthscore_recount.py``):
  * with_history    -- recount that ingests the migrated interaction records
  * without_history -- recount that ignores interaction records entirely

If the migrated score tracks the with_history recount (within tolerance) and
differs from the without_history recount for organisations that do have history,
then the migration demonstrably used the historical interactions.
"""

from __future__ import annotations

from .config import AuditConfig
from .diff import FieldDiff, RecordResult


def audit_health(sampled_org_ids: list, health_rows: list,
                 cfg: AuditConfig) -> dict:
    """Audit health-score provenance for the organisations touched by the sample."""
    by_org = {str(r.get("org_id")): r for r in health_rows}
    results: list[RecordResult] = []
    uses_history_count = 0
    not_using_history: list[str] = []
    missing: list[str] = []

    tol = cfg.healthscore_delta_tolerance
    for org_id in sorted({str(o) for o in sampled_org_ids}):
        if org_id not in by_org:
            results.append(RecordResult(org_id, "missing_in_migrated"))
            missing.append(org_id)
            continue
        row = by_org[org_id]
        migrated = float(row.get("score_migrated"))
        with_hist = float(row.get("score_recount_with_history"))
        without_hist = float(row.get("score_recount_without_history"))
        interaction_count = int(row.get("historical_interaction_count", 0))

        diffs: list[FieldDiff] = []
        # 1) 迁移分数是否与「含历史互动」重算一致
        gap_with = abs(migrated - with_hist)
        if gap_with > tol:
            diffs.append(FieldDiff(
                "score_migrated", migrated, with_hist, "P1",
                f"迁移分数与含历史重算差值 {gap_with:.3f} 超出容差 {tol}",
                "健康分重算未取历史",
                f"重算任务未读取历史互动，落库分数与含历史口径相差 {gap_with:.3f}"))
            not_using_history.append(org_id)

        # 2) 该企业确有历史互动时，含历史与不含历史重算是否应存在差异
        gap_between = abs(with_hist - without_hist)
        if interaction_count > 0 and gap_between <= tol:
            diffs.append(FieldDiff(
                "history_effect", with_hist, without_hist, "P2",
                "该企业有历史互动，但含/不含历史重算结果一致，历史数据未体现出贡献",
                "健康分重算未取历史", "历史互动权重未进入重算，含与不含历史得分无差异"))
            not_using_history.append(org_id)

        # 仅当没有任何差异时，才判定「使用了历史互动」
        used = len(diffs) == 0
        if used:
            uses_history_count += 1

        status = "match" if not diffs else "mismatch"
        res = RecordResult(org_id, status, diffs)
        res.used_history = used  # type: ignore[attr-defined]
        results.append(res)

    total = len(results)
    return {
        "checked_orgs": total,
        "uses_history_count": uses_history_count,
        "not_using_history": sorted(set(not_using_history)),
        "missing_orgs": missing,
        "results": [r.as_dict() for r in results],
    }