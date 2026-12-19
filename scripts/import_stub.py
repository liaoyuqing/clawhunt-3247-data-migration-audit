"""S2-IMP import stub entry point: fictional source JSON -> PostgreSQL 16.

The stub stages the source rows, maps them into the unified activities and
interactions tables and rebuilds health scores from the materialized
interactions. Use --mode clean only for the reverse-control run; the delivered
evidence uses the default drill profile where the documented mapping faults
occur during import.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from migration_audit.db import make_engine, schema_name, server_version  # noqa: E402
from migration_audit.faults import CLEAN_PLAN, DRILL_PLAN  # noqa: E402
from migration_audit.importer import import_source_dir  # noqa: E402


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="S2-IMP PostgreSQL 16 import stub")
    parser.add_argument("--source-dir", default=str(ROOT / "data" / "source"))
    parser.add_argument("--schema", default=None)
    parser.add_argument("--mode", choices=("drill", "clean"), default="drill")
    args = parser.parse_args(argv)
    schema = schema_name(args.schema)
    engine = make_engine(schema)
    try:
        print(f"数据库：{server_version(engine)}；schema：{schema}")
        plan = DRILL_PLAN if args.mode == "drill" else CLEAN_PLAN
        result = import_source_dir(engine, args.source_dir, plan)
    finally:
        engine.dispose()
    print(f"导入完成 mode={args.mode}")
    print(f"源文件暂存：activities={result['source_activities']} interactions={result['source_interactions']}")
    print(f"映射写入目标表：activities={result['mapped_activities']} interactions={result['mapped_interactions']} health_scores={result['health_scores']}")
    print(f"映射阶段跳过（整条漏导）：activities={result['skipped_activities']} interactions={result['skipped_interactions']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
