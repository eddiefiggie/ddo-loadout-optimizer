from unittest.mock import mock_open, patch
from src import essence_source as source


def test_wiki_placement_receipts_survive_missing_pinned_menus():
    receipts = source.wiki_placement_receipts(source.wiki_recipe_names())
    assert sum(map(len, receipts.values())) == 1201
    for pairs in receipts.values():
        assert source.merge_recipe_placements([], pairs) == pairs
    catalog = source.build_catalog()
    actual = {(group, menu) for group, menus in catalog["groups"].items()
              for menu, rows in menus.items() if any(r["effect"] == "Perform" for r in rows)}
    assert actual == set(receipts["Perform"])
    assert ("Trinkets", "Extra") in actual

def test_receipts_reject_unknown_literal_recipe_group_or_revision():
    for row in ("Trinkets,Extra,Unknown,730872", "Unknown,Extra,Perform,684509",
                "Trinkets,Extra,Perform,730872|999999"):
        data = "group,menu,recipe,wiki_revisions\n" + row + "\n"
        with patch("builtins.open", mock_open(read_data=data)):
            try:
                source.wiki_placement_receipts({"Perform"})
            except source.EssenceSourceError:
                continue
            raise AssertionError(f"Accepted invalid receipt {row}")

def test_receipts_require_a_header_and_data():
    for data in ("", "wrong,header\n", "group,menu,recipe,wiki_revisions\n"):
        with patch("builtins.open", mock_open(read_data=data)):
            try:
                source.wiki_placement_receipts({"Perform"})
            except source.EssenceSourceError:
                continue
            raise AssertionError("Accepted empty or malformed receipt table")


def test_host_specific_receipts_respect_functionality_and_identity_holds():
    receipts = source.wiki_placement_receipts(source.wiki_recipe_names(), "essence_wiki_host_placements.csv")
    assert sum(map(len, receipts.values())) == 253
    assert ("Melee weapons", "Extra") in receipts["Strength Damaging Effect"]
    assert ("Ranged weapons", "Extra") in receipts["Strength Damaging Effect"]
    for host in ("Melee weapons", "Ranged weapons", "Orbs"):
        assert (host, "Suffix") in receipts["Insightful Combustion"]
        assert (host, "Suffix") in receipts["Acid Lore"]
    assert ("Orbs", "Extra") in receipts["Insightful Acid Resistance"]
    assert ("Orbs", "Extra") in receipts["Insightful Electric Resistance"]
