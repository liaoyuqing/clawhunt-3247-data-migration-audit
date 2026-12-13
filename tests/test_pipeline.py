import json
import shutil
from pathlib import Path

import pytest

from migration_audit.config import AuditConfig, DEFAULT_CONFIG
from migration_audit.healthscore_stub import compute_health_score
from migration_audit.pipeline import run_audit

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "source"
MIG = ROOT / "data" / "migrated"


def test_full_audit_on_fixtures_reproducible(tmp_path):
    bundle = run_audit(SRC, MIG, tmp_path, DEFAULT_CONFIG)
    act = bundle["activity"]
    inter = bundle["interaction"]
    health = bundle["health"]

    # 抽样数量必须符合工单口径：30 场活动 / 100 条互动
    assert act["sample_size"] == 30
    assert inter["sample_size"] == 100

    # 埋点后的可复现结果（固定种子）
    assert act["matched"] == 25
    assert act["mismatched"] == 4
    assert len(act["missing_in_migrated"]) == 1
    assert inter["matched"] == 94
    assert inter["mismatched"] == 5
    assert len(inter["missing_in_migrated"]) == 1

    # 健康分检查应识别出「未使用历史互动」的企业
    assert health["checked_orgs"] > 0
    assert health["uses_history_count"] < health["checked_orgs"]
    assert len(health["not_using_history"]) > 0

    # 证据文件全部生成
    for name in ("activities_check.csv", "interactions_check.csv",
                 "audit_report.md", "audit_result.json"):
        assert (tmp_path / name).exists()


def test_reverse_control_clean_data_has_zero_issues(tmp_path):
    """反向对照：把迁移后数据换成与源一致的干净数据，问题清单必须为 0。

    这条用例证明核对脚本不是恒绿——它在埋了缺陷的数据上会变红，在干净数据上才变绿。
    """
    src = tmp_path / "src"
    mig = tmp_path / "mig"
    src.mkdir()
    mig.mkdir()

    acts = json.loads((SRC / "activities_source.json").read_text(encoding="utf-8"))
    ints = json.loads((SRC / "interactions_source.json").read_text(encoding="utf-8"))
    shutil.copy(SRC / "activities_source.json", src / "activities_source.json")
    shutil.copy(SRC / "interactions_source.json", src / "interactions_source.json")

    # 干净的迁移后库：活动、互动与源完全一致
    (mig / "activities_migrated.json").write_text(
        json.dumps(acts, ensure_ascii=False), encoding="utf-8")
    (mig / "interactions_migrated.json").write_text(
        json.dumps(ints, ensure_ascii=False), encoding="utf-8")

    # 健康分全部按「含历史」重算，且历史确实体现贡献
    by_org = {}
    for r in ints["interactions"]:
        by_org.setdefault(r["org_id"], []).append(r)
    rows = []
    for org, reclist in sorted(by_org.items()):
        with_h = compute_health_score(reclist, include_history=True)
        without_h = compute_health_score(reclist, include_history=False)
        rows.append({
            "org_id": org, "site_id": reclist[0]["site_id"],
            "historical_interaction_count": len(reclist),
            "score_migrated": with_h,
            "score_recount_with_history": with_h,
            "score_recount_without_history": without_h,
        })
    (mig / "health_scores.json").write_text(
        json.dumps({"health_scores": rows}, ensure_ascii=False), encoding="utf-8")

    bundle = run_audit(src, mig, tmp_path / "out", DEFAULT_CONFIG)
    assert bundle["issue_summary"]["total"] == 0, (
        "干净数据不应产生问题，实际: %s" % bundle["issue_summary"])
    assert bundle["activity"]["mismatched"] == 0
    assert bundle["interaction"]["mismatched"] == 0
    assert bundle["health"]["not_using_history"] == []


def test_determinism_two_runs_identical(tmp_path):
    a = run_audit(SRC, MIG, tmp_path / "a", DEFAULT_CONFIG)
    b = run_audit(SRC, MIG, tmp_path / "b", DEFAULT_CONFIG)
    assert a["issue_summary"] == b["issue_summary"]
    assert a["activity"]["matched"] == b["activity"]["matched"]
