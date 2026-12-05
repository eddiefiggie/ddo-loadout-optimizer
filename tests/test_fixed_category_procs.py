import csv
from collections import defaultdict
from pathlib import Path

from src import harvest_affixes
from src.harvest_meta import load_structural_roster


def test_fixed_proc_receipts_preserve_named_presence_and_copy_positions():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    filename = "fixed_category_procs.csv"
    placements = harvest_affixes._fixed_item_effects(filename)
    hosts = defaultdict(list)
    for item in load_structural_roster(seed / "raw/gearplanner_items.json"):
        key = item["url"], item["ml"], item["type"], item["name"], item["slot"]
        hosts[key].append(item)
    with (seed / filename).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 225
    assert sum(int(row["copies"]) for row in rows) == 244
    assert len({row["item_path"] for row in rows}) == 203
    for row in rows:
        key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
        assert len(hosts[key]) == int(row["copies"])
        grant = dict(name=row["effect"], type="Bool", value=1)
        assert all(grant not in host["affixes"] for host in hosts[key])
        assert placements[key].count((int(row["position"]), grant)) == 1
        assert row["effect"] != "Vermin Bane"
        assert not row["catalog_name"].startswith("Flame Blade (")
    guards = {r["catalog_name"]: r["printed"] for r in rows if r["effect"] == "Fire Guard"}
    assert guards["Legendary Red Dragonscale Docent"] == "Fire Guard II"
    assert guards["Legendary Red Dragonscale Robe"] == "Fire Guard X"
