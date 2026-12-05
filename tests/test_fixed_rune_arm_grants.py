"""Exact fixed Imbue and Blast placements in the observed Rune Arms table."""
import csv
import json
from pathlib import Path

from src import harvest_affixes
from src.harvest_meta import load_structural_roster


def test_rune_arm_receipts_preserve_rank_order_and_separate_blast():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    hosts = load_structural_roster(seed / "raw/gearplanner_items.json")
    meta = json.loads((seed / "wiki_item_meta.json").read_text())["records"]
    placements = harvest_affixes._fixed_rune_arm_grants()
    assert len(placements) == 127
    with (seed / "fixed_rune_arm_grants.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["item_path"], int(row["ml"]), "Rune Arms", row["catalog_name"], row["slot"]
            matched = [i for i in hosts if (i["url"], i["ml"], i["type"], i["name"], i["slot"]) == key]
            assert len(matched) == 1
            assert "Astral_Projector" not in key[0]
            assert meta[key[3]]["revid"] == int(row["item_revision"])
            (ip, imbue), (bp, blast) = placements[key]
            roman = ("I", "II", "III", "IV", "V", "VI")[int(imbue["value"]) - 1]
            assert imbue["name"] + " " + roman == "Rune Arm Imbue: " + row["imbue"]
            assert imbue["type"] == "Untyped" and ip != bp
            assert blast == dict(name=row["blast"], type="Bool", value=1)
            assert all(g not in matched[0]["affixes"] for g in (imbue, blast))


def test_historic_and_current_grants_and_held_projectors():
    seed = Path(harvest_affixes.SHARD_PATH).parent
    with (seed / "fixed_rune_arm_grants.csv").open(newline="") as stream:
        rows = {row["item_path"]: row for row in csv.DictReader(stream)}
    assert rows["/page/Item:Coronach_(historic)"]["blast"] == "Disrupt Undead"
    assert rows["/page/Item:Coronach"]["blast"] == "Light Spirals"
    assert rows["/page/Item:Glass_Cannon"]["imbue"] == "Bludgeon V, Fire V"
    for tier in (1, 2, 3):
        assert rows[f"/page/Item:Glass_Cannon_(legacy)_(tier_{tier})"]["imbue"] == "Fire V, Bludgeon V"
    raw = load_structural_roster(seed / "raw/gearplanner_items.json")
    projectors = [item for item in raw if "Astral_Projector" in item["url"]]
    assert len(projectors) == 2
    for item in projectors:
        assert item["url"] not in rows
        assert any(a["name"].startswith("Rune Arm Imbue:") for a in item["affixes"])
