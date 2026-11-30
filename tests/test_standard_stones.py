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


def test_named_socket_effects_and_quarantined_benefits():
    import json
    from pathlib import Path
    from src import named_socket_stones
    from src.spell_focus import SAVES, ALL_SKILLS
    choices = list(named_socket_stones.choices())
    assert Counter(c for c, _ in choices) == {"Red": 30, "Blue": 7, "Yellow": 12}
    assert len({r["wiki_url"] for _, r in choices}) == 49
    built = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    by_id = {r["variant_id"]: r for r in built["items"]}
    for color, stone in choices:
        live = by_id[stone["name"]]
        assert live["wiki_url"] == stone["wiki_url"] and live["slot"] == color
        if all(a["type"] == "Bool" for a in stone["affixes"]):
            assert all(a["type"] == "Bool" and str(a["value"]) == "1" for a in live["affixes"])
    hero = by_id["Sapphire of Heroism"]["affixes"]
    assert {a["name"] for a in hero if a["type"] == "Morale" and a["value"] == "2"} == {"Accuracy", *SAVES, *ALL_SKILLS}
    assert len(hero) == 26
    assert {a["name"] for a in by_id["Crystallized Drop of Tea"]["affixes"]} == {"Efficient Metamagic - Empower"}
    assert {a["name"] for a in by_id["Draconic Soul Gem"]["affixes"]} == {
        element + " Resistance" for element in ("Fire", "Cold", "Acid", "Electric")}
