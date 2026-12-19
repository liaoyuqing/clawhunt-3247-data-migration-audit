"""Aggregate audit results into a graded issue list (问题清单)."""

from __future__ import annotations

from .config import AuditConfig


SEVERITY_LABEL = {
    "P1": "P1 阻断：数据错误，影响业务使用，必须修复",
    "P2": "P2 严重：字段/口径偏差，需业务确认并修复",
    "P3": "P3 提示：在容差内或口径疑点，记录跟踪",
}

# 原因类目：每条问题必须归入一个可复核的原因，而不是只写现象。
CAUSE_LABELS = {
    "映射规则错误": "字段映射取值/规则错误",
    "时间转换": "时间转换或时区换算偏差",
    "整条漏导": "导入前预筛条件误删整行，未写入目标表",
    "清洗改写": "清洗规则改写了本应保留的值",
    "健康分重算未取历史": "健康分重算未纳入历史互动记录",
}

DEFAULT_FIELD_CAUSE = {
    "活动": "映射规则错误",
    "互动": "映射规则错误",
    "健康分": "健康分重算未取历史",
}

MISSING_CAUSE_DETAIL = {
    "活动": "导入映射前预筛误跳过整行，目标活动表未执行 INSERT",
    "互动": "导入映射前预筛误跳过整行，目标互动表未执行 INSERT",
    "健康分": "导入未生成该企业的健康分记录",
}


def _issue(kind, record_id, field, source, migrated, severity, description,
           cause="", cause_detail=""):
    cause = cause or DEFAULT_FIELD_CAUSE.get(kind, "映射规则错误")
    return {
        "category": kind,
        "record_id": record_id,
        "field": field,
        "source_value": source,
        "migrated_value": migrated,
        "severity": severity,
        "description": description,
        "cause_category": cause,
        "cause_detail": cause_detail,
    }


def build_issue_list(activity_result, interaction_result, health_result, cfg):
    """Flatten per-record diffs into a single graded issue list."""
    issues = []

    for rec in activity_result["results"]:
        rid = rec["record_id"]
        if rec["status"] == "missing_in_migrated":
            issues.append(_issue("活动", rid, "*", "存在", "缺失", "P1",
                                 "该活动在迁移后表中找不到，整条记录丢失",
                                 "整条漏导", MISSING_CAUSE_DETAIL["活动"]))
            continue
        for d in rec["field_diffs"]:
            issues.append(_issue("活动", rid, d["field"], d["source_value"],
                                 d["migrated_value"], d["severity"], d["note"],
                                 d.get("cause_category", ""), d.get("cause_detail", "")))

    for rec in interaction_result["results"]:
        rid = rec["record_id"]
        if rec["status"] == "missing_in_migrated":
            issues.append(_issue("互动", rid, "*", "存在", "缺失", "P1",
                                 "该互动记录在迁移后表中找不到，整条记录丢失",
                                 "整条漏导", MISSING_CAUSE_DETAIL["互动"]))
            continue
        for d in rec["field_diffs"]:
            issues.append(_issue("互动", rid, d["field"], d["source_value"],
                                 d["migrated_value"], d["severity"], d["note"],
                                 d.get("cause_category", ""), d.get("cause_detail", "")))

    for rec in health_result["results"]:
        rid = rec["record_id"]
        if rec["status"] == "missing_in_migrated":
            issues.append(_issue("健康分", rid, "*", "存在", "缺失", "P2",
                                 "抽样企业中该企业无健康分记录",
                                 "整条漏导", MISSING_CAUSE_DETAIL["健康分"]))
            continue
        for d in rec["field_diffs"]:
            issues.append(_issue("健康分", rid, d["field"], d["source_value"],
                                 d["migrated_value"], d["severity"], d["note"],
                                 d.get("cause_category", ""), d.get("cause_detail", "")))

    order = {s: i for i, s in enumerate(cfg.severity_order)}
    issues.sort(key=lambda x: (order.get(x["severity"], 9), x["category"], x["record_id"]))
    return issues


def summarize_issues(issues):
    """Return counts by severity, category and root-cause category."""
    by_sev = {"P1": 0, "P2": 0, "P3": 0}
    by_cat = {}
    by_cause = {}
    for it in issues:
        by_sev[it["severity"]] = by_sev.get(it["severity"], 0) + 1
        by_cat[it["category"]] = by_cat.get(it["category"], 0) + 1
        cause = it.get("cause_category", "未分类")
        by_cause[cause] = by_cause.get(cause, 0) + 1
    return {
        "total": len(issues),
        "by_severity": by_sev,
        "by_category": by_cat,
        "by_cause": by_cause,
    }
