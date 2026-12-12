from copy import deepcopy
from unittest import TestCase

from src.null_sickle import NAME, bind_hands


def test_null_rejects_changed_revision_hand_order_and_cost():
    printed = [
        ("Nullification", "Equipment", 145), ("Nullification", "Insight", 72),
        ("Void Lore", "Equipment", 21), ("Necromancy Focus", "Insight", 3),
        ("Devotion", "Equipment", 145), ("Devotion", "Insight", 72),
        ("Healing Lore", "Equipment", 21), ("Efficient Metamagic - Empower Healing", "Enhancement", 2),
        ("Universal Spell Power", "Implement", 28), ("Enhancement Bonus (Weapon)", "Enhancement", 15),
    ]
    affixes = [dict(stat=name, bonus_type=bonus, value=value) for name, bonus, value in printed]
    host = dict(source_item=NAME, variant_id=NAME, ml=28, type="Sickles", affixes=affixes)
    records = {NAME: {"revid": 690666}}
    case = TestCase()
    with case.assertRaises(ValueError):
        bind_hands([host], {NAME: {"revid": 1}})
    for a, b in [(0, 4), (6, 8), (7, 9)]:
        wrong = deepcopy(host)
        rows = wrong["affixes"]
        rows[a], rows[b] = rows[b], rows[a]
        with case.assertRaises(ValueError):
            bind_hands([wrong], records)
    wrong = deepcopy(host)
    wrong["affixes"][7]["value"] = "3"
    with case.assertRaises(ValueError):
        bind_hands([wrong], records)
    bind_hands([host], records)
    assert len(host["affixes"]) == 9
