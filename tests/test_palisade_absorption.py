import copy
import unittest

from src.wiki_armor_effects import armor_effect_hosts, correct_palisade_absorption


def test_rejects_stale_source_or_projection():
    name = "Palisade, the Ward of Karliath"
    for field, value in (("revision", 1), ("slot", "Weapon"), ("ml", 32),
                         ("prefix", ["x"] * 5), ("tooltips", {"Curse Absorption": "click to activate"}),
                         ("value", 10), ("type", "Enhancement")):
        receipt = copy.deepcopy(armor_effect_hosts()[name])
        host = dict(receipt, slot="Off Hand", affixes=[dict(name="Curse Absorption clicky", type="Bool", value=1)])
        if field in ("type", "value"):
            host["affixes"][0][field] = value
        else:
            receipt[field] = value
        with unittest.TestCase().assertRaises(ValueError, msg=field):
            correct_palisade_absorption([host], {name: receipt})
