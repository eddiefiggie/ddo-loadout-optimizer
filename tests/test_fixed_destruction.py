import csv
import hashlib
from src.harvest_meta import load_structural_roster
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes

SEED = Path(harvest_affixes.SHARD_PATH).parent
EFFECTS = {"Destruction", "Improved Destruction"}


def rows(filename):
    with (SEED / filename).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def test_fixed_rows_match_all_direct_table_fingerprints_and_variant_counts():
    records = rows("fixed_destruction.csv")
    groups = defaultdict(list)
    expected = Counter()
    for r in records:
        assert r["effect"] in EFFECTS and r["item_path"].startswith("/page/Item:")
        groups[r["category"]].append("|".join([r["item_path"].removeprefix("/page/Item:"), r["ml"], r["effect"]]))
        key = (r["item_path"], int(r["ml"]), r["category"].replace("_", " "), r["catalog_name"])
        assert key not in expected
        expected[key] = int(r["copies"])
    tables = rows("fixed_destruction_tables.csv")
    assert len(tables) == len(groups) == 39 and len(records) == 449
    for r in tables:
        lines = sorted(groups.pop(r["category"]))
        assert len(lines) == len(set(lines)) == int(r["count"])
        assert hashlib.sha256("\n".join(lines).encode()).hexdigest() == r["sha256"]
    assert not groups

    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    actual = Counter()
    held = Counter()
    for item in raw:
        key = (item["url"], item["ml"], item["type"], item["name"])
        old = [a for a in item["affixes"] if a["name"] in EFFECTS]
        if key in expected:
            assert item["slot"] == "Weapon" and not old
            actual[key] += 1
        else:
            held[item["type"]] += len(old)
    assert actual == expected and sum(actual.values()) == 473
    # Later direct receipts account for individual members of the original 24 holds.
    supplemental = Counter()
    for row in rows("fixed_weapon_effect_labels.csv") + rows("fixed_armor_shield_labels.csv"):
        if row["effect"] in EFFECTS:
            supplemental[row["category"]] += int(row["copies"])
    assert held + supplemental == {"Great Swords": 1, "Short Swords": 2, "Quarterstaffs": 11,
                     "Throwing Hammers": 9, "Light armor": 1}


def test_fixed_effect_requires_exact_weapon_identity_and_keeps_its_position():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    bow = next(i for i in raw if i["name"] == "Ferrocrystal Longbow")
    controls = [dict(bow, **change) for change in [
        {"ml": 6}, {"url": "/page/Item:Other"}, {"type": "Short Bows"},
        {"name": "Other variant"}, {"slot": "Offhand"},
    ]]
    result, _ = harvest_affixes.apply([bow, *controls], {}, switched=())
    assert result[0]["affixes"][2] == {"name": "Destruction", "type": "Bool", "value": 1}
    assert result[0]["affixes"][4] == {"name": "Crystal", "type": "Bool", "value": 1}
    assert result[0]["affixes"][3] == {"name": "Maiming", "type": "Bool", "value": 1}
    assert result[0]["affixes"][:2] == bow["affixes"]
    assert result[1:] == controls
    assert not any("Dream_Edge" in r["item_path"] or "Magistrate%27s_Scepter" in r["item_path"]
                   for r in rows("fixed_destruction.csv"))
