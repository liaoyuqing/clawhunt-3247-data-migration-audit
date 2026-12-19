"""End-to-end tests against real PostgreSQL 16 migrated tables.

These tests require PG16_URL (SQLAlchemy PostgreSQL URL) and create a temporary
schema named by PG16_TEST_SCHEMA. They run the real Alembic migration and the
S2-IMP import stub; no migrated JSON snapshot is involved.
"""

import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from migration_audit.config import DEFAULT_CONFIG
from migration_audit.db import make_engine, schema_name
from migration_audit.faults import CLEAN_PLAN, DRILL_PLAN
from migration_audit.importer import import_source_dir
from migration_audit.pipeline import run_audit

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "source"
HAS_DB = bool(os.environ.get("PG16_URL"))


@pytest.fixture(scope="module")
def pg_env():
    if not HAS_DB:
        pytest.skip("PG16_URL not set; PostgreSQL 16 integration test skipped")
    schema = schema_name(os.environ.get("PG16_TEST_SCHEMA", "migration_audit_pytest"))
    old_schema = os.environ.get("PG16_SCHEMA")
    os.environ["PG16_SCHEMA"] = schema
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    try:
        command.upgrade(cfg, "head")
        engine = make_engine(schema)
        yield schema, engine
        engine.dispose()
        command.downgrade(cfg, "base")
        cleanup = make_engine(schema)
        with cleanup.begin() as conn:
            conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        cleanup.dispose()
    finally:
        if old_schema is None:
            os.environ.pop("PG16_SCHEMA", None)
        else:
            os.environ["PG16_SCHEMA"] = old_schema


@pytest.mark.skipif(not HAS_DB, reason="PG16_URL not set")
def test_full_audit_on_postgresql(tmp_path, pg_env):
    schema, engine = pg_env
    imported = import_source_dir(engine, SRC, DRILL_PLAN)
    assert imported["source_activities"] == 42
    assert imported["source_interactions"] == 156
    assert imported["mapped_activities"] == 41
    assert imported["mapped_interactions"] == 155
    assert imported["health_scores"] == 100
    assert imported["skipped_activities"] == ["ACT-0007"]
    assert imported["skipped_interactions"] == ["INT-0007"]

    bundle = run_audit(tmp_path, engine=engine, cfg=DEFAULT_CONFIG, schema=schema)
    act = bundle["activity"]
    inter = bundle["interaction"]
    health = bundle["health"]
    meta = bundle["meta"]
    assert meta["database_version"].startswith("PostgreSQL 16")
    assert meta["database_counts"] == {
        "src_activities": 42, "src_interactions": 156, "activities": 41,
        "interactions": 155, "health_scores": 100,
    }
    assert act["sample_size"] == 30
    assert inter["sample_size"] == 100
    assert act["matched"] == 25
    assert act["mismatched"] == 4
    assert len(act["missing_in_migrated"]) == 1
    assert inter["matched"] == 94
    assert inter["mismatched"] == 5
    assert len(inter["missing_in_migrated"]) == 1
    assert health["checked_orgs"] == 83
    assert health["uses_history_count"] == 70
    assert len(health["not_using_history"]) == 13
    assert bundle["issue_summary"]["total"] == 24
    assert bundle["issue_summary"]["by_severity"] == {"P1": 18, "P2": 5, "P3": 1}
    assert bundle["issue_summary"]["by_cause"] == {
        "整条漏导": 2, "映射规则错误": 5, "清洗改写": 2,
        "时间转换": 2, "健康分重算未取历史": 13,
    }
    for name in ("activities_check.csv", "interactions_check.csv",
                 "audit_report.md", "audit_result.json"):
        assert (tmp_path / name).exists()
    report = (tmp_path / "audit_report.md").read_text(encoding="utf-8")
    assert "按原因类别" in report
    assert "整条漏导" in report and "映射规则错误" in report
    assert "清洗改写" in report and "时间转换" in report
    assert "健康分重算未取历史" in report


@pytest.mark.skipif(not HAS_DB, reason="PG16_URL not set")
def test_reverse_control_clean_import_has_zero_issues(tmp_path, pg_env):
    """反向对照：同一导入桩在干净映射分支下写 PG16，问题清单必须为 0。"""
    schema, engine = pg_env
    imported = import_source_dir(engine, SRC, CLEAN_PLAN)
    assert imported["mapped_activities"] == 42
    assert imported["mapped_interactions"] == 156
    bundle = run_audit(tmp_path / "clean", engine=engine, cfg=DEFAULT_CONFIG, schema=schema)
    assert bundle["issue_summary"]["total"] == 0, (
        "干净数据不应产生问题，实际: %s" % bundle["issue_summary"])
    assert bundle["issue_summary"]["by_cause"] == {}
    assert bundle["activity"]["mismatched"] == 0
    assert bundle["activity"]["missing_in_migrated"] == []
    assert bundle["interaction"]["mismatched"] == 0
    assert bundle["interaction"]["missing_in_migrated"] == []
    assert bundle["health"]["not_using_history"] == []
    assert bundle["health"]["uses_history_count"] == bundle["health"]["checked_orgs"]


@pytest.mark.skipif(not HAS_DB, reason="PG16_URL not set")
def test_determinism_two_runs_identical(tmp_path, pg_env):
    schema, engine = pg_env
    import_source_dir(engine, SRC, DRILL_PLAN)
    a = run_audit(tmp_path / "a", engine=engine, cfg=DEFAULT_CONFIG, schema=schema)
    b = run_audit(tmp_path / "b", engine=engine, cfg=DEFAULT_CONFIG, schema=schema)
    assert a["issue_summary"] == b["issue_summary"]
    assert a["issues"] == b["issues"]
    assert a["activity"]["results"] == b["activity"]["results"]
    assert a["health"]["results"] == b["health"]["results"]


@pytest.mark.skipif(not HAS_DB, reason="PG16_URL not set")
def test_pg16_schema_has_unified_columns(pg_env):
    schema, engine = pg_env
    inspector = inspect(engine)
    tables = set(inspector.get_table_names(schema=schema))
    assert {"activities", "interactions", "health_scores",
            "src_activities", "src_interactions"}.issubset(tables)
    for table in ("activities", "interactions"):
        cols = {c["name"]: c for c in inspector.get_columns(table, schema=schema)}
        for name in ("id", "org_id", "site_id", "created_at", "created_by",
                     "updated_at", "deleted_at"):
            assert name in cols, f"{table}.{name} missing"
        assert str(cols["id"]["type"]) == "UUID"
        assert str(cols["org_id"]["type"]) == "UUID"
        assert str(cols["created_by"]["type"]) == "UUID"
    cols = {c["name"]: c for c in inspector.get_columns("activities", schema=schema)}
    assert cols["start_time"]["type"].timezone is True
    cols = {c["name"]: c for c in inspector.get_columns("interactions", schema=schema)}
    assert cols["occurred_at"]["type"].timezone is True


def test_no_migrated_json_snapshot_in_repo():
    data = ROOT / "data"
    assert not (data / "migrated").exists()
    json_files = sorted(p.name for p in data.rglob("*.json"))
    assert json_files == ["activities_source.json", "interactions_source.json"]
