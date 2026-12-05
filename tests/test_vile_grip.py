"""Exact Found-on rosters, independent ML receipts, and ordered Bool occurrences."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from src import harvest_affixes as harvest
from src.harvest_meta import load_structural_roster

SEED = Path(harvest.SHARD_PATH).parent


def test_vile_grip_rosters_and_typed_carriers():
    meta = json.loads((SEED / "wiki_item_meta.json").read_text())["records"]
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    by_host = defaultdict(list)
    for item in raw:
        by_host[item["url"], item["name"], item["ml"], item["type"], item["slot"]].append(item)
    with (SEED / "vile_grip.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({r["item_path"] for r in rows}) == 99
    assert sum(int(r["copies"]) for r in rows) == 101
    tiers = defaultdict(list)
    for r in rows:
        path, ml, name, effect = r["item_path"], int(r["ml"]), r["catalog_name"], r["effect"]
        category = r["category"].replace("_", " ")
        hosts = by_host[path, name, ml, category, "Weapon"]
        assert len(hosts) == int(r["copies"]) == (2 if path.endswith('_Longbow') else 1)
        assert all(i == hosts[0] for i in hosts)
        receipt = meta[name]
        assert (receipt["ml"], receipt["type"], receipt["slot"], receipt["revid"]) == (
            ml, category, "Weapon", int(r["item_revision"]))
        assert not any("Vile Grip" in a["name"] for a in hosts[0]["affixes"])
        tiers[ml].append("|".join((path.removeprefix("/page/Item:"), str(ml), effect)))
    expected = {18: (50, "935dc0b56d67c16a9c83c2c75c5ff440bdc8f89380a0c00e07d1310957f8a2a2"),
                32: (49, "659dc8ac0a7fa68116555ab541cb1779781d98be7ca0727bb1cc0fae22c0041b")}
    assert set(tiers) == set(expected)
    for ml, (count, digest) in expected.items():
        assert len(tiers[ml]) == count
        assert hashlib.sha256("\n".join(sorted(tiers[ml])).encode()).hexdigest() == digest


def test_longbow_fixed_effect_order_and_legendary_dart_boundary():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    for prefix in ("", "Legendary "):
        bows = [i for i in raw if i["name"] == prefix + "Defiled Reliquary Longbow"]
        result, _ = harvest.apply(bows, {}, switched=())
        assert len(result) == 2
        for bow in result:
            expected = ["Enhancement Bonus (Weapon)", "Improved Destruction", "Unholy", "Evil Blast",
                        prefix + "Vile Grip of the Hidden Hand"]
            if prefix:
                expected.append("Taint of Evil")
            assert [a["name"] for a in bow["affixes"]] == expected
            assert bow["affixes"][4] == {"name": expected[4], "type": "Bool", "value": 1}
    dart = next(i for i in raw if i["name"] == "Defiled Reliquary Dart")
    controls = [dict(dart, ml=32), dict(dart, url="/page/Item:Legendary_Defiled_Reliquary_Dart"),
                dict(dart, name="Another variant"), dict(dart, slot="Offhand"), dict(dart, type="Clubs")]
    assert harvest.apply(controls, {}, switched=())[0] == controls
