"""Initial PostgreSQL 16 schema: staging, unified activity/interaction, health.

Revision ID: 0001_pg16_initial
Revises:
Create Date: 2026-12-20
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_pg16_initial"
down_revision = None
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)
TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "src_activities",
        sa.Column("id", UUID, nullable=False),
        sa.Column("legacy_id", sa.String(32), nullable=False),
        sa.Column("org_code", sa.String(32), nullable=False),
        sa.Column("site_code", sa.String(32), nullable=False),
        sa.Column("activity_type", sa.String(64), nullable=False),
        sa.Column("start_time", sa.String(40), nullable=False),
        sa.Column("registered_count", sa.Integer(), nullable=False),
        sa.Column("checked_in_count", sa.Integer(), nullable=False),
        sa.Column("created_by_code", sa.String(32), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
        sa.Column("deleted_at", sa.String(40), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_src_activities"),
        sa.UniqueConstraint("legacy_id", name="uq_src_activities_legacy_id"),
        schema=op.get_context().version_table_schema,
    )
    op.create_table(
        "src_interactions",
        sa.Column("id", UUID, nullable=False),
        sa.Column("legacy_id", sa.String(32), nullable=False),
        sa.Column("org_code", sa.String(32), nullable=False),
        sa.Column("site_code", sa.String(32), nullable=False),
        sa.Column("company_name", sa.String(128), nullable=False),
        sa.Column("contact_name", sa.String(128), nullable=False),
        sa.Column("interaction_type", sa.String(64), nullable=False),
        sa.Column("occurred_at", sa.String(40), nullable=False),
        sa.Column("recorder_code", sa.String(32), nullable=False),
        sa.Column("created_at", sa.String(40), nullable=False),
        sa.Column("updated_at", sa.String(40), nullable=False),
        sa.Column("deleted_at", sa.String(40), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_src_interactions"),
        sa.UniqueConstraint("legacy_id", name="uq_src_interactions_legacy_id"),
        schema=op.get_context().version_table_schema,
    )
    op.create_table(
        "activities",
        sa.Column("id", UUID, nullable=False),
        sa.Column("legacy_id", sa.String(32), nullable=False),
        sa.Column("org_id", UUID, nullable=False),
        sa.Column("site_id", UUID, nullable=False),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("created_by", UUID, nullable=False),
        sa.Column("updated_at", TZ, nullable=False),
        sa.Column("deleted_at", TZ, nullable=True),
        sa.Column("activity_type", sa.String(64), nullable=False),
        sa.Column("start_time", TZ, nullable=False),
        sa.Column("registered_count", sa.Integer(), nullable=False),
        sa.Column("checked_in_count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_activities"),
        sa.UniqueConstraint("legacy_id", name="uq_activities_legacy_id"),
        sa.CheckConstraint("registered_count >= 0", name="ck_activities_registered_nonnegative"),
        sa.CheckConstraint("checked_in_count >= 0", name="ck_activities_checked_nonnegative"),
        schema=op.get_context().version_table_schema,
    )
    op.create_table(
        "interactions",
        sa.Column("id", UUID, nullable=False),
        sa.Column("legacy_id", sa.String(32), nullable=False),
        sa.Column("org_id", UUID, nullable=False),
        sa.Column("site_id", UUID, nullable=False),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("created_by", UUID, nullable=False),
        sa.Column("updated_at", TZ, nullable=False),
        sa.Column("deleted_at", TZ, nullable=True),
        sa.Column("company_name", sa.String(128), nullable=False),
        sa.Column("contact_name", sa.String(128), nullable=False),
        sa.Column("interaction_type", sa.String(64), nullable=False),
        sa.Column("occurred_at", TZ, nullable=False),
        sa.Column("recorder", UUID, nullable=False),
        sa.Column("recorder_name", sa.String(32), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_interactions"),
        sa.UniqueConstraint("legacy_id", name="uq_interactions_legacy_id"),
        schema=op.get_context().version_table_schema,
    )
    op.create_table(
        "health_scores",
        sa.Column("id", UUID, nullable=False),
        sa.Column("org_id", UUID, nullable=False),
        sa.Column("org_code", sa.String(32), nullable=False),
        sa.Column("site_id", UUID, nullable=False),
        sa.Column("created_at", TZ, nullable=False),
        sa.Column("created_by", UUID, nullable=False),
        sa.Column("updated_at", TZ, nullable=False),
        sa.Column("deleted_at", TZ, nullable=True),
        sa.Column("score_migrated", sa.Numeric(6, 2), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_health_scores"),
        sa.UniqueConstraint("org_id", name="uq_health_scores_org_id"),
        sa.UniqueConstraint("org_code", name="uq_health_scores_org_code"),
        schema=op.get_context().version_table_schema,
    )
    schema = op.get_context().version_table_schema
    op.create_index("ix_activities_org_id", "activities", ["org_id"], schema=schema)
    op.create_index("ix_activities_start_time", "activities", ["start_time"], schema=schema)
    op.create_index("ix_interactions_org_id", "interactions", ["org_id"], schema=schema)
    op.create_index("ix_interactions_occurred_at", "interactions", ["occurred_at"], schema=schema)
    op.create_index("ix_health_scores_org_id", "health_scores", ["org_id"], schema=schema)


def downgrade() -> None:
    schema = op.get_context().version_table_schema
    op.drop_index("ix_health_scores_org_id", table_name="health_scores", schema=schema)
    op.drop_index("ix_interactions_occurred_at", table_name="interactions", schema=schema)
    op.drop_index("ix_interactions_org_id", table_name="interactions", schema=schema)
    op.drop_index("ix_activities_start_time", table_name="activities", schema=schema)
    op.drop_index("ix_activities_org_id", table_name="activities", schema=schema)
    for table in ("health_scores", "interactions", "activities", "src_interactions", "src_activities"):
        op.drop_table(table, schema=schema)
