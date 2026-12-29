"""The two Lion’s Mane variants have independent fixed health tooltips."""
import hashlib
import json
from pathlib import Path
from unittest import TestCase

from src import planner_items, wiki_affix_carriers as carrier


def test_epic_lions_mane_fixed_health_uses_explicit_tooltip():
    name = "Epic Lion's Mane"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[2110]
    seed = json.loads(carrier.SHARD.read_bytes())["records"][name]
    row = carrier.item_occurrence_hosts()[name]
    rev, grants = carrier.carrier_affixes(item)
    assert item["name"] == name and rev == 630208 and not item["affixes"]
    assert grants == [
        dict(name="False Life", type="Insight", value="20"),
        dict(name="Constitution", type="Insight", value="4"),
        dict(name="Armor Class", type="Insight Natural", value="5"),
        dict(name="Fortitude Save", type="Insight", value="3"),
    ]
    wrong = dict(row, fixed_health_tooltip={"position": 0, "text": "+20 Hit Points"})
    digest = hashlib.sha256(json.dumps(
        [wrong, carrier.signature(name, seed), [], item["affix_carrier_source"]],
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    with TestCase().assertRaisesRegex(ValueError, "explicit Insightful False Life"):
        carrier.restore_item_occurrences(dict(item, occurrence_source=digest), seed, wrong)


def test_heroic_lions_mane_replays_intake_then_applies_only_the_proven_type():
    from src import harvest_affixes
    name = "Lion's Mane"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[5506]
    seed = json.loads(carrier.SHARD.read_bytes())["records"][name]
    row = carrier.item_occurrence_hosts()[name]
    rev, grants = carrier.carrier_affixes(item)
    assert item["name"] == name and rev == 633261 and not item["affixes"]
    assert grants == [
        dict(name="False Life", type="Enhancement", value="10"),
        dict(name="Constitution", type="Insight", value="2"),
        dict(name="Armor Class", type="Insight Natural", value="2"),
        dict(name="Fortitude Save", type="Insight", value="1"),
    ]
    source = {k: row[k] for k in ("name", "url", "ml", "slot", "type")}
    raw = dict(source, affixes=grants)
    shard = {"records": {name: seed}}
    result, stats = harvest_affixes.apply([raw], shard)
    assert not stats["problems"]
    assert result == [dict(raw, affixes=[dict(grants[0], type="Insight"), *grants[1:]])]
    assert grants[0]["type"] == "Enhancement"
    tip = row["fixed_health_tooltip"]
    assert tip == {"position": 0, "text": "Insightful False Life: Passive +10 Insight bonus to Hit Points."}
    for change in (dict(tip, position=1), dict(tip, text=tip["text"].replace("10", "20")),
                   dict(tip, text=tip["text"].replace(" Insight ", " Enhancement "))):
        wrong = dict(row, fixed_health_tooltip=change)
        digest = hashlib.sha256(json.dumps(
            [wrong, carrier.signature(name, seed), [], item["affix_carrier_source"]],
            sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        with TestCase().assertRaisesRegex(ValueError, "Insightful False Life"):
            carrier.restore_item_occurrences(dict(item, occurrence_source=digest), seed, wrong)
    for bad in (dict(raw, ml=28), dict(raw, affixes=grants[1:]), dict(raw, affixes=grants + grants[:1]),
                dict(raw, affixes=[dict(grants[0], value="20"), *grants[1:]])):
        with TestCase().assertRaises(ValueError):
            harvest_affixes.apply([bad], shard)
