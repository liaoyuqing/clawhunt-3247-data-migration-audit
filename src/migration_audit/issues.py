"""Aggregate audit results into a graded issue list (问题清单)."""

from __future__ import annotations

from .config import AuditConfig


SEVERITY_LABEL = {
    "P1": "P1 阻断：数据错误，影响业务使用，必须修复",
    "P2": "P2 严重：字段/口径偏差，需业务确认并修复",
    "P3": "P3 提示：在容差内或口径疑点，记录跟踪",
}


def _issue(kind, record_id, field, source, migrated, severity, description):
    return {
        "category": kind,
        "record_id": record_id,
        "field": field,
        "source_value": source,
        "migrated_value": migrated,
        "severity": severity,
        "description": description,
    }


def build_issue_list(activity_result, interaction_result, health_result, cfg):
    """Flatten per-record diffs into a single graded issue list."""
    issues = []

    for rec in activity_result["results"]:
        rid = rec["record_id"]
        if rec["status"] == "missing_in_migrated":
            issues.append(_issue("活动", rid, "*", "存在", "缺失", "P1",
                                 "该活动在迁移后表中找不到，整条记录丢失"))
            continue
        for d in rec["field_diffs"]:
            issues.append(_issue("活动", rid, d["field"], d["source_value"],
                                 d["migrated_value"], d["severity"], d["note"]))

    for rec in interaction_result["results"]:
        rid = rec["record_id"]
        if rec["status"] == "missing_in_migrated":
            issues.append(_issue("互动", rid, "*", "存在", "缺失", "P1",
                                 "该互动记录在迁移后表中找不到，整条记录丢失"))
            continue
        for d in rec["field_diffs"]:
            issues.append(_issue("互动", rid, d["field"], d["source_value"],
                                 d["migrated_value"], d["severity"], d["note"]))

    for rec in health_result["results"]:
        rid = rec["record_id"]
        if rec["status"] == "missing_in_migrated":
            issues.append(_issue("健康分", rid, "*", "存在", "缺失", "P2",
                                 "抽样企业中该企业无健康分记录"))
            continue
        for d in rec["field_diffs"]:
            issues.append(_issue("健康分", rid, d["field"], d["source_value"],
                                 d["migrated_value"], d["severity"], d["note"]))

    order = {s: i for i, s in enumerate(cfg.severity_order)}
    issues.sort(key=lambda x: (order.get(x["severity"], 9), x["category"], x["record_id"]))
    return issues


def summarize_issues(issues):
    """Return counts by severity and by category."""
    by_sev = {"P1": 0, "P2": 0, "P3": 0}
    by_cat = {}
    for it in issues:
        by_sev[it["severity"]] = by_sev.get(it["severity"], 0) + 1
        by_cat[it["category"]] = by_cat.get(it["category"], 0) + 1
    return {
        "total": len(issues),
        "by_severity": by_sev,
        "by_category": by_cat,
    }
