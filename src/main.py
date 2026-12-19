"""Entry point: python src/main.py --out-dir docs/evidence (reads PG16_URL / PG16_SCHEMA)."""
from migration_audit.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
