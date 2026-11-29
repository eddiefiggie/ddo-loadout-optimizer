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
