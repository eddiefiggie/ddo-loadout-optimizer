import csv
from collections import defaultdict
from pathlib import Path

from src import harvest_affixes
from src.harvest_meta import load_structural_roster


def test_accessory_source_positions_copies_and_held_labels():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    hosts = defaultdict(list)
    items = load_structural_roster(seed / "raw/gearplanner_items.json")
    for item in items:
        key = item["url"], item["ml"], item["type"], item["name"], item["slot"]
        hosts[key].append(item)
    for filename, expected in (("fixed_alchemical_attunements.csv", 19),
                               ("fixed_accessory_families.csv", 179),
                               ("fixed_activated_effects.csv", 83),
                               ("fixed_named_effect_families.csv", 276)):
        placements = harvest_affixes._fixed_item_effects(filename)
        with (seed / filename).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert sum(int(row["copies"]) for row in rows) == expected
        for row in rows:
            key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
            assert len(hosts[key]) == int(row["copies"])
            grant = dict(name=row["effect"], type="Bool", value=1)
            assert all(grant not in host["affixes"] for host in hosts[key])
            assert placements[key].count((int(row["position"]), grant)) == 1
    assert sum(grant["name"] == "Faith" for item in items for grant in item["affixes"]) >= 7
    assert any(item["name"] == "The Repulsor Boots" and any(
        grant["name"] == "Jet Propulsion" for grant in item["affixes"]) for item in items)

    for prefix in ("", "Legendary "):
        for suffix in ("Blasphemy", "Obscurity", "Radiance", "Virtue"):
            host = next(item for item in items if item["name"] == prefix + "Sunken " + suffix)
            assert dict(name=prefix + "Inevitable Balance", type="Bool", value=1) in host["affixes"]


def test_fixed_intensity_receipts_preserve_typed_siblings_and_legacy_positions():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    receipts = harvest_affixes._fixed_item_effects("fixed_intensity.csv")
    targets = [item for item in raw if (item["url"], item["ml"], item["type"],
               item["name"], item["slot"]) in receipts]
    assert len(targets) == len(receipts) == 16
    restored, _ = harvest_affixes.apply(targets, {})
    for before, after in zip(targets, restored, strict=True):
        key = before["url"], before["ml"], before["type"], before["name"], before["slot"]
        [(position, grant)] = receipts[key]
        assert grant not in before["affixes"]
        assert after["affixes"].count(grant) == 1
        if "Sceptre of the Oozing Hunger" in before["name"]:
            ordinary = {"name": "Acid Intensity", "type": "Enhancement",
                        "value": "25" if before["ml"] == 35 else "12"}
            assert before["affixes"][position] == ordinary
            assert after["affixes"].index(grant) + 1 == after["affixes"].index(ordinary)
