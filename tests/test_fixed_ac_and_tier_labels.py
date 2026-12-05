import csv
import json
from src.harvest_meta import load_structural_roster
from collections import Counter
from pathlib import Path

from src import harvest_affixes


def test_item_receipts_have_unique_typed_positions_and_no_raw_duplicate():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    file = "fixed_ac_and_tier_labels.csv"
    layers = harvest_affixes._fixed_item_effects(file)
    with (seed / file).open() as stream:
        rows = list(csv.DictReader(stream))
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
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


def test_cannith_recipe_headings_match_exact_copies_revisions_and_nested_lines():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    with (seed / "cannith_recipe_headings.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    with (seed / "cannith_weapon_tooltips.csv").open() as stream:
        revisions = {r["item_path"]: r["revision"] for r in csv.DictReader(stream)}
    hosts = json.loads((seed / "cannith_challenge_tiers.json").read_text())["items"]
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    copies = Counter((i.get("url"), i.get("ml"), i.get("type"), i.get("name"), i.get("slot"))
                     for i in raw if not any(a["name"] == "Upgradeable - Tier" for a in i.get("affixes", [])))
    assert len(rows) == 192 and sum(int(r["copies"]) for r in rows) == 216
    counts = Counter(r["item_path"] for r in rows)
    assert len(counts) == 64 and set(counts.values()) == {3}
    for r in rows:
        block = hosts[r["catalog_name"]]["raw"].split(" / ")
        label = "Upgradeable - Tier " + r["printed"]
        assert block.count(label) == 1
        assert not block[block.index(label) + 1].startswith("Upgradeable - Tier")
        assert r["revision"] == revisions[r["item_path"]]
        assert copies[r["item_path"], int(r["ml"]), r["category"], r["catalog_name"], r["slot"]] == int(r["copies"])


def test_cove_markers_preserve_reviewed_display_subset():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    with (seed / "cove_tier_labels.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    groups = {}
    for r in rows:
        groups.setdefault(r["item_path"], []).append(r["printed"])
        assert r["copies"] == "1"
    assert len(groups) == 54 and len(rows) == 78
    assert Counter(map(tuple, groups.values())) == {
        ("1", "2", "3"): 12, ("1",): 34, ("2",): 4, ("3",): 4}
    assert Counter(r["bonus_type"] for r in rows) == {"Untyped": 51, "Enhancement": 24, "Insight": 3}
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    assert all(a["name"] != "Upgradeable - Tier" for i in raw for a in i.get("affixes", []))
    layers = harvest_affixes._fixed_item_effects("cove_tier_labels.csv")
    meta = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    for r in rows:
        key = (r["item_path"], int(r["ml"]), r["category"], r["catalog_name"], r["slot"])
        original, = [i for i in raw if i["url"] == key[0] and i["name"] == key[3]]
        assert original["type"] == r["raw_category"]
        assert meta[key[3]]["revid"] == int(r["revision"])
        assert (int(r["position"]), dict(name="Upgradeable - Tier", type=r["bonus_type"],
                                         value=r["printed"])) in layers[key]
