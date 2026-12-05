from collections import Counter
from src import crafting_catalog, standard_stones


def test_standard_menus_rebuild_independently_and_only_for_released_tiers():
    catalog = {}
    standard_stones.apply(catalog)
    shipped = crafting_catalog.load_catalog()
    assert Counter(color for color, _ in standard_stones.choices()) == {"Red": 126, "Blue": 126, "Yellow": 109}
    resistance_cap = {f"Topaz of {e} Resistance 50" for e in ("Acid", "Cold", "Electric", "Fire", "Sonic")}
    resistance_cap.add("Sapphire of Protection +12")
    for key, group in catalog.items():
        reconstructed = group["*"]
        names = {row["name"] for row in reconstructed}
        assert len(names) == len(reconstructed)
        assert reconstructed == [row for row in shipped[key]["*"] if row["name"] in names]
        assert all(row["wiki_url"] for row in reconstructed)
        assert all(row["ml"] < 36 or row["name"] in resistance_cap for row in reconstructed)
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
    assert {a["name"] for a in by_id["Crystallized Drop of Tea"]["affixes"]} == {"Efficient Metamagic - Empower"}
    assert {a["name"] for a in by_id["Draconic Soul Gem"]["affixes"]} == {
        element + " Resistance" for element in ("Fire", "Cold", "Acid", "Electric")}


def test_elemental_resistance_topazes_rebuild_after_raw_removal():
    import json

    with open(crafting_catalog.CRAFTING_PATH, encoding="utf-8") as source:
        raw = json.load(source)
    raw_names = {row["name"] for row in raw["Yellow Augment Slot"]["*"]}
    rebuilt = {}
    standard_stones.apply(rebuilt)
    menu = rebuilt["Yellow Augment Slot"]["*"]
    names = [row["name"] for row in menu]
    assert names == sorted(names)
    by_name = {row["name"]: row for row in menu}
    for element in ("Fire", "Cold", "Acid", "Electric", "Sonic"):
        stat = element + " Resistance"
        for ml, value in zip((1, 4, 8, 12, 16, 20, 24, 28, 32, 36), range(5, 51, 5), strict=True):
            name = f"Topaz of {stat} {value}"
            assert name not in raw_names
            assert by_name[name]["ml"] == ml
            assert by_name[name]["affixes"] == [{"name": stat, "type": "Enhancement", "value": str(value)}]

def test_standard_protection_and_proof_rows_physically_retired():
    import json

    with open(crafting_catalog.CRAFTING_PATH, encoding="utf-8") as source:
        raw = json.load(source)
    native = crafting_catalog.load_catalog()
    for color, label, stat, kind, levels, values in (
        ("Blue", "Sapphire of Protection", "Armor Class", "Deflection",
         (1, 4, 8, 12, 16, 20, 24, 28, 32, 36), (1, 3, 4, 5, 6, 8, 9, 10, 11, 12)),
        *(("Yellow", f"Topaz of Proof Against {hazard}", f"Proof Against {hazard}", "Enhancement",
           (4, 8, 12, 16, 20), (3, 4, 5, 6, 8)) for hazard in ("Disease", "Poison")),
    ):
        key = color + " Augment Slot"
        raw_names = {row["name"] for row in raw[key]["*"]}
        served = {row["name"]: row for row in native[key]["*"]}
        for ml, value in zip(levels, values, strict=True):
            name = f"{label} +{value}"
            assert name not in raw_names
            assert served[name]["ml"] == ml
            assert served[name]["affixes"] == [{"name": stat, "type": kind, "value": str(value)}]


def test_named_hub_stones_keep_ordered_payloads_locations_and_physical_removal():
    import json
    from src import named_socket_stones
    with open(crafting_catalog.CRAFTING_PATH, encoding="utf8") as source:
        raw = json.load(source)
    catalog = crafting_catalog.load_catalog()
    choices = list(named_socket_stones.named_hub_choices())
    assert Counter(color for color, _ in choices) == {"Red": 12, "Sun": 2, "Orange": 1, "Purple": 1}
    for color, option in choices:
        key = color + " Augment Slot"
        assert option["name"] not in {r["name"] for r in raw.get(key, {}).get("*", [])}
        assert [r for r in catalog[key]["*"] if r["name"] == option["name"]] == [option]
    for ml in (17, 18, 19, 26, 27, 28):
        host = f"Magistrate's Scepter (level {ml})"
        ghostbane = {"affixes": [{"name": "Ghostbane", "type": "Bool", "value": 1}]}
        assert ghostbane not in raw["One of the following"][host]
        assert catalog["One of the following"][host].count(ghostbane) == 1
