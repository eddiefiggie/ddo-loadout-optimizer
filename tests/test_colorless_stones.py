from collections import Counter

from src import colorless_stones, crafting_catalog


def test_colorless_ownership_and_release_census():
    reconstructed = {}
    colorless_stones.apply(reconstructed)
    owned = reconstructed["Colorless Augment Slot"]["*"]
    assert Counter(row["ml"] for row in owned) == {
        1: 8, 4: 26, 8: 26, 11: 1, 12: 26, 14: 1, 16: 26, 18: 1,
        20: 32, 22: 6, 24: 32, 25: 1, 28: 26, 30: 23, 32: 27,
    }
    sets = [row for row in owned if "set" in row]
    assert len(sets) == 21
    assert all(row["ml"] == 30 and "affixes" not in row for row in sets)
    served = crafting_catalog.load_catalog()
    live = served["Colorless Augment Slot"]["*"]
    assert len(live) == 289
    assert [row["name"] for row in live] == sorted({row["name"] for row in live})
    assert [row for row in live if row.get("wiki_url") and row["ml"] != 36] == owned
    assert [row["name"] for row in live if not row.get("wiki_url")] == ["Diamond of the Magi"]
    colorless_stones.apply(served)
    assert served["Colorless Augment Slot"]["*"] == live


def test_colorless_table_boundaries_and_individual_receipts():
    rows = {row["name"]: row for row in colorless_stones.choices()}
    for name, stat, ml, kind, value, rev in (
        ("Diamond of Balance +5", "Balance", 4, "Competence", "5", 736867),
        ("Diamond of Spot +20", "Spot", 32, "Competence", "20", 737076),
        ("Diamond of Intelligence +14", "Intelligence", 32, "Enhancement", "14", 736982),
        ("Diamond of Exceptional Intelligence +1", "Intelligence", 20, "Exceptional", "1", 736937),
        ("Diamond of Insightful Intelligence +5", "Intelligence", 24, "Insight", "5", 736976),
        ("Diamond of Festive Intelligence +2", "Intelligence", 22, "Festive", "2", 736943),
        ("Clearwater Diamond", "1 Positive Healing every minute", 1, "Bool", 1, 736855),
        ("The Master's Gift", "Heroic Inspiration", 1, "Bool", 1, 736621),
    ):
        assert rows[name]["wiki_url"] == f"https://ddowiki.com/?oldid={rev}"
        assert rows[name]["ml"] == ml
        assert rows[name]["affixes"] == [{"name": stat, "type": kind, "value": value}]
    assert all("Use Magic Device" not in name for name in rows)
