import copy
import unittest

from src.wiki_armor_effects import armor_effect_hosts, correct_palisade_absorption


class PalisadeAbsorptionTest(unittest.TestCase):
    def test_rejects_stale_source_or_projection(self):
        name = "Palisade, the Ward of Karliath"
        for field, value in (("revision", 1), ("slot", "Weapon"), ("ml", 32),
                             ("prefix", ["x"] * 5), ("tooltips", {"Curse Absorption": "click to activate"}),
                             ("value", 10), ("type", "Enhancement")):
            with self.subTest(field=field):
                receipt = copy.deepcopy(armor_effect_hosts()[name])
                host = dict(receipt, slot="Off Hand", affixes=[dict(name="Curse Absorption clicky", type="Bool", value=1)])
                if field in ("type", "value"):
                    host["affixes"][0][field] = value
                else:
                    receipt[field] = value
                with self.assertRaises(ValueError):
                    correct_palisade_absorption([host], {name: receipt})
