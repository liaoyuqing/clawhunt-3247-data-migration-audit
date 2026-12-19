"""PostgreSQL 16 connection helpers. The DSN and schema come only from env."""

from __future__ import annotations

import os
import re

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

SCHEMA_RE = re.compile(r"^[a-z_][a-z0-9_]*$")


class DatabaseConfigError(RuntimeError):
    pass


def database_url() -> str:
    url = os.environ.get("PG16_URL", "").strip()
    if not url:
        raise DatabaseConfigError("PG16_URL is required (PostgreSQL 16 SQLAlchemy URL)")
    return url


def schema_name(override: str | None = None) -> str:
    schema = (override or os.environ.get("PG16_SCHEMA") or "migration_audit").strip()
    if not SCHEMA_RE.match(schema):
        raise DatabaseConfigError("PG16_SCHEMA must be a lowercase SQL identifier")
    return schema


def make_engine(schema: str | None = None, url: str | None = None) -> Engine:
    """Create an engine whose sessions resolve unqualified tables in *schema*."""
    schema = schema_name(schema)
    return create_engine(
        url or database_url(),
        pool_pre_ping=True,
        connect_args={"options": f"-csearch_path={schema}"},
    )


def server_version(engine: Engine) -> str:
    with engine.connect() as conn:
        raw = conn.execute(text("SELECT current_setting('server_version')")).scalar_one()
    return f"PostgreSQL {raw}"
