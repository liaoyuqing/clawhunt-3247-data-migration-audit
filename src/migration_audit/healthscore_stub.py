"""Interface stub for the S2-IMP member health-score calculator.

The real health-score service belongs to another work package (S2-IMP historical
data cleaning & import). This module is a *stub* that reimplements the documented
contract so the audit can independently recompute what the migrated score should
be, with and without the historical interaction records.

CONTRACT (agreed with S2-IMP):
  score(org) = clamp(BASE + sum(weight(interaction_type) for interaction in org), 0, 100)
  - BASE = 60.0
  - weights are fictional points per interaction type (see TYPE_WEIGHTS)
  - rounding is to 2 decimals (banker-free: half-up)

When the real S2-IMP service is available, replace ``compute_health_score`` with a
thin client that calls it; the audit layer only depends on this function signature.
"""

from __future__ import annotations

BASE_SCORE = 60.0

TYPE_WEIGHTS = {
    "企业拜访": 2.0,
    "电话沟通": 1.0,
    "邮件往来": 0.5,
    "项目会议": 3.0,
    "活动出席": 1.5,
    "资料索取": 0.5,
}


def weight_of(interaction_type: str) -> float:
    return TYPE_WEIGHTS.get(interaction_type, 0.5)


def compute_health_score(interactions: list, include_history: bool = True) -> float:
    """Recompute an org health score from its interaction records.

    When *include_history* is False the interaction contribution is skipped, which
    models a migration that dropped the historical interactions.
    """
    total = BASE_SCORE
    if include_history:
        for row in interactions:
            total += weight_of(str(row.get("interaction_type")))
    total = max(0.0, min(100.0, total))
    return round(total + 1e-9, 2)
