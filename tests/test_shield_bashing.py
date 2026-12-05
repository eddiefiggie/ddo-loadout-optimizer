"""Rendered top-level Shield Bashing receipts and catalog placement."""
import csv
from src.harvest_meta import load_structural_roster
import re
from collections import Counter
from pathlib import Path

from src import harvest_affixes as harvest

SEED = Path(harvest.SHARD_PATH).parent


def test_fixed_bash_receipts_and_unique_physical_carriers():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    carriers = Counter((i["url"], i["ml"], i["type"], i["name"]) for i in raw if i["slot"] == "Offhand")
    with (SEED / "shield_bashing.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert Counter(r["revision"] for r in rows) == {
        "326875": 32, "326877": 20, "326878": 19, "326874": 16, "629135": 1, "631982": 1}
    assert all(a["name"] != "Shield Bashing" for i in raw for a in i["affixes"])
    assert len({(r["item_path"], r["position"]) for r in rows}) == 89
    assert len({r["item_path"] for r in rows}) == 81
    for r in rows:
        assert carriers[r["item_path"], int(r["ml"]), r["category"], r["catalog_name"]] == 1
        prefix = {"Insight": "Insightful ", "Enhancement": ""}[r["tooltip_type"]]
        assert re.fullmatch(prefix + r"Shield Bashing \+\d+%?", r["printed_label"])


def test_distinct_bonuses_and_wrong_host_controls():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    shield = next(i for i in raw if i["name"] == "Defiled Azure Rotella")
    controls = [dict(shield, **change) for change in (
        {"name": "other copy"}, {"ml": 1}, {"type": "Orbs"}, {"slot": "Weapon"}, {"url": "/page/Item:Other"})]
    result, _ = harvest.apply([shield, *controls], {}, switched=())
    bash = lambda i: [(a["type"], a["value"]) for a in i["affixes"] if a["name"] == "Shield Bashing"]
    assert sorted(bash(result[0])) == [("Enhancement", "14"), ("Insight", "6")]
    assert all(not bash(i) for i in result[1:])
    duplicate = dict(shield, affixes=[*shield["affixes"], {"name": "Shield Bashing"}])
    try:
        harvest.apply([duplicate], {}, switched=())
    except ValueError as exc:
        assert "Duplicate Shield Bashing" in str(exc)
    else:
        raise AssertionError("accepted a second source of the same enchantment")
