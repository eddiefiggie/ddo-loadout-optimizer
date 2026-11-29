"""Regression for the six legacy pages' cumulative upgrade lists."""
import json
from pathlib import Path


def test_legacy_cove_tiers():
    catalog = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    items = {item["variant_id"]: item for item in catalog["items"]}
    for family in ("Brawling Gloves", "Ring of the Buccaneer", "Treasure Hunter's Spyglass"):
        for level in (20, 24):
            page = f"Epic {family} (legacy) (level {level})"
            assert page not in items
            for tier in (1, 2, 3):
                item = items[f"{page} (tier {tier})"]
                assert item["acquisition_routes"] == ["event"]
                slots = ["Yellow" if family == "Brawling Gloves" else "Green"]
                assert item["augment_slots"] == (slots if tier == 3 else [])
                stats = {a["name"]: (a["type"], int(a["value"])) for a in item["affixes"]}
                if family == "Brawling Gloves":
                    for effect in ("Spike-Studded", "Glass Jaw Strike"):
                        assert stats[effect] == ("Bool", 1)
                    assert stats["Deception"] == ("Enhancement", 5 if (level, tier) == (24, 3) else 4)
                elif family == "Ring of the Buccaneer":
                    assert any(a["name"] == "Swim" and a["type"] == "Competence" and int(a["value"]) == (15 if level == 20 else 17) for a in item["affixes"])
                else:
                    assert sum(a["name"] == "Use Magic Device" for a in item["affixes"]) == 1
                    assert stats["Use Magic Device"] == ("Enhancement" if tier == 3 else "Competence", 3 if level == 20 else 4)


def test_heroic_legacy_grants_and_acquisition():
    catalog = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    items = {item["variant_id"]: item for item in catalog["items"]}
    for index, level in enumerate((4, 8, 12, 16)):
        for tier in (1, 2, 3):
            def stats(family):
                row = items[f"{family} (legacy) (level {level}) (tier {tier})"]
                assert row["acquisition_routes"] == ["event"]
                assert not row["augment_slots"]
                return {(a["name"], a["type"]): int(a["value"]) for a in row["affixes"]}

            gloves = stats("Brawling Gloves")
            assert gloves["Strength", "Enhancement"] == 2 + index + (tier == 3)
            assert gloves["Spike-Studded", "Bool"] == 1
            assert (("Glass Jaw Strike", "Bool") in gloves) == (level >= 12)
            assert gloves.get(("Deception", "Enhancement")) == (index + 1 if tier >= 2 else None)
            ring = stats("Ring of the Buccaneer")
            assert ring["Dexterity", "Enhancement"] == 2 + index + (tier == 3)
            assert ring["Swim", "Competence"] == (5, 7, 11, 13)[index]
            assert ring.get(("Armor Class", "Deflection")) == (index + 1 if tier >= 2 else None)
            assert (("Underwater Action", "Bool") in ring) == (level >= 8)
            glass = stats("Treasure Hunter's Spyglass")
            skill = ((5, 7, 11, 13) if tier == 1 else (7, 11, 13, 15))[index]
            assert glass["Spot", "Competence"] == glass["Search", "Competence"] == skill
            assert glass.get(("Use Magic Device", "Competence")) == (None, 1, 1, 3)[index]
            assert (("Detect Secret Doors clicky", "Bool") in glass) == (level < 16)
            assert (("True Seeing", "Bool") in glass) == (level == 16)
            assert glass.get(("Intelligence", "Exceptional" if level == 16 else "Enhancement")) == (
                (3, 4, 5, 1)[index] if tier == 3 else None)
