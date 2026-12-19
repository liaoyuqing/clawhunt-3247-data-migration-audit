"""Read-only database access used by the auditor.

Every value fed to the comparison layer comes from a SQL query against the
PostgreSQL 16 schema: sample records from src_* staging tables, counterpart
records from activities / interactions, and the persisted plus recomputed health
scores from interactions / health_scores.
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .healthscore_stub import compute_health_score
from .models import (ActivityRecord, HealthScoreRecord, InteractionRecord,
                     SourceActivityRecord, SourceInteractionRecord)

UTC = dt.timezone.utc


def _utc_iso(value: dt.datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).replace(tzinfo=None).isoformat(timespec="seconds")


def _source_activity(row: SourceActivityRecord) -> dict:
    return {
        "activity_id": row.legacy_id, "org_id": row.org_code, "site_id": row.site_code,
        "activity_type": row.activity_type, "start_time": row.start_time,
        "registered_count": row.registered_count, "checked_in_count": row.checked_in_count,
        "created_by": row.created_by_code, "created_at": row.created_at,
        "updated_at": row.updated_at, "deleted_at": row.deleted_at,
    }


def _source_interaction(row: SourceInteractionRecord) -> dict:
    return {
        "interaction_id": row.legacy_id, "org_id": row.org_code, "site_id": row.site_code,
        "company_name": row.company_name, "contact_name": row.contact_name,
        "interaction_type": row.interaction_type, "occurred_at": row.occurred_at,
        "recorder": row.recorder_code, "created_at": row.created_at,
        "updated_at": row.updated_at, "deleted_at": row.deleted_at,
    }


def _target_activity(row: ActivityRecord) -> dict:
    return {
        "activity_id": row.legacy_id, "org_id": str(row.org_id), "site_id": str(row.site_id),
        "activity_type": row.activity_type, "start_time": _utc_iso(row.start_time),
        "registered_count": row.registered_count, "checked_in_count": row.checked_in_count,
        "created_by": str(row.created_by), "created_at": _utc_iso(row.created_at),
        "updated_at": _utc_iso(row.updated_at),
        "deleted_at": _utc_iso(row.deleted_at) if row.deleted_at else None,
    }


def _target_interaction(row: InteractionRecord) -> dict:
    return {
        "interaction_id": row.legacy_id, "org_id": str(row.org_id), "site_id": str(row.site_id),
        "company_name": row.company_name, "contact_name": row.contact_name,
        "interaction_type": row.interaction_type, "occurred_at": _utc_iso(row.occurred_at),
        "recorder": row.recorder_name, "created_by": str(row.created_by),
        "created_at": _utc_iso(row.created_at), "updated_at": _utc_iso(row.updated_at),
        "deleted_at": _utc_iso(row.deleted_at) if row.deleted_at else None,
    }


def read_source_activities(session: Session) -> list[dict]:
    rows = session.execute(
        select(SourceActivityRecord).order_by(SourceActivityRecord.legacy_id)).scalars().all()
    return [_source_activity(r) for r in rows]


def read_source_interactions(session: Session) -> list[dict]:
    rows = session.execute(
        select(SourceInteractionRecord).order_by(SourceInteractionRecord.legacy_id)).scalars().all()
    return [_source_interaction(r) for r in rows]


def fetch_target_activities(session: Session, legacy_ids: list[str]) -> list[dict]:
    if not legacy_ids:
        return []
    rows = session.execute(
        select(ActivityRecord).where(ActivityRecord.legacy_id.in_(legacy_ids))
        .order_by(ActivityRecord.legacy_id)).scalars().all()
    return [_target_activity(r) for r in rows]


def fetch_target_interactions(session: Session, legacy_ids: list[str]) -> list[dict]:
    if not legacy_ids:
        return []
    rows = session.execute(
        select(InteractionRecord).where(InteractionRecord.legacy_id.in_(legacy_ids))
        .order_by(InteractionRecord.legacy_id)).scalars().all()
    return [_target_interaction(r) for r in rows]


def build_health_inputs_from_db(session: Session) -> list[dict]:
    """Recompute both health-score views from target interaction rows in PG."""
    target_rows = session.execute(select(InteractionRecord)).scalars().all()
    by_org: dict = {}
    for row in target_rows:
        by_org.setdefault(row.org_id, []).append({"interaction_type": row.interaction_type})
    health_rows = session.execute(
        select(HealthScoreRecord).order_by(HealthScoreRecord.org_code)).scalars().all()
    rows = []
    for h in health_rows:
        inter = by_org.get(h.org_id, [])
        rows.append({
            "org_id": h.org_code,
            "site_id": str(h.site_id),
            "historical_interaction_count": len(inter),
            "score_migrated": float(h.score_migrated),
            "score_recount_with_history": compute_health_score(inter, include_history=True),
            "score_recount_without_history": compute_health_score(inter, include_history=False),
        })
    return rows


def database_counts(session: Session) -> dict:
    models = {
        "src_activities": SourceActivityRecord, "src_interactions": SourceInteractionRecord,
        "activities": ActivityRecord, "interactions": InteractionRecord,
        "health_scores": HealthScoreRecord,
    }
    return {name: int(session.execute(select(func.count()).select_from(model)).scalar_one())
            for name, model in models.items()}
