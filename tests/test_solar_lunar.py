from collections import Counter
from src import crafting_catalog, named_socket_stones, solar_lunar, standard_stones


def test_verified_gem_menus_are_independent_and_release_only():
    restored = {}
    solar_lunar.apply(restored)
    standard_stones.apply(restored, named_socket_stones.named_hub_choices())
    live = crafting_catalog.load_catalog()
    for socket, family, expected in (("Sun", "Solar", {1: 67, 20: 14, 30: 67}),
                                     ("Moon", "Lunar", {1: 37, 20: 3, 30: 37})):
        key = socket + " Augment Slot"
        choices = live[key]["*"]
        assert Counter(row["ml"] for row in choices) == expected
        names = [row["name"] for row in choices]
        assert names == sorted(set(names))
        assert {row["name"] for row in choices if row["ml"] == 20} == {
            f"{family} Gem of {label} (Epic)" for label in solar_lunar.EPIC[family]}
        assert restored[key]["*"] == [row for row in choices if row.get("wiki_url")]
        solar_lunar.apply(live)
        assert live[key]["*"] == choices


def test_table_missing_solar_heal_and_listen_has_two_individual_sources():
    rows = {row["name"]: row for row in solar_lunar.choices("Solar")}
    for tier, amount, revision in (("Heroic", "2", 738230), ("Legendary", "6", 738231)):
        row = rows[f"Solar Gem of Heal and Listen ({tier})"]
        assert row["wiki_url"] == f"https://ddowiki.com/?oldid={revision}"
        assert row["affixes"] == [{"name": stat, "type": "Artifact", "value": amount}
                                 for stat in ("Heal", "Listen", "Concentration")]
