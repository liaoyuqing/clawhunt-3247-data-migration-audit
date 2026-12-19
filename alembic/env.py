"""Alembic environment: schema comes from PG16_SCHEMA, DSN only from PG16_URL."""

from __future__ import annotations

from alembic import context
from logging.config import fileConfig
from sqlalchemy import text

from migration_audit.db import make_engine, schema_name
from migration_audit.models import Base

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)
target_metadata = Base.metadata


def run_migrations_online() -> None:
    schema = schema_name()
    engine = make_engine(schema)
    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=schema,
            include_schemas=False,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    raise RuntimeError("offline mode is not supported; run against PostgreSQL 16")
else:
    run_migrations_online()
