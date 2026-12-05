import csv
from src.harvest_meta import load_structural_roster
from collections import Counter
from pathlib import Path

from src import harvest_affixes


def test_exact_upgrade_hosts_positions_and_duplicate_copies():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    filename = "fixed_upgrade_properties.csv"
    placements = harvest_affixes._fixed_item_effects(filename)
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    with (seed / filename).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len({row["item_path"] for row in rows}) == len(rows) == 182
    totals = Counter()
    for row in rows:
        key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
        hosts = [it for it in raw if (it["url"], it["ml"], it["type"], it["name"], it["slot"]) == key]
        assert len(hosts) == int(row["copies"])
        grant = dict(name=row["effect"], type="Bool", value=1)
        assert placements[key] == [(int(row["position"]), grant)]
        assert all(grant not in host["affixes"] for host in hosts)
        totals[row["effect"]] += len(hosts)
    assert totals == {"Incredible Potential": 32, "Trace of Madness": 27, "Malleable": 20,
                      "Fusible": 18, "Suppressed Power": 19, "Dragontouched": 15,
                      "Legendary Alchemical Crafting (Prototype)": 22, "Alchemical (Prototype)": 11,
                      "Green Steel": 8, "Legendary Green Steel": 8, "Thunder-Forged": 8}
    battleaxe, = [row for row in rows if row["item_path"].endswith("Legendary_Alchemical_Battleaxe")]
    assert (battleaxe["catalog_name"], battleaxe["revision"]) == ("Legendary Alchemical Battleaxe", "729284")
