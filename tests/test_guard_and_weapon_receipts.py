import csv
from src.harvest_meta import load_structural_roster
from collections import Counter
from pathlib import Path

from src import harvest_affixes


def test_guard_and_weapon_receipts_restore_exactly_one_fixed_presence():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    keys = Counter()
    raw_grants = set()
    for host in load_structural_roster(seed / "raw/gearplanner_items.json"):
        key = host["url"], host["ml"], host["type"], host["name"], host["slot"]
        keys[key] += 1
        raw_grants.update((key, a["name"], a.get("type")) for a in host["affixes"])
    for filename, count in (("fixed_guard_immunities.csv", 107), ("fixed_weapon_effect_labels.csv", 281)):
        restored = harvest_affixes._fixed_item_effects(filename)
        with (seed / filename).open(newline="") as stream:
            receipts = list(csv.DictReader(stream))
        assert sum(len(entries) for entries in restored.values()) == len(receipts) == count
        assert sum(int(row["copies"]) for row in receipts) == (301 if filename == "fixed_weapon_effect_labels.csv" else 107)
        for row in receipts:
            key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
            assert keys[key] == int(row["copies"])
            assert (key, row["effect"], "Bool") not in raw_grants
            grant = dict(name=row["effect"], type="Bool", value=1)
            assert restored[key].count((int(row["position"]), grant)) == 1
            assert not row["catalog_name"].startswith(("Flame Blade (", "Thorn Blade (", "Shadowblade ("))


def test_fixed_armor_shield_receipts_preserve_identity_and_source_exceptions():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    filename = "fixed_armor_shield_labels.csv"
    with (seed / filename).open(newline="") as stream:
        receipts = list(csv.DictReader(stream))
    restored = harvest_affixes._fixed_item_effects(filename)
    assert len(restored) == 230
    assert len(receipts) == sum(map(len, restored.values())) == 269
    for row in receipts:
        key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
        grant = dict(name=row["effect"], type="Bool", value=1)
        assert restored[key].count((int(row["position"]), grant)) == 1
        assert int(row["copies"]) == 1
    individual = [row for row in receipts if "/page/Item:" in row["source_page"]]
    assert len(individual) == 9
    assert {int(row["ml"]): int(row["revision"]) for row in individual
            if row["effect"] == "Protection from Evil"} == dict(zip(
                (4, 8, 12, 16, 20, 24, 28), range(722692, 722699)))
    assert {int(row["revision"]) for row in individual
            if row["printed"] == "Hidden effect: Stone Paws"} == {635066, 630480}
