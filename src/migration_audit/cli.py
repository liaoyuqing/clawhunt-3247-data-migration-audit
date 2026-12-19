"""Command-line entry point for the PostgreSQL 16 migration sampling audit."""

from __future__ import annotations

import argparse
import sys

from .config import AuditConfig, DEFAULT_CONFIG
from .db import make_engine, schema_name, server_version
from .pipeline import run_audit


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="migration-audit",
        description="活动与互动记录迁移抽样核对（虚构数据，直接查询 PostgreSQL 16）",
    )
    p.add_argument("--out-dir", required=True, help="证据输出目录")
    p.add_argument("--schema", default=None,
                   help="PostgreSQL schema（默认读 PG16_SCHEMA；连接串只读 PG16_URL）")
    p.add_argument("--seed", type=int, default=DEFAULT_CONFIG.sample_seed)
    p.add_argument("--activities", type=int, default=DEFAULT_CONFIG.activity_sample_size)
    p.add_argument("--interactions", type=int, default=DEFAULT_CONFIG.interaction_sample_size)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    cfg = AuditConfig(
        activity_sample_size=args.activities,
        interaction_sample_size=args.interactions,
        sample_seed=args.seed,
    )
    engine = make_engine(schema_name(args.schema))
    try:
        print(f"数据库：{server_version(engine)}")
        bundle = run_audit(args.out_dir, engine=engine, cfg=cfg, schema=args.schema)
    finally:
        engine.dispose()
    meta = bundle["meta"]
    act = bundle["activity"]
    inter = bundle["interaction"]
    health = bundle["health"]
    summary = bundle["issue_summary"]
    print("=== 抽样核对完成 ===")
    print("schema：{}；库内行数：{}".format(meta["schema"], "，".join(
        f"{k}={v}" for k, v in meta["database_counts"].items())))
    print(f"活动：抽样 {act['sample_size']}，一致 {act['matched']}，差异 {act['mismatched']}，"
          f"缺失 {len(act['missing_in_migrated'])}")
    print(f"互动：抽样 {inter['sample_size']}，一致 {inter['matched']}，差异 {inter['mismatched']}，"
          f"缺失 {len(inter['missing_in_migrated'])}")
    print(f"健康分：受检企业 {health['checked_orgs']}，确认使用历史互动 {health['uses_history_count']}")
    print(f"问题清单：共 {summary['total']} 条 "
          f"(P1={summary['by_severity'].get('P1', 0)}, "
          f"P2={summary['by_severity'].get('P2', 0)}, "
          f"P3={summary['by_severity'].get('P3', 0)})")
    print("原因分类：" + "，".join(f"{k}={v}" for k, v in summary["by_cause"].items()))
    print(f"证据目录：{args.out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
