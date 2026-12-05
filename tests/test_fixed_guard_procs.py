import csv
from src.harvest_meta import load_structural_roster
from collections import Counter
from pathlib import Path

from src import harvest_affixes


def test_ranked_wounding_and_fixed_guards():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    placements = harvest_affixes._fixed_item_effects("fixed_guard_procs.csv")
    counts = Counter()
    with (seed / "fixed_guard_procs.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
            hosts = [i for i in raw if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
            assert len(hosts) == int(row["copies"]) == 1
            grant = dict(name=row["effect"], type="Bool", value=1)
            assert (int(row["position"]), grant) in placements[key]
            assert grant not in hosts[0]["affixes"]
            counts[row["printed"]] += 1
    assert counts == {"Wounding": 3, "Wounding 1": 1, "Wounding 2": 17, "Wounding 3": 18, "Relentless Fury": 38,
                      "Haste Guard": 26, "Legendary Demonic Shield": 18, "Invisibility Guard": 11}


def test_reactive_guards_match_fixed_placement_and_named_rank():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    placements = harvest_affixes._fixed_item_effects("fixed_reactive_guards.csv")
    counts = Counter()
    with (seed / "fixed_reactive_guards.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
            host, = [i for i in raw if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
            grant = dict(name=row["effect"], type="Bool", value=1)
            assert grant not in host["affixes"]
            assert (int(row["position"]), grant) in placements[key]
            counts[row["printed"]] += 1
    assert counts == {"Solar Guard III": 3, "Solar Guard IV": 2, "Solar Guard V": 1,
                      "Solar Guard VI": 3, "Solar Guard VII": 2, "Solar Guard VIII": 1,
                      "Utter Disintegration Guard": 11, "Nightmare Guard": 6,
                      "Sticky Goo Guard": 10, "Radiance Guard": 8}
