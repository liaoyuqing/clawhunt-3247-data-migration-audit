"""Load source (pre-migration) and migrated datasets from JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class DatasetError(Exception):
    """Raised when a dataset file is missing or malformed."""


def _require(record: dict, key: str, where: str) -> Any:
    if key not in record:
        raise DatasetError(f"{where} 缺少必需字段: {key}")
    return record[key]


def load_json(path: str | Path) -> dict:
    p = Path(path)
    if not p.exists():
        raise DatasetError(f"数据文件不存在: {p}")
    with p.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    return data


def load_activities(path: str | Path) -> dict:
    data = load_json(path)
    if "activities" not in data:
        raise DatasetError("活动数据缺少 activities 数组")
    for i, row in enumerate(data["activities"]):
        where = f"activities[{i}]"
        for key in ("activity_id", "org_id", "site_id", "activity_type",
                    "start_time", "registered_count", "checked_in_count",
                    "created_by"):
            _require(row, key, where)
    return data


def load_interactions(path: str | Path) -> dict:
    data = load_json(path)
    if "interactions" not in data:
        raise DatasetError("互动数据缺少 interactions 数组")
    for i, row in enumerate(data["interactions"]):
        where = f"interactions[{i}]"
        for key in ("interaction_id", "org_id", "site_id", "company_name",
                    "contact_name", "interaction_type", "occurred_at",
                    "recorder"):
            _require(row, key, where)
    return data


def load_health(path: str | Path) -> dict:
    data = load_json(path)
    if "health_scores" not in data:
        raise DatasetError("健康分数据缺少 health_scores 数组")
    return data
