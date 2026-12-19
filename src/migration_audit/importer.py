"""S2-IMP import stub: map fictional source rows into PostgreSQL 16 target tables.

Flow:  source JSON -> src_* staging tables -> mapping / cleaning / timestamp
conversion -> activities, interactions -> health score rebuild from the
materialized interactions -> health_scores. The delivered drill uses DRILL_PLAN:
faulty mapping rules execute while target rows are built for INSERT. No migrated
JSON snapshot and no post-insert value patch exist.
"""

from __future__ import annotations

import datetime as dt
import decimal
from pathlib import Path

from sqlalchemy import delete, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from .faults import DRILL_PLAN, FaultPlan
from .healthscore_stub import compute_health_score
from .ids import (SYSTEM_ACTOR, actor_uuid, activity_uuid, health_uuid,
                  interaction_uuid, org_uuid, site_uuid, source_activity_uuid,
                  source_interaction_uuid)
from .loader import load_activities, load_interactions
from .models import (ActivityRecord, HealthScoreRecord, InteractionRecord,
                     SourceActivityRecord, SourceInteractionRecord)

UTC = dt.timezone.utc
# Fixed fictional import instant so rebuilt score rows are reproducible.
IMPORT_TIME = dt.datetime(2026, 1, 1, 0, 0, 0, tzinfo=UTC)


def _utc(raw: str) -> dt.datetime:
    """Treat a naive legacy timestamp as UTC and return an aware UTC value."""
    value = dt.datetime.fromisoformat(str(raw).strip().replace("Z", "+00:00"))
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _faulty_activity_type(value: str) -> str:
    # Enum fallback table collides resource-match with member-assembly.
    if value == "会员大会":
        return "企业走访"
    return "会员大会"


def _faulty_interaction_type(value: str) -> str:
    # Interaction enum lookup falls through to the wrong bucket.
    if value == "资料索取":
        return "邮件往来"
    return "资料索取"


def _offset_map(pairs) -> dict:
    return {rid: delta for rid, delta in pairs}


def _map_activity(row: dict, plan: FaultPlan) -> dict | None:
    rid = str(row["activity_id"])
    if rid in plan.activity_missing:
        # Pre-filter drops the whole legacy row before any INSERT.
        return None
    registered = int(row["registered_count"])
    checked = int(row["checked_in_count"])
    if rid in plan.activity_registered:
        # Faulty count mapping applies the +5 batch delta twice.
        registered += 5
    if rid in plan.activity_checked_in:
        # Faulty count mapping subtracts three reversals that do not exist.
        checked = max(0, checked - 3)
    activity_type = str(row["activity_type"])
    if rid in plan.activity_type:
        activity_type = _faulty_activity_type(activity_type)
    start_time = _utc(row["start_time"])
    offset = _offset_map(plan.activity_time_offsets).get(rid)
    if offset is not None:
        # Faulty timestamp conversion adds an extra fixed offset.
        start_time = start_time + offset
    return {
        "id": activity_uuid(rid),
        "legacy_id": rid,
        "org_id": org_uuid(row["org_id"]),
        "site_id": site_uuid(row["site_id"]),
        "created_at": _utc(row["created_at"]),
        "created_by": actor_uuid(row["created_by"]),
        "updated_at": _utc(row["updated_at"]),
        "deleted_at": _utc(row["deleted_at"]) if row.get("deleted_at") else None,
        "activity_type": activity_type,
        "start_time": start_time,
        "registered_count": registered,
        "checked_in_count": checked,
    }


def _map_interaction(row: dict, plan: FaultPlan) -> dict | None:
    rid = str(row["interaction_id"])
    if rid in plan.interaction_missing:
        return None
    company_name = str(row["company_name"])
    contact_name = str(row["contact_name"])
    interaction_type = str(row["interaction_type"])
    recorder_name = str(row["recorder"])
    if rid in plan.interaction_company:
        # Cleaning rewrite corrupts the parenthesized synthetic marker.
        company_name = company_name.replace("（虚构", "（迁改虚构")
    if rid in plan.interaction_contact:
        # Cleaning rule appends a change suffix unconditionally.
        contact_name = contact_name + "-变更"
    if rid in plan.interaction_type:
        interaction_type = _faulty_interaction_type(interaction_type)
    if rid in plan.interaction_recorder:
        # Recorder lookup falls back to a default salesperson.
        recorder_name = "业务员-99"
    occurred_at = _utc(row["occurred_at"])
    offset = _offset_map(plan.interaction_time_offsets).get(rid)
    if offset is not None:
        # Timezone conversion is applied on top of an already converted value.
        occurred_at = occurred_at + offset
    return {
        "id": interaction_uuid(rid),
        "legacy_id": rid,
        "org_id": org_uuid(row["org_id"]),
        "site_id": site_uuid(row["site_id"]),
        "created_at": _utc(row["created_at"]),
        "created_by": actor_uuid(recorder_name),
        "updated_at": _utc(row["updated_at"]),
        "deleted_at": _utc(row["deleted_at"]) if row.get("deleted_at") else None,
        "company_name": company_name,
        "contact_name": contact_name,
        "interaction_type": interaction_type,
        "occurred_at": occurred_at,
        "recorder": actor_uuid(recorder_name),
        "recorder_name": recorder_name,
    }


def _clear(session: Session) -> None:
    for model in (HealthScoreRecord, InteractionRecord, ActivityRecord,
                  SourceInteractionRecord, SourceActivityRecord):
        session.execute(delete(model))


def _stage_sources(session: Session, source_dir: Path) -> None:
    acts = load_activities(source_dir / "activities_source.json")["activities"]
    ints = load_interactions(source_dir / "interactions_source.json")["interactions"]
    session.add_all([SourceActivityRecord(
        id=source_activity_uuid(r["activity_id"]), legacy_id=r["activity_id"],
        org_code=r["org_id"], site_code=r["site_id"], activity_type=r["activity_type"],
        start_time=str(r["start_time"]), registered_count=int(r["registered_count"]),
        checked_in_count=int(r["checked_in_count"]), created_by_code=r["created_by"],
        created_at=str(r["created_at"]), updated_at=str(r["updated_at"]),
        deleted_at=(str(r["deleted_at"]) if r.get("deleted_at") else None),
    ) for r in acts])
    session.add_all([SourceInteractionRecord(
        id=source_interaction_uuid(r["interaction_id"]), legacy_id=r["interaction_id"],
        org_code=r["org_id"], site_code=r["site_id"], company_name=r["company_name"],
        contact_name=r["contact_name"], interaction_type=r["interaction_type"],
        occurred_at=str(r["occurred_at"]), recorder_code=r["recorder"],
        created_at=str(r["created_at"]), updated_at=str(r["updated_at"]),
        deleted_at=(str(r["deleted_at"]) if r.get("deleted_at") else None),
    ) for r in ints])
    session.flush()


def _staged_activities(session: Session) -> list[dict]:
    """Re-read staged activity rows from PostgreSQL for the mapping step."""
    rows = session.execute(
        select(SourceActivityRecord).order_by(SourceActivityRecord.legacy_id)).scalars().all()
    return [{
        "activity_id": row.legacy_id, "org_id": row.org_code, "site_id": row.site_code,
        "activity_type": row.activity_type, "start_time": row.start_time,
        "registered_count": row.registered_count, "checked_in_count": row.checked_in_count,
        "created_by": row.created_by_code, "created_at": row.created_at,
        "updated_at": row.updated_at, "deleted_at": row.deleted_at,
    } for row in rows]


def _staged_interactions(session: Session) -> list[dict]:
    """Re-read staged interaction rows from PostgreSQL for the mapping step."""
    rows = session.execute(
        select(SourceInteractionRecord).order_by(SourceInteractionRecord.legacy_id)).scalars().all()
    return [{
        "interaction_id": row.legacy_id, "org_id": row.org_code, "site_id": row.site_code,
        "company_name": row.company_name, "contact_name": row.contact_name,
        "interaction_type": row.interaction_type, "occurred_at": row.occurred_at,
        "recorder": row.recorder_code, "created_at": row.created_at,
        "updated_at": row.updated_at, "deleted_at": row.deleted_at,
    } for row in rows]


def _rebuild_health_scores(session: Session, plan: FaultPlan) -> int:
    """Rebuild scores from target interaction rows already materialized in PG."""
    target_rows = session.execute(select(InteractionRecord)).scalars().all()
    by_org: dict = {}
    for row in target_rows:
        by_org.setdefault(row.org_id, []).append({"interaction_type": row.interaction_type})

    staged = session.execute(
        select(SourceInteractionRecord.org_code, SourceInteractionRecord.site_code)
        .order_by(SourceInteractionRecord.legacy_id)).all()
    site_by_org: dict = {}
    for org_code, site_code in staged:
        site_by_org.setdefault(org_code, site_code)

    created_by = actor_uuid(SYSTEM_ACTOR)
    count = 0
    for org_code in sorted(site_by_org):
        inter = by_org.get(org_uuid(org_code), [])
        with_history = compute_health_score(inter, include_history=True)
        without_history = compute_health_score(inter, include_history=False)
        use_without = org_code in plan.health_without_history and len(inter) > 0
        score = without_history if use_without else with_history
        session.add(HealthScoreRecord(
            id=health_uuid(org_code), org_id=org_uuid(org_code), org_code=org_code,
            site_id=site_uuid(site_by_org[org_code]), created_at=IMPORT_TIME,
            created_by=created_by, updated_at=IMPORT_TIME, deleted_at=None,
            score_migrated=decimal.Decimal(str(score)),
        ))
        count += 1
    session.flush()
    return count


def import_source_dir(engine: Engine, source_dir: str | Path,
                      plan: FaultPlan = DRILL_PLAN) -> dict:
    """Stage source rows and run the import mapping against PostgreSQL 16."""
    source_dir = Path(source_dir)
    with Session(engine) as session:
        with session.begin():
            _clear(session)
            _stage_sources(session, source_dir)
            acts = _staged_activities(session)
            ints = _staged_interactions(session)
            mapped_acts = [m for m in (_map_activity(r, plan) for r in acts) if m is not None]
            mapped_ints = [m for m in (_map_interaction(r, plan) for r in ints) if m is not None]
            session.add_all([ActivityRecord(**m) for m in mapped_acts])
            session.add_all([InteractionRecord(**m) for m in mapped_ints])
            session.flush()
            health_count = _rebuild_health_scores(session, plan)
    return {
        "source_activities": len(acts),
        "source_interactions": len(ints),
        "mapped_activities": len(mapped_acts),
        "mapped_interactions": len(mapped_ints),
        "health_scores": health_count,
        "skipped_activities": sorted(set(r["activity_id"] for r in acts) - set(m["legacy_id"] for m in mapped_acts)),
        "skipped_interactions": sorted(set(r["interaction_id"] for r in ints) - set(m["legacy_id"] for m in mapped_ints)),
    }
