"""Fault catalog for the fictional S2-IMP drill.

The catalog does not contain migrated rows. Each selector below switches on a
faulty branch *inside the import mapping* while rows are being written to the
PostgreSQL 16 target tables. The clean profile disables every branch and is
used by the reverse-control test.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta


@dataclass(frozen=True)
class FaultPlan:
    activity_missing: frozenset = field(default_factory=frozenset)
    activity_registered: frozenset = field(default_factory=frozenset)
    activity_checked_in: frozenset = field(default_factory=frozenset)
    activity_type: frozenset = field(default_factory=frozenset)
    interaction_missing: frozenset = field(default_factory=frozenset)
    interaction_company: frozenset = field(default_factory=frozenset)
    interaction_contact: frozenset = field(default_factory=frozenset)
    interaction_type: frozenset = field(default_factory=frozenset)
    interaction_recorder: frozenset = field(default_factory=frozenset)
    # legacy id -> offset wrongly added during timestamp conversion
    activity_time_offsets: tuple = ()
    interaction_time_offsets: tuple = ()
    # org codes whose health score rebuild accidentally uses the without-history branch
    health_without_history: frozenset = field(default_factory=frozenset)


SUSPECT_HEALTH_ORGS = frozenset(f"ORG-{i:04d}" for i in range(3, 101, 7))

# The only schedule used by the delivered evidence run (fictional drill data).
DRILL_PLAN = FaultPlan(
    activity_missing=frozenset({"ACT-0007"}),
    activity_registered=frozenset({"ACT-0003"}),
    activity_checked_in=frozenset({"ACT-0011"}),
    activity_type=frozenset({"ACT-0015"}),
    interaction_missing=frozenset({"INT-0007"}),
    interaction_company=frozenset({"INT-0002"}),
    interaction_contact=frozenset({"INT-0006"}),
    interaction_type=frozenset({"INT-0010"}),
    interaction_recorder=frozenset({"INT-0030"}),
    activity_time_offsets=(("ACT-0019", timedelta(hours=2)), ("ACT-0022", timedelta(minutes=12))),
    interaction_time_offsets=(("INT-0018", timedelta(hours=3)), ("INT-0025", timedelta(minutes=8))),
    health_without_history=SUSPECT_HEALTH_ORGS,
)

# Reverse control: same source data, every mapping branch is correct.
CLEAN_PLAN = FaultPlan()
