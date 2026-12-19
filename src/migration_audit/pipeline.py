"""End-to-end sampling audit against PostgreSQL 16 migrated tables."""

from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy.orm import Session

from . import repository
from .activity_audit import audit_activities
from .config import AuditConfig, DEFAULT_CONFIG
from .db import make_engine, schema_name, server_version
from .healthscore_audit import audit_health
from .interaction_audit import audit_interactions
from .issues import build_issue_list, summarize_issues
from .report import write_activity_csv, write_interaction_csv, write_markdown
from .sampling import sample_activities, sample_interactions


def run_audit(out_dir, engine=None, cfg=None, schema=None):
    """Sample from PG staging, compare with PG target tables, write evidence.

    The auditor reads every compared value with SQL. Source rows come from the
    PostgreSQL staging tables and the counterpart values come from the migrated
    activities / interactions tables; health recounts are recomputed from the
    materialized interactions. No migrated JSON snapshot is consumed.
    """
    cfg = cfg or DEFAULT_CONFIG
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    engine = engine or make_engine(schema_name(schema))
    active_schema = schema or schema_name(schema)
    version = server_version(engine)

    with Session(engine) as session:
        src_act = repository.read_source_activities(session)
        src_int = repository.read_source_interactions(session)
        act_sample = sample_activities(src_act, cfg.activity_sample_size, cfg.sample_seed)
        int_sample = sample_interactions(src_int, cfg.interaction_sample_size, cfg.sample_seed)
        mig_act = repository.fetch_target_activities(
            session, [str(r["activity_id"]) for r in act_sample])
        mig_int = repository.fetch_target_interactions(
            session, [str(r["interaction_id"]) for r in int_sample])
        health = repository.build_health_inputs_from_db(session)
        counts = repository.database_counts(session)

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
        "environment": "PostgreSQL 16 测试环境，Alembic 迁移后表 activities / interactions / health_scores",
        "database_version": version,
        "schema": active_schema,
        "database_counts": counts,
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
