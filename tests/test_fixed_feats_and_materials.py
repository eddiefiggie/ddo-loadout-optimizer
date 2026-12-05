import csv
from src.harvest_meta import load_structural_roster
from collections import defaultdict
from pathlib import Path

from src import harvest_affixes


def test_fixed_feats_and_material_labels_match_exact_catalog_copies():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    hosts = defaultdict(list)
    for item in load_structural_roster(seed / "raw/gearplanner_items.json"):
        key = item["url"], item["ml"], item["type"], item["name"], item["slot"]
        hosts[key].append(item)
    for filename, tuples, copies in (("fixed_item_feats.csv", 32, 38),
                                     ("fixed_material_labels.csv", 147, 149)):
        placements = harvest_affixes._fixed_item_effects(filename)
        with (seed / filename).open(newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == tuples
        assert sum(int(r["copies"]) for r in rows) == copies
        for r in rows:
            key = r["item_path"], int(r["ml"]), r["category"], r["catalog_name"], r["slot"]
            grant = dict(name=r["effect"], type="Bool", value=1)
            assert len(hosts[key]) == int(r["copies"])
            assert all(grant not in h["affixes"] for h in hosts[key])
            assert placements[key].count((int(r["position"]), grant)) == 1
            expected = {"Silver": "Silver , Alchemical", "Feat: Augment Summoning": "Augment Summoning"}
            assert r["printed"] == expected.get(r["effect"], r["effect"])
