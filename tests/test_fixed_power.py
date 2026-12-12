from copy import deepcopy
from unittest import TestCase

from src.fixed_power import HOSTS, correct_power


def test_fixed_power_checks_identity_and_rank_before_mutation():
    items, meta = [], {}
    for name, (revision, ml, slot, index, rank) in HOSTS.items():
        grants = [dict(stat="Other") for _ in range(index)]
        grants.append(dict(stat="Power", bonus_type="Enhancement", value=str(rank)))
        items.append(dict(source_item=name, variant_id=name, ml=ml, slot=slot, type="T", affixes=grants))
        meta[name] = dict(revid=revision, type="T")
    case = TestCase()
    for key, value in [("ml", -1), ("slot", "Other"), ("source_item", "Other")]:
        with case.assertRaises(ValueError):
            correct_power([*items[:-1], dict(items[-1], **{key: value})], meta)
    for change in [dict(stat="Wizardry"), dict(bonus_type="Insight"), dict(value="999")]:
        bad = deepcopy(items)
        bad[-1]["affixes"][-1].update(change)
        before = deepcopy(bad)
        with case.assertRaises(ValueError):
            correct_power(bad, meta)
        assert bad == before
    bad = deepcopy(items)
    bad[-1]["affixes"].insert(0, dict(stat="Other"))
    for hosts, evidence in [(items[:-1], meta), (bad, meta), (items + items[:1], meta),
                            (items, {**meta, items[-1]["source_item"]: {"revid": 0}})]:
        with case.assertRaises(ValueError):
            correct_power(hosts, evidence)
    upgraded = dict(deepcopy(items[-1]), variant_id="Unreviewed upgrade")
    original = deepcopy(upgraded)
    correct_power(items + [upgraded], meta)
    assert upgraded == original
