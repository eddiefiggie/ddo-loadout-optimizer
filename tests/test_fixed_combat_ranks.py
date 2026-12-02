"""Preserve the physical placement and independently typed rank of each fixed grant."""
import csv
import json
from collections import Counter
from pathlib import Path

from src import harvest_affixes as harvest


def test_fixed_combat_rank_receipts():
    seed = Path(harvest.SHARD_PATH).parent
    raw = json.loads((seed / "raw/gearplanner_items.json").read_text())
    metadata = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    placements = harvest._fixed_item_effects("fixed_combat_ranks.csv")
    totals = Counter()
    with (seed / "fixed_combat_ranks.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            name, effect, typ = row["catalog_name"], row["effect"], row["bonus_type"]
            key = row["item_path"], int(row["ml"]), row["category"], name, row["slot"]
            hosts = [i for i in raw if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
            assert len(hosts) == int(row["copies"]) > 0
            assert metadata[name]["revid"] == int(row["item_revision"])
            assert all(not any(a["name"] == effect and a["type"] == typ for a in i["affixes"]) for i in hosts)
            assert (int(row["position"]), dict(name=effect, type=typ, value=row["printed"])) in placements[key]
            assert row["revision"] == {"Armor-Piercing": "723380", "Assassinate": "612642"}[effect]
            totals[effect, typ] += len(hosts)
    assert totals == {("Armor-Piercing", "Insight"): 6, ("Assassinate", "Enhancement"): 35,
                      ("Assassinate", "Quality"): 9}
