from unittest.mock import patch
from src import essence_source as source


def test_wiki_placement_receipts_survive_missing_pinned_menus():
    receipts = source.wiki_placement_receipts()
    assert sum(map(len, receipts.values())) == 1178
    for pairs in receipts.values():
        assert source.merge_recipe_placements([], pairs) == pairs
    # Strip only Perform's placements, keeping its enchantment payload intact.
    recipes = source.load()
    perform = next(r for r in recipes if r["name"] == "Perform")
    for key in source.MENUS:
        perform[key] = []
    # The retained Wiki group evidence still backs the six historical overrides.
    wiki_groups = {}
    for (effect, group), menu in source.WIKI_PLACEMENT_OVERRIDES.items():
        wiki_groups.setdefault(group, {}).setdefault(menu, []).append({"effect": effect})
    with patch.object(source, "load", return_value=recipes):
        catalog = source.build_catalog(wiki_groups=wiki_groups)
    actual = {(group, menu) for group, menus in catalog["groups"].items()
              for menu, rows in menus.items() if any(r["effect"] == "Perform" for r in rows)}
    assert actual == set(receipts["Perform"])
    assert ("Trinkets", "Extra") in actual
