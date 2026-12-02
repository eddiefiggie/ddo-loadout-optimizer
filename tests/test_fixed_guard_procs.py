import csv
import json
from collections import Counter
from pathlib import Path

from src import harvest_affixes


def test_ranked_wounding_and_fixed_guards():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    raw = json.loads((seed / "raw/gearplanner_items.json").read_text())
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
