"""Deterministic UUID mapping for legacy business keys.

The fictional legacy export uses readable codes (ACT-0001, ORG-0001, ...).
The PostgreSQL 16 target uses UUID identifiers. Namespace UUID v5 keeps the
mapping deterministic and lets the audit join legacy and target rows without
storing a second copy of business values.
"""

from __future__ import annotations

import uuid

NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, "clawhunt-3247-migration-audit")
SYSTEM_ACTOR = "S2-IMP-STUB"


def stable_uuid(entity: str, key: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, f"{entity}:{key}")


def org_uuid(org_code: str) -> uuid.UUID:
    return stable_uuid("org", str(org_code))


def site_uuid(site_code: str) -> uuid.UUID:
    return stable_uuid("site", str(site_code))


def actor_uuid(actor_code: str) -> uuid.UUID:
    return stable_uuid("actor", str(actor_code))


def activity_uuid(legacy_id: str) -> uuid.UUID:
    return stable_uuid("activity", str(legacy_id))


def interaction_uuid(legacy_id: str) -> uuid.UUID:
    return stable_uuid("interaction", str(legacy_id))


def health_uuid(org_code: str) -> uuid.UUID:
    return stable_uuid("health_score", str(org_code))


def source_activity_uuid(legacy_id: str) -> uuid.UUID:
    return stable_uuid("src_activity", str(legacy_id))


def source_interaction_uuid(legacy_id: str) -> uuid.UUID:
    return stable_uuid("src_interaction", str(legacy_id))
