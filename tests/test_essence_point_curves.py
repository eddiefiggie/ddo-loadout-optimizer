"""Direct, single-component Wiki point curves on confirmed menu placements."""
import json
from pathlib import Path

from src.essence_source import WIKI_POINT_CURVES


def test_direct_point_curves_preserve_all_levels_and_solver_scope():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    source = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())
    raw = source["values_by_ml"]["effects"]
    rows = [row for menus in data["essence_placements"]["groups"].values()
            for records in menus.values() for row in records
            if row["effect"] in WIKI_POINT_CURVES and row.get("magnitude_from") == "ddowiki"]
    assert len(rows) == 227
    for row in rows:
        component, stat, bonus, floor, family = WIKI_POINT_CURVES[row["effect"]]
        assert (row["source_stat"], row["stat"], row["bonus_type"], row["min_ml"], row["unit"]) == (
            component, stat, bonus, floor, "flat")
        assert row["values_by_ml"] == [int(value) for value in raw[family]]
    offered = [opt for opt in data["essence_crafting"] if opt["effect"] in WIKI_POINT_CURVES]
    assert len(offered) == 99
    for opt in offered:
        assert len(opt["affixes"]) == 1
        grant = opt["affixes"][0]
        assert grant["magnitude_source"] == "ddowiki"
        assert grant["values_by_ml"] == [int(v) for v in raw[WIKI_POINT_CURVES[opt["effect"]][-1]]]

def test_family_receipts_exclude_unverified_placements_and_differing_curves():
    data = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    shield_con = next(row for row in groups["Shields"]["Prefix"] if row["effect"] == "Constitution")
    assert "magnitude_from" not in shield_con
    for menus in groups.values():
        for rows in menus.values():
            for row in rows:
                if row["effect"] in {"Insightful Listen", "Insightful Spellsight", "Perform"}:
                    assert "magnitude_from" not in row
                if row["effect"] == "Perform":
                    assert row["values_by_ml"][30] == 21


def test_deadly_receipt_scope_and_accuracy_maximum_hold():
    root = Path(__file__).resolve().parents[1]
    groups = json.loads((root / "web/data/items.json").read_text())["essence_placements"]["groups"]
    shield = next(row for row in groups["Shields"]["Extra"] if row["effect"] == "Insightful Deadly")
    assert "magnitude_from" not in shield
    accuracy = next(row for row in groups["Trinkets"]["Suffix"] if row["effect"] == "Accuracy")
    assert accuracy["values_by_ml"][-1] == 24
    assert "magnitude_from" not in accuracy


def test_spellpower_owns_only_receipted_first_components():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    table = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())
    curves = table["values_by_ml"]["effects"]
    tagged = []
    for menus in data["essence_placements"]["groups"].values():
        for records in menus.values():
            for recipe in records:
                parts = recipe.get("parts", [])
                if not parts or parts[0].get("magnitude_from") != "ddowiki":
                    continue
                power, implement = parts
                name = recipe["effect"]
                insight = name.startswith("Insightful ")
                assert name.removeprefix("Insightful ") in {
                    "Combustion", "Corrosion", "Devotion", "Glaciation", "Magnetism", "Resonance"}
                assert power["values_by_ml"] == list(map(int, curves["Ins. Spellpower" if insight else "Spellpower"]))
                assert implement["stat"] == "Spellcasting Implement"
                assert "magnitude_from" not in implement
                tagged.append(name)
    assert len(tagged) == 66 and len(set(tagged)) == 12
