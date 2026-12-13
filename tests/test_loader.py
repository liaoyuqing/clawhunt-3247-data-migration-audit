import json
from pathlib import Path

import pytest

from migration_audit.loader import (DatasetError, load_activities,
                                    load_interactions)

ROOT = Path(__file__).resolve().parents[1]


def test_load_activities_ok():
    data = load_activities(ROOT / "data" / "source" / "activities_source.json")
    assert "activities" in data
    assert len(data["activities"]) > 0


def test_load_interactions_ok():
    data = load_interactions(ROOT / "data" / "source" / "interactions_source.json")
    assert len(data["interactions"]) > 0


def test_missing_file_raises():
    with pytest.raises(DatasetError):
        load_activities(ROOT / "data" / "nope.json")


def test_missing_required_field_raises(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text(json.dumps({"activities": [{"activity_id": "X"}]}),
                 encoding="utf-8")
    with pytest.raises(DatasetError):
        load_activities(p)
