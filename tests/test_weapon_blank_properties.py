"""Each restored intrinsic property belongs to one directly observed fixed row."""
import csv
import json
from src.harvest_meta import load_structural_roster
from collections import Counter, defaultdict
from pathlib import Path

from src import harvest_affixes as harvest

SEED = Path(harvest.SHARD_PATH).parent


def test_weapon_blank_sources_and_physical_copies():
    raw = load_structural_roster(SEED / "raw/gearplanner_items.json")
    meta = json.loads((SEED / "wiki_item_meta.json").read_text())["records"]
    hosts = defaultdict(list)
    for item in raw:
        hosts[item["url"], item["ml"], item["type"], item["name"], item["slot"]].append(item)
    with (SEED / "weapon_blank_properties.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len({r["item_path"] for r in rows}) == 132
    assert Counter(r["effect"] for r in rows) == {
        "Green Steel": 32, "Legendary Green Steel": 33, "Alchemical (Prototype)": 33, "Thunder-Forged": 34}
    assert len({r["source_revision"] for r in rows}) == 33
    for r in rows:
        effect, name, ml = r["effect"], r["catalog_name"], int(r["ml"])
        assert r["printed_label"] == ("Thunder-Forged (Tier 0)" if effect == "Thunder-Forged" else effect)
        assert ml == {"Alchemical (Prototype)": 12, "Green Steel": 12, "Thunder-Forged": 22,
                      "Legendary Green Steel": 26}[effect]
        category = r["category"].replace("_", " ")
        group = hosts[r["item_path"], ml, category, name, "Weapon"]
        assert len(group) == int(r["copies"]) == 1
        m = meta[name]
        assert (m["ml"], m["slot"], m["type"], m["revid"]) == (ml, "Weapon", category, int(r["item_revision"]))
        assert not any(a["name"] == effect for a in group[0]["affixes"])
    selected = {r["item_path"] for r in rows}
    assert "/page/Item:Thunder-Forged_Handwraps" in selected
    assert "/page/Item:Thunder-Forged_Alloy_Club" in selected
    assert "/page/Item:Green_Steel_Dart" not in selected
    assert not any(r["category"] in {"Great_Clubs", "War_Hammers"} for r in rows)
