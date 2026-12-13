from migration_audit.config import AuditConfig
from migration_audit.issues import build_issue_list, summarize_issues

CFG = AuditConfig()


def empty_result():
    return {"results": [], "sample_size": 0, "matched": 0,
            "mismatched": 0, "missing_in_migrated": []}


def test_empty_inputs_give_no_issues():
    issues = build_issue_list(empty_result(), empty_result(), {"results": []}, CFG)
    assert issues == []


def test_activity_missing_becomes_p1():
    act = {"results": [{"record_id": "ACT-9", "status": "missing_in_migrated",
                        "max_severity": "P1", "field_diffs": []}],
           "sample_size": 1, "matched": 0, "mismatched": 0,
           "missing_in_migrated": ["ACT-9"]}
    issues = build_issue_list(act, empty_result(), {"results": []}, CFG)
    assert len(issues) == 1
    assert issues[0]["severity"] == "P1"
    assert issues[0]["category"] == "活动"


def test_issue_sorting_by_severity():
    act = {"results": [{"record_id": "ACT-1", "status": "mismatch",
                        "max_severity": "P2",
                        "field_diffs": [{"field": "activity_type",
                                          "source_value": "a", "migrated_value": "b",
                                          "severity": "P2", "note": "n"}]}],
           "sample_size": 1, "matched": 0, "mismatched": 1,
           "missing_in_migrated": []}
    inter = {"results": [{"record_id": "INT-1", "status": "mismatch",
                          "max_severity": "P1",
                          "field_diffs": [{"field": "company_name",
                                            "source_value": "a", "migrated_value": "b",
                                            "severity": "P1", "note": "n"}]}],
             "sample_size": 1, "matched": 0, "mismatched": 1,
             "missing_in_migrated": []}
    issues = build_issue_list(act, inter, {"results": []}, CFG)
    assert issues[0]["severity"] == "P1"
    assert issues[1]["severity"] == "P2"


def test_summarize_counts():
    issues = [
        {"severity": "P1", "category": "活动"},
        {"severity": "P1", "category": "互动"},
        {"severity": "P3", "category": "活动"},
    ]
    s = summarize_issues(issues)
    assert s["total"] == 3
    assert s["by_severity"]["P1"] == 2
    assert s["by_severity"]["P3"] == 1
    assert s["by_category"]["活动"] == 2
