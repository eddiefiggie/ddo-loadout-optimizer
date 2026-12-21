"""Source the fixed Melee Power while retaining the separate Dazing fallback."""
import hashlib
import json
from pathlib import Path
from unittest import TestCase

from src import planner_items, wiki_affix_carriers as c


def test_demonic_shields_preserve_melee_power_and_independent_dazing():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    seeds = json.loads(c.SHARD.read_text())["records"]
    daze = dict(name="Dazing", type="Enhancement", value="12")
    power = dict(name="Melee Power", type="Enhancement", value="6")
    for index, rev in ((1870, 629887), (2259, 630410)):
        item = raw[index]
        name = item["name"]
        row = c.item_occurrence_hosts()[name]
        seed = seeds[name]
        actual, grants = c.carrier_affixes(item)
        assert actual == rev and item["affixes"] == [daze]
        assert [g["name"] for g in grants] == [
            "Enhancement Bonus (Armor)", "Dazing", "Impact", "Magical Sheltering", "Melee Power"]
        assert grants[-1] == power and grants.count(power) == 1
        for changed, tail in (
            (dict(row, melee_power_receipt=dict(row["melee_power_receipt"], bonus_type="Insight")), [daze]),
            (dict(row, melee_power_receipt=dict(row["melee_power_receipt"], value=7)), [daze]),
            (dict(row, melee_power_receipt=dict(row["melee_power_receipt"], stated_trigger="shield bash")), [daze]),
            (dict(row, positions=row["positions"][:-1]), [daze]),
            (row, []),
            (row, [daze, power]),
        ):
            payload = [changed, c.signature(name, seed), tail, item["affix_carrier_source"]]
            sig = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            with TestCase().assertRaisesRegex(ValueError, "changed scoped Melee Power source"):
                c.restore_item_occurrences(dict(item, occurrence_source=sig, affixes=tail), seed, changed)
