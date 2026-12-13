"""Convenience entry point: python -m src.main --source-dir ... --migrated-dir ... --out-dir ..."""
from migration_audit.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
