"""Verify exact effect-page memberships, copy identity, and fallback boundaries."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes
from src.harvest_meta import load_structural_roster

SEED = Path(harvest_affixes.SHARD_PATH).parent


def test_weapon_proc_roster_receipts_and_catalog_copies():
    with (SEED / "weapon_proc_rosters.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    tuples = sorted("|".join(r[k] for k in ("item_path", "effect", "source_revision", "printed_rank"))
                    for r in rows)
    assert hashlib.sha256("\n".join(tuples).encode()).hexdigest() == (
        "388c531fd9fbb5560840498b8f7d1af445e0e36ac165ab25fef86028d1e471b3")
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    meta = json.loads((SEED / "wiki_item_meta.json").read_text())["records"]
    items = defaultdict(list)
    for item in raw:
        items[item["url"], item["name"], item["ml"], item["type"], item["slot"]].append(item)
    counts = Counter()
    for r in rows:
        copies = int(r["copies"])
        if copies == 0:
            assert r["catalog_name"] == r["position"] == r["item_revision"] == ""
            continue
        name, ml, category = r["catalog_name"], int(r["ml"]), r["category"].replace("_", " ")
        receipt = meta[name]
        assert (receipt["ml"], receipt["type"], receipt["slot"], receipt["revid"]) == (
            ml, category, "Weapon", int(r["item_revision"]))
        hosts = items[r["item_path"], name, ml, category, "Weapon"]
        assert len(hosts) == copies and all(i == hosts[0] for i in hosts)
        assert all(a.get("name") != r["effect"] for a in hosts[0]["affixes"])
        counts[r["effect"]] += copies
    assert counts == {"Slime": 41, "Legendary Slime": 41, "3rd Degree Burns": 44,
                      "Banishing": 82, "Vampirism": 65, "Maiming": 82}


def test_held_heroic_khopesh_and_source_only_weakening():
    placements = harvest_affixes._fixed_weapon_effects(("weapon_proc_rosters.csv",))
    paths = {key[0] for key in placements}
    assert "/page/Item:Duergarcraft_Khopesh" not in paths
    assert "/page/Item:Legendary_Duergarcraft_Khopesh" in paths
    assert "/page/Item:Axe_of_Famine" not in paths
    assert "/page/Item:Dream_Edge" not in paths
