"""Deterministic sampling of activities and interactions.

Sampling is seeded so the same dataset always yields the same sample, which is
what makes the audit reproducible for the reviewer.
"""

from __future__ import annotations

import random
from typing import Sequence


def sample_records(rows: Sequence[dict], size: int, seed: int, id_key: str) -> list[dict]:
    """Return a deterministic sample of *size* records from *rows*.

    Records are first sorted by their id so input ordering does not affect the
    sample, then a seeded RNG picks *size* distinct records. If the pool is
    smaller than *size*, the whole pool is returned (and the caller reports it).
    """
    ordered = sorted(rows, key=lambda r: str(r.get(id_key, "")))
    if len(ordered) <= size:
        return list(ordered)
    rng = random.Random(seed)
    picked = rng.sample(range(len(ordered)), size)
    picked.sort()
    return [ordered[i] for i in picked]


def sample_activities(rows: Sequence[dict], size: int, seed: int) -> list[dict]:
    return sample_records(rows, size, seed, "activity_id")


def sample_interactions(rows: Sequence[dict], size: int, seed: int) -> list[dict]:
    return sample_records(rows, size, seed, "interaction_id")
