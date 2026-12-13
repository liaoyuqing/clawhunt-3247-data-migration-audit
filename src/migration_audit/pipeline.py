"""End-to-end sampling-audit pipeline."""

from __future__ import annotations

import json
from pathlib import Path

from .activity_audit import audit_activities
from .config import AuditConfig, DEFAULT_CONFIG
from .healthscore_audit import audit_health
from .interaction_audit import audit_interactions
from .issues import build_issue_list, summarize_issues
from .loader import load_activities, load_health, load_interactions
from .report import (write_activity_csv, write_interaction_csv,
                     write_markdown)
from .sampling import sample_activities, sample_interactions


def run_audit(source_dir, migrated_dir, out_dir, cfg=None):
    """Run the full audit and write CSV + Markdown + JSON evidence.

    source_dir  -- pre-migration datasets (activities_source.json, ...)
    migrated_dir -- post-migration datasets
    out_dir     -- where evidence files are written
    """
    cfg = cfg or DEFAULT_CONFIG
    source_dir = Path(source_dir)
    migrated_dir = Path(migrated_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    src_act = load_activities(source_dir / "activities_source.json")["activities"]
    mig_act = load_activities(migrated_dir / "activities_migrated.json")["activities"]
    src_int = load_interactions(source_dir / "interactions_source.json")["interactions"]
    mig_int = load_interactions(migrated_dir / "interactions_migrated.json")["interactions"]
    health = load_health(migrated_dir / "health_scores.json")["health_scores"]

    act_sample = sample_activities(src_act, cfg.activity_sample_size, cfg.sample_seed)
    int_sample = sample_interactions(src_int, cfg.interaction_sample_size, cfg.sample_seed)

    act_result = audit_activities(act_sample, mig_act, cfg)
    int_result = audit_interactions(int_sample, mig_int, cfg)

    sampled_org_ids = sorted({str(r["org_id"]) for r in act_sample}
                             | {str(r["org_id"]) for r in int_sample})
    health_result = audit_health(sampled_org_ids, health, cfg)

    issues = build_issue_list(act_result, int_result, health_result, cfg)
    summary = summarize_issues(issues)

    src_act_by_id = {str(r["activity_id"]): r for r in src_act}
    mig_act_by_id = {str(r["activity_id"]): r for r in mig_act}
    src_int_by_id = {str(r["interaction_id"]): r for r in src_int}
    mig_int_by_id = {str(r["interaction_id"]): r for r in mig_int}

    write_activity_csv(act_result, src_act_by_id, mig_act_by_id,
                       out_dir / "activities_check.csv")
    write_interaction_csv(int_result, src_int_by_id, mig_int_by_id,
                          out_dir / "interactions_check.csv")

    meta = {
        "environment": "测试环境",
        "sample_seed": cfg.sample_seed,
        "activity_sample_size": cfg.activity_sample_size,
        "interaction_sample_size": cfg.interaction_sample_size,
    }
    write_markdown(act_result, int_result, health_result, issues, summary,
                   meta, out_dir / "audit_report.md")

    bundle = {
        "meta": meta,
        "activity": act_result,
        "interaction": int_result,
        "health": health_result,
        "issues": issues,
        "issue_summary": summary,
    }
    with (out_dir / "audit_result.json").open("w", encoding="utf-8") as fh:
        json.dump(bundle, fh, ensure_ascii=False, indent=2)
    return bundle