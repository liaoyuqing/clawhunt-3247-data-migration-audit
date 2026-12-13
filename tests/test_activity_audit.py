from migration_audit.activity_audit import audit_activities, compare_activity
from migration_audit.config import AuditConfig

CFG = AuditConfig()


def act(aid="ACT-1", rtype="招商路演", start="2025-05-01T09:00:00", reg=50, chk=30):
    return {
        "activity_id": aid, "org_id": "ORG-1", "site_id": "S1",
        "activity_type": rtype, "start_time": start,
        "registered_count": reg, "checked_in_count": chk,
        "created_by": "业务员-01",
    }


def test_identical_activity_matches():
    r = compare_activity(act(), act(), CFG)
    assert r.status == "match"
    assert r.field_diffs == []


def test_registered_count_diff_is_p1():
    mig = act(reg=55)
    r = compare_activity(act(reg=50), mig, CFG)
    assert r.status == "mismatch"
    assert any(d.field == "registered_count" and d.severity == "P1" for d in r.field_diffs)


def test_checked_in_count_diff_is_p1():
    r = compare_activity(act(chk=30), act(chk=28), CFG)
    assert any(d.field == "checked_in_count" and d.severity == "P1" for d in r.field_diffs)


def test_checked_in_greater_than_registered_flagged():
    r = compare_activity(act(reg=30, chk=30), act(reg=30, chk=35), CFG)
    fields = [d.field for d in r.field_diffs]
    assert "checked_in_count" in fields


def test_activity_type_alias_is_tolerated():
    # 源写全称，迁移写成别名（同一类型），不应报不一致
    src = act(rtype="招商路演")
    mig = act(rtype="路演")
    r = compare_activity(src, mig, CFG)
    assert r.status == "match"


def test_activity_type_real_change_is_p2():
    r = compare_activity(act(rtype="招商路演"), act(rtype="会员大会"), CFG)
    assert any(d.field == "activity_type" and d.severity == "P2" for d in r.field_diffs)


def test_time_within_tolerance_is_p3():
    r = compare_activity(act(start="2025-05-01T09:00:00"),
                         act(start="2025-05-01T09:12:00"), CFG)
    assert any(d.field == "start_time" and d.severity == "P3" for d in r.field_diffs)


def test_time_beyond_tolerance_is_p2():
    r = compare_activity(act(start="2025-05-01T09:00:00"),
                         act(start="2025-05-01T11:00:00"), CFG)
    assert any(d.field == "start_time" and d.severity == "P2" for d in r.field_diffs)


def test_missing_in_migrated_is_detected():
    src = [act(aid="ACT-1"), act(aid="ACT-2")]
    mig = [act(aid="ACT-1")]
    res = audit_activities(src, mig, CFG)
    assert res["missing_in_migrated"] == ["ACT-2"]
    assert res["matched"] == 1


def test_audit_activities_counts():
    src = [act(aid=f"ACT-{i}", reg=10, chk=5) for i in range(5)]
    mig = [act(aid=f"ACT-{i}", reg=10, chk=5) for i in range(5)]
    mig[0]["registered_count"] = 99
    res = audit_activities(src, mig, CFG)
    assert res["sample_size"] == 5
    assert res["mismatched"] == 1
    assert res["matched"] == 4