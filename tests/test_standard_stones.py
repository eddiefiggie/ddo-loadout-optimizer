from collections import Counter
from src import crafting_catalog, standard_stones


def test_standard_menus_rebuild_independently_and_only_for_released_tiers():
    catalog = {}
    standard_stones.apply(catalog)
    shipped = crafting_catalog.load_catalog()
    assert Counter(color for color, _ in standard_stones.choices()) == {"Red": 126, "Blue": 116, "Yellow": 49}
    for key, group in catalog.items():
        reconstructed = group["*"]
        names = {row["name"] for row in reconstructed}
        assert len(names) == len(reconstructed)
        assert reconstructed == [row for row in shipped[key]["*"] if row["name"] in names]
        assert all(row["ml"] < 36 and row["wiki_url"] for row in reconstructed)
    yellow = {row["name"] for row in catalog["Yellow Augment Slot"]["*"]}
    assert "Topaz of Spell Penetration +8" not in yellow
    assert "Topaz of Spell Penetration +9" in yellow
    assert all(row["name"] != "Sapphire of Good Luck +3" for row in catalog["Blue Augment Slot"]["*"])


def test_individual_revisions_rebuild_all_67_choices_with_unique_ids():
    from src import individual_stones
    import json
    from pathlib import Path
    raw = json.loads((Path(__file__).resolve().parents[1] / "data/seed/compendium/raw/gearplanner_crafting.json").read_text())
    shipped = crafting_catalog.load_catalog()
    choices = list(individual_stones.choices())
    assert Counter(c for c, _ in choices) == {"Red": 20, "Blue": 14, "Yellow": 33}
    assert len({r["wiki_url"] for _, r in choices}) == len({r["name"] for _, r in choices}) == 67
    for color, row in choices:
        key = color + " Augment Slot"
        assert row in shipped[key]["*"]
        assert row["name"] not in {s["name"] for s in raw[key]["*"]}
