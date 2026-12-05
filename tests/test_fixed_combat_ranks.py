"""Preserve the physical placement and independently typed rank of each fixed grant."""
import csv
import json
from collections import Counter
from pathlib import Path

from src import harvest_affixes as harvest
from src.harvest_meta import load_structural_roster


def test_fixed_combat_rank_receipts():
    seed = Path(harvest.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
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


def test_ranked_enhancement_category_receipts():
    seed = Path(harvest.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    meta = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    counts = Counter()
    placements = harvest._fixed_item_effects("fixed_enhancement_combat.csv")
    with (seed / "fixed_enhancement_combat.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            key = r["item_path"], int(r["ml"]), r["category"], r["catalog_name"], r["slot"]
            hosts = [i for i in raw if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
            assert len(hosts) == int(r["copies"]) > 0
            assert "(legacy)" not in r["item_path"] and r["bonus_type"] == "Enhancement"
            assert meta[r["catalog_name"]]["revid"] == int(r["item_revision"])
            grant = dict(name=r["effect"], type="Enhancement", value=r["printed"])
            assert all(grant not in host["affixes"] for host in hosts)
            assert (int(r["position"]), grant) in placements[key]
            counts[r["effect"]] += len(hosts)
    assert counts == {"Stunning": 64, "Armor-Piercing": 64}


def test_vorpal_ranks_and_insightful_assassinate():
    seed = Path(harvest.SHARD_PATH).parent
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    meta = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    placements = harvest._fixed_item_effects("fixed_vorpal_insight.csv")
    counts = Counter()
    with (seed / "fixed_vorpal_insight.csv").open(newline="") as stream:
        for r in csv.DictReader(stream):
            key = r["item_path"], int(r["ml"]), r["category"], r["catalog_name"], r["slot"]
            assert not any(s in key[0] for s in ("Fell_Shiv", "Prison_Break", "Master%27s_Riposte"))
            hosts = [i for i in raw if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
            assert len(hosts) == int(r["copies"]) > 0
            assert meta[r["catalog_name"]]["revid"] == int(r["item_revision"])
            if r["effect"] == "Assassinate":
                assert r["revision"] == "508440" and r["bonus_type"] == "Insight"
                value = r["printed"]
            else:
                assert r["revision"] == "670026" and r["bonus_type"] == "Bool" and r["printed"] == "1"
                value = 1
            grant = dict(name=r["effect"], type=r["bonus_type"], value=value)
            assert all(grant not in i["affixes"] for i in hosts)
            assert (int(r["position"]), grant) in placements[key]
            counts[r["effect"]] += len(hosts)
    assert counts == {"Improved Vorpal": 25, "Greater Vorpal": 12, "Superior Vorpal": 16,
                      "Sovereign Vorpal": 6, "Assassinate": 13}


def test_fixed_sensory_defense_receipts():
    seed = Path(harvest.SHARD_PATH).parent
    placements = harvest._fixed_item_effects("fixed_sensory_defense.csv")
    counts = Counter()
    with (seed / "fixed_sensory_defense.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["item_path"], int(row["ml"]), row["category"], row["catalog_name"], row["slot"]
            effect, typ = row["effect"], row["bonus_type"]
            value = 1 if typ == "Bool" else row["printed"]
            assert (int(row["position"]), dict(name=effect, type=typ, value=value)) in placements[key]
            counts[effect, typ] += int(row["copies"])
    assert counts == {
        ("True Seeing", "Bool"): 38, ("Blindness Immunity", "Bool"): 37,
        ("Underwater Action", "Bool"): 28, ("Underwater Action", "Competence"): 7,
        ("Proof Against Poison", "Enhancement"): 55, ("Proof Against Disease", "Enhancement"): 33,
        ("Shatter", "Enhancement"): 27, ("Vertigo", "Enhancement"): 22,
    }
