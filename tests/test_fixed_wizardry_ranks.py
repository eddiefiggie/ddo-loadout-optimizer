from copy import deepcopy
from unittest import TestCase

from src.wizardry_ranks import HOSTS, correct_fixed_ranks


def test_fixed_wizardry_checks_receipts_before_updating():
    items = []
    meta = {}
    for n, (revision, ml, slot, rank, previous) in HOSTS.items():
        items.append(dict(source_item=n, variant_id=n, ml=ml, slot=slot, affixes=[
            dict(stat=previous), dict(stat="Wizardry", bonus_type="Enhancement", value=str(rank))]))
        meta[n] = dict(revid=revision)
    case = TestCase()
    for changes in [dict(stat="Insightful Wizardry"), dict(value="150"), dict(bonus_type="Insight")]:
        bad = deepcopy(items)
        bad[-1]["affixes"][-1].update(changes)
        before = deepcopy(bad)
        with case.assertRaises(ValueError):
            correct_fixed_ranks(bad, meta)
        assert bad == before
    for bad, evidence in [(items[:-1], meta), (items + items[-1:], meta),
                          (items, {**meta, items[-1]["source_item"]: {"revid": 1}})]:
        with case.assertRaises(ValueError):
            correct_fixed_ranks(bad, evidence)
    ring = items[0]
    assert ring["source_item"] == "Ring of Thelis"
    for previous in (dict(stat="Spell Resistance"), dict(stat="Wizardry")):
        moved = deepcopy(items)
        moved[0]["affixes"][0] = previous
        with case.assertRaisesRegex(ValueError, "position"):
            correct_fixed_ranks(moved, meta)
    unrelated = dict(source_item="Other numeric Wizardry", affixes=[
        dict(stat="Wizardry", bonus_type="Enhancement", value="6")])
    correct_fixed_ranks(items + [unrelated], meta)
    assert unrelated["affixes"][0]["value"] == "6"
    assert [x["affixes"][1]["value"] for x in items] == ["175", "150", "175"] + ["150"] * 6 + ["250"] * 2
