"""Keep the fixed Vitality occurrence separate from selectable armor rolls."""
from copy import deepcopy
from unittest import TestCase

from src import harvest_meta, planner_items, wiki_armor_effects as armor, wiki_literal_grants


class GoristroVitalitySource(TestCase):
    def test_fixed_typed_grant_and_fail_closed_binding(self):
        import json
        name = "Hide of the Goristro"
        (host,) = [i for i in json.loads(armor.SHARD.with_name("raw").joinpath(
            "gearplanner_items.json").read_text()) if i["name"] == name]
        row = armor.armor_effect_hosts()[name]
        metadata = harvest_meta.load()["records"][name]
        # Upgrade is now independently sourced from the pinned Wiki item page.
        # Resolve that receipt before exercising the unchanged armor owner.
        self.assertEqual(host["affixes"], [])
        self.assertIn("literal_wiki_source", host)
        host = wiki_literal_grants.restore(host, metadata)
        self.assertEqual(host["affixes"], [{"name": "Upgrade", "type": "Bool", "value": 1}])
        full = armor.restore(host, row, metadata)
        self.assertEqual([(g["name"], g["type"], str(g["value"])) for g in full], [
            ("False Life", "Vitality", "20"), ("Armor Class", "Primal Natural", "3"),
            ("Upgrade", "Bool", "1")])
        for change in ({"positions": [[2, 0], [3, 2]]},
                       {"tooltips": {"Vitality +20": "+20 HP"}},
                       {"prefix": row["prefix"][:2] + ["Vitality +21", "Rough Hide +3"]}):
            mutated = dict(row, **change)
            signed = dict(host, armor_effect_source=armor.signature(
                mutated, host["affixes"], host["affix_carrier_source"]))
            with self.assertRaisesRegex(ValueError, "fixed Vitality evidence or owner"):
                armor.restore(signed, mutated, metadata)
        wrong = deepcopy(host)
        wrong["affixes"].append({"name": "False Life", "type": "Vitality", "value": "20"})
        wrong["armor_effect_source"] = armor.signature(row, wrong["affixes"], wrong["affix_carrier_source"])
        with self.assertRaisesRegex(ValueError, "fixed Vitality evidence or owner"):
            armor.restore(wrong, row, metadata)
        (expanded,) = [i for i in harvest_meta.load_structural_roster(
            planner_items.RAW_PATH, harvest_meta.load()) if i["name"] == name]
        self.assertEqual([(g["name"], g["type"], str(g["value"])) for g in expanded["affixes"]], [
            ("Enhancement Bonus (Armor)", "Enhancement", "+6"),
            ("False Life", "Vitality", "20"), ("Armor Class", "Primal Natural", "3"),
            ("Upgrade", "Bool", "1")])
        self.assertEqual(expanded["crafting"], [
            "One of the following ability bonuses", "One of the following tactics bonuses"])


def test_goristro_vitality_source():
    GoristroVitalitySource("test_fixed_typed_grant_and_fail_closed_binding").test_fixed_typed_grant_and_fail_closed_binding()
