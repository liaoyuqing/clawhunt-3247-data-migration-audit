"""Generate fictional source / migrated datasets with deliberately planted anomalies.

Everything here is synthetic: no real company, person or customer data is used.
The generator is fully seeded so the datasets (and therefore the audit result)
are reproducible. Two directories are written:

  data/source/   -- the pre-migration tables (ground truth for the audit)
  data/migrated/ -- the post-migration tables (with planted defects) + health scores
"""

from __future__ import annotations

import json
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from migration_audit.healthscore_stub import compute_health_score  # noqa: E402

SEED = 20241213
ORG_COUNT = 100
SITE_IDS = ["SITE-A01", "SITE-B02", "SITE-C03", "SITE-D04", "SITE-E05", "SITE-F06"]
ACTIVITY_COUNT = 42
INTERACTION_COUNT = 156

BRANDS = ["星澜", "云枢", "恒锐", "拓元", "沐辰", "联屿", "智谷", "蓝湾", "鼎新", "沅创"]
SUFFIXES = ["科技", "实业", "咨询", "材料", "物流", "文化", "贸易", "智造"]
ACTIVITY_TYPES = ["招商路演", "产业沙龙", "会员大会", "资源对接会", "培训工作坊", "企业走访"]
INTERACTION_TYPES = ["企业拜访", "电话沟通", "邮件往来", "项目会议", "活动出席", "资料索取"]
STAFF = [f"业务员-{i:02d}" for i in range(1, 13)]


def org_ids():
    return [f"ORG-{i:04d}" for i in range(1, ORG_COUNT + 1)]


def company_name(org_index: int) -> str:
    brand = BRANDS[org_index % len(BRANDS)]
    suffix = SUFFIXES[(org_index * 3) % len(SUFFIXES)]
    return f"{brand}{suffix}（虚构{org_index + 1:03d}）"


def build_activities(rng, orgs):
    rows = []
    base = datetime(2025, 3, 1, 9, 0, 0)
    for i in range(ACTIVITY_COUNT):
        registered = rng.randint(18, 120)
        checked = rng.randint(0, registered)
        start = base + timedelta(days=rng.randint(0, 900), hours=rng.choice([0, 3, 6]))
        rows.append({
            "activity_id": f"ACT-{i + 1:04d}",
            "org_id": orgs[i % len(orgs)],
            "site_id": SITE_IDS[i % len(SITE_IDS)],
            "activity_type": rng.choice(ACTIVITY_TYPES),
            "start_time": start.isoformat(),
            "registered_count": registered,
            "checked_in_count": checked,
            "created_by": rng.choice(STAFF),
            "created_at": (start - timedelta(days=10)).isoformat(),
            "updated_at": start.isoformat(),
            "deleted_at": None,
        })
    return rows


def build_interactions(rng, orgs):
    rows = []
    base = datetime(2025, 2, 1, 10, 0, 0)
    for i in range(INTERACTION_COUNT):
        oc = base + timedelta(days=rng.randint(0, 950), minutes=rng.choice([0, 15, 30, 45]))
        idx = i % len(orgs)
        rows.append({
            "interaction_id": f"INT-{i + 1:04d}",
            "org_id": orgs[idx],
            "site_id": SITE_IDS[idx % len(SITE_IDS)],
            "company_name": company_name(idx),
            "contact_name": f"虚构联系人-{idx + 1:03d}",
            "interaction_type": rng.choice(INTERACTION_TYPES),
            "occurred_at": oc.isoformat(),
            "recorder": rng.choice(STAFF),
            "created_at": oc.isoformat(),
            "updated_at": oc.isoformat(),
            "deleted_at": None,
        })
    return rows


def clone(rows):
    import copy
    return copy.deepcopy(rows)


PLANTED = {
    "activity_missing": ["ACT-0007"],
    "activity_registered": ["ACT-0003"],
    "activity_checked_in": ["ACT-0011"],
    "activity_type": ["ACT-0015"],
    "activity_time_big": ["ACT-0019"],
    "activity_time_small": ["ACT-0022"],
    "interaction_missing": ["INT-0007"],
    "interaction_company": ["INT-0002"],
    "interaction_contact": ["INT-0006"],
    "interaction_type": ["INT-0010"],
    "interaction_time_big": ["INT-0018"],
    "interaction_time_small": ["INT-0025"],
    "interaction_recorder": ["INT-0030"],
}


def inject_activity_defects(source, migrated):
    by_id = {r["activity_id"]: r for r in migrated}
    for rid in PLANTED["activity_missing"]:
        migrated.remove(by_id[rid])
    for rid in PLANTED["activity_registered"]:
        by_id[rid]["registered_count"] = by_id[rid]["registered_count"] + 5
    for rid in PLANTED["activity_checked_in"]:
        by_id[rid]["checked_in_count"] = max(0, by_id[rid]["checked_in_count"] - 3)
    for rid in PLANTED["activity_type"]:
        by_id[rid]["activity_type"] = "会员大会" if by_id[rid]["activity_type"] != "会员大会" else "企业走访"
    for rid in PLANTED["activity_time_big"]:
        t = datetime.fromisoformat(by_id[rid]["start_time"]) + timedelta(hours=2)
        by_id[rid]["start_time"] = t.isoformat()
    for rid in PLANTED["activity_time_small"]:
        t = datetime.fromisoformat(by_id[rid]["start_time"]) + timedelta(minutes=12)
        by_id[rid]["start_time"] = t.isoformat()


def inject_interaction_defects(source, migrated):
    by_id = {r["interaction_id"]: r for r in migrated}
    for rid in PLANTED["interaction_missing"]:
        migrated.remove(by_id[rid])
    for rid in PLANTED["interaction_company"]:
        by_id[rid]["company_name"] = by_id[rid]["company_name"].replace("（虚构", "（迁改虚构")
    for rid in PLANTED["interaction_contact"]:
        by_id[rid]["contact_name"] = by_id[rid]["contact_name"] + "-变更"
    for rid in PLANTED["interaction_type"]:
        by_id[rid]["interaction_type"] = "资料索取" if by_id[rid]["interaction_type"] != "资料索取" else "邮件往来"
    for rid in PLANTED["interaction_time_big"]:
        t = datetime.fromisoformat(by_id[rid]["occurred_at"]) + timedelta(hours=3)
        by_id[rid]["occurred_at"] = t.isoformat()
    for rid in PLANTED["interaction_time_small"]:
        t = datetime.fromisoformat(by_id[rid]["occurred_at"]) + timedelta(minutes=8)
        by_id[rid]["occurred_at"] = t.isoformat()
    for rid in PLANTED["interaction_recorder"]:
        by_id[rid]["recorder"] = "业务员-99"


def build_health_scores(interactions_by_org):
    """One health row per org from the migrated interaction records.

    A fixed set of orgs is made 'suspect' by setting score_migrated to the
    without-history recount, simulating a migration that dropped history.
    """
    rows = []
    suspect_orgs = {f"ORG-{i:04d}" for i in range(3, ORG_COUNT + 1, 7)}
    for idx, org in enumerate(org_ids()):
        inter = interactions_by_org.get(org, [])
        with_hist = compute_health_score(inter, include_history=True)
        without_hist = compute_health_score(inter, include_history=False)
        if org in suspect_orgs and len(inter) > 0:
            migrated = without_hist
        else:
            migrated = with_hist
        rows.append({
            "org_id": org,
            "site_id": SITE_IDS[idx % len(SITE_IDS)],
            "historical_interaction_count": len(inter),
            "score_migrated": migrated,
            "score_recount_with_history": with_hist,
            "score_recount_without_history": without_hist,
        })
    return rows, sorted(suspect_orgs)


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def main():
    rng = random.Random(SEED)
    orgs = org_ids()
    acts = build_activities(rng, orgs)
    ints = build_interactions(rng, orgs)

    mig_acts = clone(acts)
    mig_ints = clone(ints)
    inject_activity_defects(acts, mig_acts)
    inject_interaction_defects(ints, mig_ints)

    by_org = {}
    for r in mig_ints:
        by_org.setdefault(r["org_id"], []).append(r)
    health_rows, suspect = build_health_scores(by_org)

    src = ROOT / "data" / "source"
    mig = ROOT / "data" / "migrated"
    write_json(src / "activities_source.json", {"activities": acts})
    write_json(src / "interactions_source.json", {"interactions": ints})
    write_json(mig / "activities_migrated.json", {"activities": mig_acts})
    write_json(mig / "interactions_migrated.json", {"interactions": mig_ints})
    write_json(mig / "health_scores.json", {"health_scores": health_rows})

    print(f"orgs={len(orgs)} activities={len(acts)} interactions={len(ints)}")
    print(f"migrated activities={len(mig_acts)} interactions={len(mig_ints)}")
    print(f"suspect health orgs={len(suspect)}: {', '.join(suspect)}")


if __name__ == "__main__":
    main()