"""Fixed roster entries preserve printed level, physical identity and multiplicity."""
import csv
import json
from src.harvest_meta import load_structural_roster
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes as harvest


def test_fixed_fear_metalline_receipts():
    seed = Path(harvest.SHARD_PATH).parent
    metadata = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    hosts = defaultdict(list)
    for item in load_structural_roster(seed / "raw/gearplanner_items.json"):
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


def test_ranked_bleeding_excludes_parent_paths_and_preserves_boolean_grants():
    seed = Path(harvest.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    metadata = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    placements = harvest._fixed_item_effects("ranked_bleeding.csv")
    with (seed / "ranked_bleeding.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len({r["item_path"] for r in rows}) == 77
    counts = Counter()
    for r in rows:
        path, name, ml = r["item_path"], r["catalog_name"], int(r["ml"])
        assert path not in {"/page/Item:Kookie_Kutter", "/page/Item:The_Diplomancer"}
        key = (path, ml, r["category"], name, r["slot"])
        hosts = [i for i in raw if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
        assert len(hosts) == int(r["copies"]) and r["revision"] == "723746"
        assert metadata[name]["revid"] == int(r["item_revision"])
        assert placements[key] == [(int(r["position"]), {"name": "Bleeding", "type": "Bool", "value": 1})]
        assert all(all(a["name"] != "Bleeding" for a in i["affixes"]) for i in hosts)
        counts[int(r["printed"])] += len(hosts)
    assert counts == {2: 13, 3: 16, 4: 15, 5: 7, 6: 25, 7: 2}


def test_doubleshot_typed_placements_and_copy_counts():
    seed = Path(harvest.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    meta = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    groups = defaultdict(list)
    for i in raw:
        groups[i["url"], i["ml"], i["type"], i["name"], i["slot"]].append(i)
    layers = harvest._fixed_item_effects("fixed_doubleshot.csv")
    counts = Counter()
    with (seed / "fixed_doubleshot.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            name, ml, typ = r["catalog_name"], int(r["ml"]), r["bonus_type"]
            key = r["item_path"], ml, r["category"], name, r["slot"]
            items = groups[key]
            assert len(items) == int(r["copies"]) > 0
            assert meta[name]["revid"] == int(r["item_revision"])
            assert r["category_ml"] == ("-" if typ == "Insight" else str(ml))
            assert all(not any(a["name"] == "Doubleshot" and a["type"] == typ for a in i["affixes"]) for i in items)
            assert (int(r["position"]), {"name": "Doubleshot", "type": typ, "value": r["printed"]}) in layers[key]
            counts[typ] += len(items)
    assert counts == {"Enhancement": 57, "Insight": 26, "Quality": 7, "Profane": 1}
