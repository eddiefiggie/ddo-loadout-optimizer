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
