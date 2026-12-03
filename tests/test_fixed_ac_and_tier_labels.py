import csv
import json
from collections import Counter
from pathlib import Path

from src import harvest_affixes


def test_item_receipts_have_unique_typed_positions_and_no_raw_duplicate():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    file = "fixed_ac_and_tier_labels.csv"
    layers = harvest_affixes._fixed_item_effects(file)
    with (seed / file).open() as stream:
        rows = list(csv.DictReader(stream))
    raw = json.loads((seed / "raw/gearplanner_items.json").read_text())
    assert len(rows) == 125
    assert len(layers) == 116
    assert Counter(r["bonus_type"] for r in rows) == dict(Deflection=37, Armor=27, Shield=58, Untyped=3)
    for r in rows:
        key = (r["item_path"], int(r["ml"]), r["category"], r["catalog_name"], r["slot"])
        host, = [i for i in raw if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
        affix = dict(name=r["effect"], type=r["bonus_type"], value=r["printed"])
        assert (int(r["position"]), affix) in layers[key]
        assert affix not in host["affixes"]
        assert len({pos for pos, _ in layers[key]}) == len(layers[key])
        if r["effect"] == "Upgradeable - Tier":
            assert key[:3] == (f"/page/Item:Glass_Cannon_(legacy)_(tier_{r['printed']})", 24, "Rune Arms")
            assert r["position"] == "0"
