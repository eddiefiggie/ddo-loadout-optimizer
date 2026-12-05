"""Independent table fingerprints, physical copy counts and placement compatibility."""
import csv
import hashlib
from src.harvest_meta import load_structural_roster
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes

SEED = Path(harvest_affixes.SHARD_PATH).parent
LABELS = {"Maiming", "Vampirism", "Silver", "Adamantine", "Sovereign Vorpal",
          "Flametouched Iron", "Crystal", "Banishing", "Weakening", "Vorpal", "Bleeding"}


def read_csv(name):
    with (SEED / name).open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_fixed_weapon_rendered_tables_and_exact_catalog_copy_counts():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    items = defaultdict(list)
    for item in raw:
        if item["slot"] == "Weapon":
            items[item["url"], item["ml"], item["type"], item["name"]].append(item)
    groups = defaultdict(list)
    label_counts = defaultdict(Counter)
    source_only = []
    copies = 0
    for r in read_csv("fixed_weapon_effects.csv"):
        category, path, effect = r["category"], r["item_path"], r["effect"]
        assert path.startswith("/page/Item:") and effect in LABELS
        groups[category].append("|".join([path.removeprefix("/page/Item:"), r["ml"], effect]))
        label_counts[category][effect] += 1
        if r["copies"] == "0":
            assert r["catalog_name"] == r["position"] == ""
            source_only.append((path, effect))
            continue
        carriers = items[path, int(r["ml"]), category.replace("_", " "), r["catalog_name"]]
        assert len(carriers) == int(r["copies"]) > 0
        assert all(effect not in {a["name"] for a in i["affixes"]} for i in carriers)
        copies += len(carriers)
    assert len(source_only) == 5 and copies == 749
    assert {path for path, _ in source_only} == {"/page/Item:Tesyus", "/page/Item:Oath_of_Droaam",
                                                  "/page/Item:Axe_of_the_Scarlet_Warrior"}
    tables = read_csv("fixed_weapon_effect_tables.csv")
    assert len(tables) == len(groups) == 38
    assert sum(map(len, groups.values())) == 732
    for r in tables:
        category = r["category"]
        lines = sorted(groups.pop(category))
        assert len(lines) == len(set(lines)) == int(r["count"])
        assert all(label_counts[category][label] == int(r[label]) for label in LABELS)
        assert hashlib.sha256("\n".join(lines).encode()).hexdigest() == r["sha256"]
    assert not groups


def test_fixed_weapon_multi_effect_order_and_negative_controls():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    axe = next(i for i in raw if i["name"] == "Riftmaker")
    controls = [dict(axe, **change) for change in [
        {"slot": "Offhand"}, {"type": "Hand Axes"}, {"ml": 1}, {"name": "Other variant"},
        {"url": "/page/Item:Other"},
    ]]
    result, _ = harvest_affixes.apply([axe, *controls], {}, switched=())
    expected = [
        {"name": "Enhancement Bonus (Weapon)", "type": "Enhancement", "value": "+5"},
        {"name": "Force Burst", "type": "Bool", "value": 1},
        {"name": "Banishing", "type": "Bool", "value": 1},
        {"name": "Bloodletter", "type": "Bool", "value": 1},
        {"name": "Flametouched Iron", "type": "Bool", "value": 1},
    ]
    assert result[0]["affixes"] == expected
    assert result[1:] == controls
