from migration_audit.config import AuditConfig
from migration_audit.healthscore_audit import audit_health
from migration_audit.healthscore_stub import compute_health_score, weight_of

CFG = AuditConfig()


def test_weight_known_types():
    assert weight_of("企业拜访") == 2.0
    assert weight_of("项目会议") == 3.0


def test_weight_unknown_default():
    assert weight_of("未知类型") == 0.5


def test_score_without_history_is_base():
    inter = [{"interaction_type": "企业拜访"}]
    assert compute_health_score(inter, include_history=False) == 60.0


def test_score_with_history_adds_weights():
    inter = [{"interaction_type": "企业拜访"}, {"interaction_type": "项目会议"}]
    assert compute_health_score(inter, include_history=True) == 65.0


def test_score_clamped_to_100():
    inter = [{"interaction_type": "项目会议"} for _ in range(50)]
    assert compute_health_score(inter, include_history=True) == 100.0


def health_row(org, migrated, with_h, without_h, cnt):
    return {
        "org_id": org, "site_id": "S1",
        "historical_interaction_count": cnt,
        "score_migrated": migrated,
        "score_recount_with_history": with_h,
        "score_recount_without_history": without_h,
    }


def test_health_used_history_match():
    rows = [health_row("ORG-1", 65.0, 65.0, 60.0, 3)]
    res = audit_health(["ORG-1"], rows, CFG)
    assert res["uses_history_count"] == 1
    assert res["not_using_history"] == []


def test_health_not_using_history_flagged():
    # 迁移分数等于不含历史的重算 => 未使用历史互动
    rows = [health_row("ORG-2", 60.0, 65.0, 60.0, 3)]
    res = audit_health(["ORG-2"], rows, CFG)
    assert res["uses_history_count"] == 0
    assert "ORG-2" in res["not_using_history"]


def test_health_no_interaction_effect_flagged():
    # 有历史互动但含/不含重算一致，说明历史未体现贡献
    rows = [health_row("ORG-3", 60.0, 60.0, 60.0, 5)]
    res = audit_health(["ORG-3"], rows, CFG)
    assert "ORG-3" in res["not_using_history"]


def test_health_missing_org():
    res = audit_health(["ORG-404"], [], CFG)
    assert res["missing_orgs"] == ["ORG-404"]
