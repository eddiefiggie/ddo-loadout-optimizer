"""Verified weapon-family receipts preserve physical copies, grants and positions."""
import csv
import json
from src.harvest_meta import load_structural_roster
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes as harvest

SEED = Path(harvest.SHARD_PATH).parent


def test_ranked_weapon_families_and_typed_quarterstaffs():
    meta = json.loads((SEED / "wiki_item_meta.json").read_text())["records"]
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    by_key = defaultdict(list)
    for i in raw:
        by_key[i["url"], i["name"], i["ml"], i["type"], i["slot"]].append(i)
    with (SEED / "ranked_weapon_families.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({r["item_path"] for r in rows}) == 258
    counts = Counter()
    for r in rows:
        copies = int(r["copies"])
        if not copies:
            assert r["item_path"] == "/page/Item:Miserable_Maiming_(legendary)"
            continue
        name, ml, category = r["catalog_name"], int(r["ml"]), r["category"].replace("_", " ")
        receipt = meta[name]
        assert (receipt["ml"], receipt["type"], receipt["slot"], receipt["revid"]) == (
            ml, category, "Weapon", int(r["item_revision"]))
        hosts = by_key[r["item_path"], name, ml, category, "Weapon"]
        assert len(hosts) == copies and all(i == hosts[0] for i in hosts)
        assert all(a.get("name") != r["effect"] for a in hosts[0]["affixes"])
        rank = r["printed_rank_or_percent"]
        counts[r["effect"], rank] += copies
        if r["effect"] == "Magical Efficiency":
            assert category == "Quarterstaffs" and r["bonus_type"] == "Enhancement"
            assert r["value"] == rank.removesuffix("%") == {12: "5", 29: "10"}[ml]
        else:
            assert (r["bonus_type"], r["value"]) == ("Bool", "1")
    assert counts == {("Weakening", "1"): 41, ("Weakening", "3"): 41, ("Vampirism", "1"): 81,
                      ("Magical Efficiency", "5%"): 25, ("Magical Efficiency", "10%"): 25,
                      ("Maiming", "3"): 27, ("Maiming", "4"): 5, ("Maiming", "5"): 1, ("Maiming", "7"): 15}


def test_typed_grant_requires_exact_staff_identity():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    staff = next(i for i in raw if i["name"] == "Legendary Combustible Devoted Quarterstaff")
    controls = [dict(staff, ml=12), dict(staff, type="Clubs"), dict(staff, name="Other variant"),
                dict(staff, url="/page/Item:Other"), dict(staff, slot="Offhand")]
    output, _ = harvest.apply([staff, *controls], {}, switched=())
    assert [a for a in output[0]["affixes"] if a["name"] == "Magical Efficiency"] == [
        {"name": "Magical Efficiency", "type": "Enhancement", "value": "10"}]
    assert all(not any(a["name"] == "Magical Efficiency" for a in i["affixes"]) for i in output[1:])
