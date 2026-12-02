"""Fixed roster entries preserve printed level, physical identity and multiplicity."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes as harvest


def test_fixed_fear_metalline_receipts():
    seed = Path(harvest.SHARD_PATH).parent
    metadata = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    hosts = defaultdict(list)
    for item in json.loads((seed / "raw/gearplanner_items.json").read_text()):
        hosts[item["url"], item["name"], item["ml"], item["slot"], item["type"]].append(item)
    counts = Counter()
    with (seed / "fear_metalline.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            copies = int(r["copies"])
            if not copies:
                assert r["item_path"] == "/page/Item:Mythic_Emerald_Gaze"
                continue
            name, ml, effect = r["catalog_name"], int(r["printed"]), r["effect"]
            group = hosts[r["item_path"], name, ml, r["slot"], r["category"]]
            assert len(group) == copies and int(r["ml"]) == ml
            assert r["revision"] == {"Immunity to Fear": "695061", "Metalline": "535847"}[effect]
            m = metadata[name]
            assert (m["ml"], m["slot"], m["type"], m["revid"]) == (
                ml, r["slot"], r["category"], int(r["item_revision"]))
            assert all(all(a["name"] != effect for a in i["affixes"]) for i in group)
            counts[effect] += copies
    assert counts == {"Immunity to Fear": 62, "Metalline": 41}
