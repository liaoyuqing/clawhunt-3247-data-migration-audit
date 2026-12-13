from migration_audit.interaction_audit import (audit_interactions,
                                               compare_interaction)
from migration_audit.config import AuditConfig

CFG = AuditConfig()


def itr(iid="INT-1", company="星澜科技（虚构001）", contact="虚构联系人-001",
        itype="企业拜访", occurred="2025-06-01T10:00:00", recorder="业务员-01"):
    return {
        "interaction_id": iid, "org_id": "ORG-1", "site_id": "S1",
        "company_name": company, "contact_name": contact,
        "interaction_type": itype, "occurred_at": occurred,
        "recorder": recorder,
    }


def test_identical_interaction_matches():
    r = compare_interaction(itr(), itr(), CFG)
    assert r.status == "match"


def test_company_diff_is_p1():
    r = compare_interaction(itr(), itr(company="云枢材料（虚构002）"), CFG)
    assert any(d.field == "company_name" and d.severity == "P1" for d in r.field_diffs)


def test_contact_diff_is_p2():
    r = compare_interaction(itr(), itr(contact="虚构联系人-999"), CFG)
    assert any(d.field == "contact_name" and d.severity == "P2" for d in r.field_diffs)


def test_type_diff_is_p2():
    r = compare_interaction(itr(), itr(itype="项目会议"), CFG)
    assert any(d.field == "interaction_type" and d.severity == "P2" for d in r.field_diffs)


def test_recorder_diff_is_p2():
    r = compare_interaction(itr(), itr(recorder="业务员-99"), CFG)
    assert any(d.field == "recorder" and d.severity == "P2" for d in r.field_diffs)


def test_time_small_drift_is_p3():
    r = compare_interaction(itr(occurred="2025-06-01T10:00:00"),
                            itr(occurred="2025-06-01T10:08:00"), CFG)
    assert any(d.field == "occurred_at" and d.severity == "P3" for d in r.field_diffs)


def test_time_large_drift_is_p2():
    r = compare_interaction(itr(occurred="2025-06-01T10:00:00"),
                            itr(occurred="2025-06-01T13:00:00"), CFG)
    assert any(d.field == "occurred_at" and d.severity == "P2" for d in r.field_diffs)


def test_missing_interaction_detected():
    src = [itr(iid="INT-1"), itr(iid="INT-2")]
    mig = [itr(iid="INT-1")]
    res = audit_interactions(src, mig, CFG)
    assert res["missing_in_migrated"] == ["INT-2"]


def test_all_five_fields_compared():
    # 五个字段各改一个值，应得到 5 条差异
    r = compare_interaction(
        itr(),
        itr(company="改公司", contact="改联系人", itype="资料索取",
            occurred="2025-07-01T00:00:00", recorder="业务员-88"), CFG)
    assert len(r.field_diffs) == 5
