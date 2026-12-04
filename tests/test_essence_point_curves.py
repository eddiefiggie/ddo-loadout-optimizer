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
    assert len(rows) == 23
    for row in rows:
        component, stat, bonus, floor, family = WIKI_POINT_CURVES[row["effect"]]
        assert (row["source_stat"], row["stat"], row["bonus_type"], row["min_ml"], row["unit"]) == (
            component, stat, bonus, floor, "flat")
        assert row["values_by_ml"] == [int(value) for value in raw[family]]
    offered = [opt for opt in data["essence_crafting"] if opt["effect"] in WIKI_POINT_CURVES]
    assert len(offered) == 6
    for opt in offered:
        assert len(opt["affixes"]) == 1
        grant = opt["affixes"][0]
        assert grant["magnitude_source"] == "ddowiki"
        assert grant["values_by_ml"] == [int(v) for v in raw[WIKI_POINT_CURVES[opt["effect"]][-1]]]
