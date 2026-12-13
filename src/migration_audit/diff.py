"""Field-level comparison primitives and issue classification."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class FieldDiff:
    """One differing field between the source and migrated record."""

    field: str
    source_value: object
    migrated_value: object
    severity: str  # P1 / P2 / P3
    note: str = ""

    def as_dict(self) -> dict:
        return {
            "field": self.field,
            "source_value": self.source_value,
            "migrated_value": self.migrated_value,
            "severity": self.severity,
            "note": self.note,
        }


@dataclass
class RecordResult:
    """Comparison outcome for a single business record."""

    record_id: str
    status: str  # match / mismatch / missing_in_migrated / missing_in_source
    field_diffs: list = field(default_factory=list)

    @property
    def max_severity(self) -> str | None:
        if not self.field_diffs:
            return None
        order = {"P1": 0, "P2": 1, "P3": 2}
        return sorted(self.field_diffs, key=lambda d: order.get(d.severity, 9))[0].severity

    @property
    def has_issue(self) -> bool:
        return self.status != "match"

    def as_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "status": self.status,
            "max_severity": self.max_severity,
            "field_diffs": [d.as_dict() for d in self.field_diffs],
        }


def parse_time(value: str) -> datetime:
    """Parse an ISO-8601 timestamp into an aware datetime (UTC assumed if naive)."""
    text = str(value).strip().replace("Z", "+00:00")
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def compare_time(source: str, migrated: str, tolerance_minutes: int,
                 field_name: str) -> FieldDiff | None:
    """Compare two timestamps with a tolerance; returns None when within tolerance."""
    try:
        a = parse_time(source)
        b = parse_time(migrated)
    except ValueError as exc:
        return FieldDiff(field_name, source, migrated, "P1",
                         f"时间格式无法解析: {exc}")
    delta = abs((a - b).total_seconds()) / 60.0
    if delta == 0:
        return None
    if delta <= tolerance_minutes:
        return FieldDiff(field_name, source, migrated, "P3",
                         f"时间偏差 {delta:.1f} 分钟，在容差 {tolerance_minutes} 分钟内，可接受")
    return FieldDiff(field_name, source, migrated, "P2",
                     f"时间偏差 {delta:.1f} 分钟，超出容差 {tolerance_minutes} 分钟")


def compare_scalar(source, migrated, field_name: str, severity: str,
                   note: str = "") -> FieldDiff | None:
    if source == migrated:
        return None
    return FieldDiff(field_name, source, migrated, severity, note)
