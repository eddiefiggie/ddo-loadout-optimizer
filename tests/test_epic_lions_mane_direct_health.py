"""The fixed Epic Lion's Mane tooltip, not the heroic effect, supplies Insight."""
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
