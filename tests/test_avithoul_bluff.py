from copy import deepcopy
from unittest import TestCase

from src.avithoul_bluff import NAME, NOTE, VIA, restore


def test_seal_bluff_requires_exact_host_and_engraving():
    host = dict(source_item=NAME, variant_id=NAME, ml=21, slot="Ring", type="Finger items",
                wiki_url="https://ddowiki.com/page/Item:Seal_of_House_Avithoul",
                affixes=[dict(stat=s, bonus_type=t, value=v) for s, t, v in [
                    ("Deception", "Enhancement", 5), ("Deception", "Insight", 3),
                    ("Improved Deception", "Enhancement", 5)]])
    records = {NAME: {"revid": 677131}}
    case = TestCase()
    for field, wrong in [("source_item", "Other"), ("ml", 20), ("slot", "Necklace"),
                         ("printed_effect_note", "Existing"), ("affixes", host["affixes"][::-1])]:
        with case.assertRaises(ValueError):
            restore([dict(deepcopy(host), **{field: wrong})], records)
    for key, value in [("value", 3), ("stat", "Deception"), ("bonus_type", "Insight")]:
        bad = deepcopy(host)
        bad["affixes"][2][key] = value
        with case.assertRaises(ValueError):
            restore([bad], records)
    with case.assertRaises(ValueError):
        restore([deepcopy(host)], {NAME: {"revid": 1}})
    restore([host], records)
    assert host["affixes"][2] == dict(stat="Bluff", value=5, bonus_type="Enhancement", via=VIA)
    assert host["printed_effect_note"] == NOTE
