import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes
from src.harvest_meta import load_structural_roster


def test_ranked_equipment_receipts_match_catalog_identity_and_copy_counts():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    metadata = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    hosts = defaultdict(list)
    for item in load_structural_roster(seed / "raw/gearplanner_items.json"):
        hosts[item["url"], item["ml"], item["type"], item["name"], item["slot"]].append(item)
    placements = harvest_affixes._fixed_item_effects("fixed_ranked_equipment.csv")
    counts = Counter()
    tuples = set()
    with (seed / "fixed_ranked_equipment.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
            rank = row["printed"]
            grant = dict(name=row["effect"], type=row["bonus_type"], value=1 if row["bonus_type"] == "Bool" else rank)
            item = metadata[row["catalog_name"]]
            assert (item["ml"], item["type"], item["slot"], item["revid"]) == (
                key[1], key[2], key[4], int(row["item_revision"]))
            assert len(hosts[key]) == int(row["copies"])
            assert all(grant not in host["affixes"] for host in hosts[key])
            assert (int(row["position"]), grant) in placements[key]
            if row["effect"] == "Hallowed":
                assert rank == "9" and row["revision"] == "509128"
            tuples.add((key[0], key[1], row["effect"], rank))
            counts[row["effect"]] += len(hosts[key])
    assert len(tuples) == 209
    assert counts == {"Magical Efficiency": 49, "Heightened Awareness": 26, "Melee Alacrity": 33,
                      "Ranged Alacrity": 20, "Lifesealed": 36, "Feat: Mobility": 26,
                      "Reinforced Fists": 24, "Hallowed": 2}
