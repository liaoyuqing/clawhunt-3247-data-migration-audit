from migration_audit.sampling import (sample_activities, sample_interactions,
                                      sample_records)


def make_rows(n, prefix="X"):
    return [{"id": f"{prefix}-{i:04d}", "v": i} for i in range(n)]


def test_sample_size_exact():
    rows = make_rows(50)
    out = sample_records(rows, 10, 42, "id")
    assert len(out) == 10


def test_sample_is_deterministic():
    rows = make_rows(50)
    a = sample_records(rows, 10, 7, "id")
    b = sample_records(list(reversed(rows)), 10, 7, "id")
    assert [r["id"] for r in a] == [r["id"] for r in b]


def test_sample_returns_sorted_subset():
    rows = make_rows(50)
    out = sample_records(rows, 12, 99, "id")
    ids = [r["id"] for r in out]
    assert ids == sorted(ids)
    assert len(set(ids)) == 12


def test_sample_smaller_pool_returns_all():
    rows = make_rows(5)
    out = sample_records(rows, 10, 1, "id")
    assert len(out) == 5


def test_different_seed_differs():
    rows = make_rows(100)
    a = [r["id"] for r in sample_records(rows, 10, 1, "id")]
    b = [r["id"] for r in sample_records(rows, 10, 2, "id")]
    assert a != b


def test_sample_activities_and_interactions_helpers():
    acts = [{"activity_id": f"A-{i:03d}"} for i in range(40)]
    ints = [{"interaction_id": f"I-{i:03d}"} for i in range(200)]
    assert len(sample_activities(acts, 30, 5)) == 30
    assert len(sample_interactions(ints, 100, 5)) == 100
