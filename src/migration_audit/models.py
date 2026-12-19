"""SQLAlchemy 2 models for the PostgreSQL 16 migration target and source staging."""

from __future__ import annotations

import datetime as dt
import decimal
import uuid

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class SourceActivityRecord(Base):
    """Raw fictional legacy activity row loaded into PostgreSQL staging."""

    __tablename__ = "src_activities"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    legacy_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    org_code: Mapped[str] = mapped_column(String(32), nullable=False)
    site_code: Mapped[str] = mapped_column(String(32), nullable=False)
    activity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    start_time: Mapped[str] = mapped_column(String(40), nullable=False)
    registered_count: Mapped[int] = mapped_column(Integer, nullable=False)
    checked_in_count: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by_code: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False)
    deleted_at: Mapped[str | None] = mapped_column(String(40), nullable=True)


class SourceInteractionRecord(Base):
    """Raw fictional legacy interaction row loaded into PostgreSQL staging."""

    __tablename__ = "src_interactions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    legacy_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    org_code: Mapped[str] = mapped_column(String(32), nullable=False)
    site_code: Mapped[str] = mapped_column(String(32), nullable=False)
    company_name: Mapped[str] = mapped_column(String(128), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(128), nullable=False)
    interaction_type: Mapped[str] = mapped_column(String(64), nullable=False)
    occurred_at: Mapped[str] = mapped_column(String(40), nullable=False)
    recorder_code: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[str] = mapped_column(String(40), nullable=False)
    updated_at: Mapped[str] = mapped_column(String(40), nullable=False)
    deleted_at: Mapped[str | None] = mapped_column(String(40), nullable=True)


class ActivityRecord(Base):
    """PostgreSQL 16 migrated activity table with the unified business columns."""

    __tablename__ = "activities"
    __table_args__ = (
        CheckConstraint("registered_count >= 0", name="ck_activities_registered_nonnegative"),
        CheckConstraint("checked_in_count >= 0", name="ck_activities_checked_nonnegative"),
        Index("ix_activities_org_id", "org_id"),
        Index("ix_activities_start_time", "start_time"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    legacy_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deleted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    activity_type: Mapped[str] = mapped_column(String(64), nullable=False)
    start_time: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    registered_count: Mapped[int] = mapped_column(Integer, nullable=False)
    checked_in_count: Mapped[int] = mapped_column(Integer, nullable=False)


class InteractionRecord(Base):
    """PostgreSQL 16 migrated interaction table with the unified business columns."""

    __tablename__ = "interactions"
    __table_args__ = (
        Index("ix_interactions_org_id", "org_id"),
        Index("ix_interactions_occurred_at", "occurred_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    legacy_id: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deleted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    company_name: Mapped[str] = mapped_column(String(128), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(128), nullable=False)
    interaction_type: Mapped[str] = mapped_column(String(64), nullable=False)
    occurred_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorder: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    recorder_name: Mapped[str] = mapped_column(String(32), nullable=False)


class HealthScoreRecord(Base):
    """Migrated member health score persisted by the import stub health rebuild."""

    __tablename__ = "health_scores"
    __table_args__ = (Index("ix_health_scores_org_id", "org_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), unique=True, nullable=False)
    org_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    site_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    updated_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    deleted_at: Mapped[dt.datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score_migrated: Mapped[decimal.Decimal] = mapped_column(Numeric(6, 2), nullable=False)
