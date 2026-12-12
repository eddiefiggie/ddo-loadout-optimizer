"""Direct, single-component Wiki point curves on confirmed menu placements."""
import json
from pathlib import Path

from src.essence_source import WIKI_POINT_CURVES


def test_direct_point_curves_preserve_all_levels_and_solver_scope():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    source = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())
    raw = source["values_by_ml"]["effects"]
    rows = [row for menus in data["essence_placements"]["groups"].values()
            for records in menus.values() for row in records
            if row["effect"] in WIKI_POINT_CURVES and row.get("magnitude_from") == "ddowiki"]
    assert len(rows) == 256
    for row in rows:
        component, stat, bonus, floor, family = WIKI_POINT_CURVES[row["effect"]]
        assert (row["source_stat"], row["stat"], row["bonus_type"], row["min_ml"], row["unit"]) == (
            component, stat, bonus, floor, "flat")
        assert row["values_by_ml"] == [int(value) for value in raw[family]]
    offered = [opt for opt in data["essence_crafting"] if opt["effect"] in WIKI_POINT_CURVES]
    assert len(offered) == 108
    for opt in offered:
        assert len(opt["affixes"]) == 1
        grant = opt["affixes"][0]
        assert grant["magnitude_source"] == "ddowiki"
        assert grant["values_by_ml"] == [int(v) for v in raw[WIKI_POINT_CURVES[opt["effect"]][-1]]]

def test_family_receipts_exclude_unverified_placements_and_differing_curves():
    data = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    assert not any(row["effect"] == "Constitution" for row in groups["Shields"]["Prefix"])
    for menus in groups.values():
        for rows in menus.values():
            for row in rows:
                if row["effect"] in {"Insightful Listen", "Insightful Spellsight", "Perform"}:
                    assert row["magnitude_from"] == "ddowiki"
                if row["effect"] == "Perform":
                    assert row["values_by_ml"][30] == 21


def test_deadly_receipt_scope_and_accuracy_main_table_maximum():
    root = Path(__file__).resolve().parents[1]
    groups = json.loads((root / "web/data/items.json").read_text())["essence_placements"]["groups"]
    shield = next(row for row in groups["Shields"]["Extra"] if row["effect"] == "Insightful Deadly")
    assert shield["magnitude_from"] == "ddowiki"
    accuracy = next(row for row in groups["Trinkets"]["Suffix"] if row["effect"] == "Accuracy")
    assert accuracy["values_by_ml"][-1] == 24
    assert accuracy["magnitude_from"] == "ddowiki"


def test_spellpower_primary_and_weapon_implement_receipts():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    table = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())
    curves = table["values_by_ml"]["effects"]
    tagged = []
    weapons = []
    for group, menus in data["essence_placements"]["groups"].items():
        for menu, records in menus.items():
            for recipe in records:
                parts = recipe.get("parts", [])
                if not parts or parts[-1]["stat"] != "Spellcasting Implement":
                    continue
                implement = parts[-1]
                if group == "Shields" and recipe["effect"] in {"Slaying", "Soul Capturing"}:
                    assert implement["quarantined"] and implement["bonus_type"] == "Implement"
                    assert implement["magnitude_from"] == "ddowiki" and implement["values_by_ml"] == [None]*19 + list(range(20,37))
                    continue
                if group in {"Melee weapons", "Ranged weapons", "Shields"} and recipe["effect"].removeprefix("Insightful ") in {
                    "Combustion", "Corrosion", "Devotion", "Glaciation", "Impulse", "Magnetism",
                    "Nullification", "Radiance", "Reconstruction", "Resonance",
                }:
                    assert menu == ("Suffix" if recipe["effect"].startswith("Insightful ") else "Prefix")
                    assert implement["quarantined"] and implement["source_bonus_type"] == "Implement"
                    assert implement["magnitude_from"] == "ddowiki"
                    assert implement["values_by_ml"] == list(range(1, 37))
                    weapons.append((group, menu, recipe["effect"]))
                else:
                    assert group == "Orbs" and implement["evidence_status"] == "unknown"
                    assert implement["quarantined"] and "values_by_ml" not in implement
                if parts[0].get("magnitude_from") != "ddowiki":
                    continue
                power, implement = parts
                name = recipe["effect"]
                insight = name.startswith("Insightful ")
                assert name.removeprefix("Insightful ") in {
                    "Combustion", "Corrosion", "Devotion", "Glaciation", "Magnetism", "Resonance",
                    "Impulse", "Nullification", "Radiance", "Reconstruction"}
                assert power["values_by_ml"] == list(map(int, curves["Ins. Spellpower" if insight else "Spellpower"]))
                assert implement["stat"] == "Spellcasting Implement"
                tagged.append(name)
    assert len(set(weapons)) == 50
    assert len(tagged) == 70 and len(set(tagged)) == 20


def test_receipted_host_component_values_survive_removing_pinned_modifiers():
    from unittest.mock import patch
    from src import essence_source as source
    root = Path(__file__).resolve().parents[1]
    rows = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())["values_by_ml"]["effects"]
    receipts = source.wiki_placement_receipts(source.wiki_recipe_names(), "essence_wiki_host_placements.csv")
    names = set(source.WIKI_SPELLPOWER_CHANNELS)
    names |= {"Insightful " + n for n in names}
    names |= {n for n, spec in WIKI_POINT_CURVES.items() if spec[-1] == "Resistance"}
    def selected(catalog):
        result = {}
        for group, menus in catalog["groups"].items():
            for menu, options in menus.items():
                for record in options:
                    name = record["effect"]
                    if name in names and (group, menu) in receipts.get(name, []):
                        result[group, menu, name] = record
        return result
    baseline = selected(source.build_catalog(wiki_point_rows=rows))
    assert len(baseline) == 50
    assert all(p["magnitude_from"] == "ddowiki" for row in baseline.values()
               for p in row.get("parts", [row]) if p.get("magnitude_sourced"))


def test_verified_recipes_rebuild_without_any_pinned_recipe_records():
    from unittest.mock import patch
    from src import essence_source as source
    root = Path(__file__).resolve().parents[1]
    shard = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())
    groups = {}
    for (effect, group), menu in source.WIKI_PLACEMENT_OVERRIDES.items():
        groups.setdefault(group, {}).setdefault(menu, []).append({"effect": effect})
    kwargs = dict(wiki_groups=groups, wiki_point_rows=shard["values_by_ml"]["effects"])
    raw = root / "data/seed/compendium/raw"
    assert all(not (raw / filename).exists() for filename in ("yourddo_essence_recipes.json", "YOURDDO_SOURCE.json"))
    baseline = source.build_catalog(**kwargs)
    assert len(source.wiki_recipe_names()) == len(baseline["recipe_names"]) == 368
    assert baseline["source"] == "ddowiki"
    for name in source.WIKI_ENERGY_RESISTANCES:
        pairs = {(group, menu) for group, menus in baseline["groups"].items()
                 for menu, options in menus.items() if any(o["effect"] == name for o in options)}
        assert pairs == {("Cloaks", "Prefix"), ("Trinkets", "Prefix"), ("Trinkets", "Suffix"),
                         ("Rings", "Suffix"), ("Armors", "Suffix"), ("Shields", "Suffix"),
                         ("Orbs", "Suffix"), ("Headgear", "Extra")}


def test_combined_ability_receipts_keep_ml20_floor_and_sibling_ownership():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    raw = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())
    values = [None] * 19 + list(map(int, raw["values_by_ml"]["effects"]["Ability"][19:]))
    names = {"Arcanist's": "Charisma", "Artificing": "Intelligence",
             "Fortifying": "Constitution", "Limber": "Dexterity"}
    records = [r for ms in data["essence_placements"]["groups"].values()
               for rs in ms.values() for r in rs if r["effect"] in names]
    assert len(records) == 10
    for r in records:
        first, second = r["parts"]
        assert first["stat"] == names[r["effect"]] and first["values_by_ml"] == values
        assert first["magnitude_from"] == "ddowiki" and second.get("magnitude_from") == "ddowiki"


def test_independent_strength_uses_both_trinket_menus_and_the_wiki_belt_suffix():
    root = Path(__file__).resolve().parents[1]
    groups = json.loads((root / "web/data/items.json").read_text())["essence_placements"]["groups"]
    pairs = {(group, menu) for group, menus in groups.items() for menu, options in menus.items()
             if any(r["effect"] == "Strength" for r in options)}
    assert pairs == {("Trinkets", "Prefix"), ("Trinkets", "Suffix"), ("Bracers", "Prefix"),
                     ("Gloves", "Prefix"), ("Belts", "Suffix"), ("Boots", "Suffix")}


def test_crafted_banes_display_d10_and_preserve_solver_presence():
    from src import essence_source as source
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    curve = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())["values_by_ml"]["effects"]["Bane"]
    for host in ("Melee weapons", "Ranged weapons"):
        rows = [r for r in groups[host]["Suffix"] if r["effect"] in source.WIKI_BANE_RECIPES]
        assert len(rows) == 24
        assert all(r["unit"] == "dice" and r["values_by_ml"] == curve for r in rows)
    options = [o for o in data["essence_crafting"] if o["effect"] in source.WIKI_BANE_RECIPES]
    assert len(options) == 19
    assert all(o["presence"] and set(map(int, o["affixes"][0]["values_by_ml"])) == {1} for o in options)


def test_crafted_metamagics_have_named_fixed_costs_only_on_extra_hosts():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    recipes = {f"Efficient Metamagic - {feat}": 2 if feat == "Maximize" else 1
               for feat in ("Empower", "Empower Healing", "Enlarge", "Extend", "Maximize")}
    placements = data["essence_placements"]
    found = [(host, menu, row) for host, menus in placements["groups"].items()
             for menu, rows in menus.items() for row in rows if row["effect"] in recipes]
    assert len(found) == 10
    for name, cost in recipes.items():
        matches = [(h, m, r) for h, m, r in found if r["effect"] == name]
        assert {(h, m) for h, m, _ in matches} == {("Rune Arms", "Extra"), ("Trinkets", "Extra")}
        assert all(r["flag"] and f"by {cost} SP" in r["effect_detail"] for _, _, r in matches)
    assert data["metadata"]["essence_crafting_coverage"]["extra_slot_min_ml"] == 10
    assert not any(option["effect"] in recipes for option in data["essence_crafting"])


def test_on_hit_damage_shards_preserve_menus_dice_and_solver_presence():
    from src import essence_source as source
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    dice = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())["values_by_ml"]["effects"]["Effect (dmg)"]
    assert dice[0] == "1d6" and dice[-1] == "7d6" and len(dice) == 36
    for name, component in source.WIKI_HIT_EFFECTS.items():
        menu = "Suffix" if name in {"Bludgeon Effect", "Piercing Effect", "Slashing Effect"} else "Prefix"
        expected = {("Melee weapons", menu), ("Ranged weapons", menu)}
        if name in source.WIKI_ALIGNMENT_EFFECTS:
            expected.add(("Orbs", "Prefix"))
        placements = {(g, m): r for g, ms in groups.items() for m, rows in ms.items()
                      for r in rows if r["effect"] == name}
        assert set(placements) == expected
        for row in placements.values():
            assert row["source_stat"] == component and row["unit"] == "dice"
            assert row["values_by_ml"] == dice and "on hit" in row["effect_detail"]
            if name in source.WIKI_ALIGNMENT_EFFECTS:
                _, opposed = source.WIKI_ALIGNMENT_EFFECTS[name]
                assert f"A {opposed} wielder suffers one negative level" in row["effect_detail"]
        option, = [o for o in data["essence_crafting"] if o["effect"] == name]
        assert (option["family"], option["menu"], option["presence"]) == ("Melee", menu, True)
        assert set(map(int, option["affixes"][0]["values_by_ml"])) == {1}



def test_conditional_save_prefixes_preserve_scope_without_general_save_credit():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    from src.essence_source import WIKI_CONDITIONAL_SAVES
    expected = {"Bracers", "Cloaks", "Necklaces", "Trinkets", "Rune Arms"}
    for name, (stat, bonus, _, detail) in WIKI_CONDITIONAL_SAVES.items():
        found = set()
        for group, menus in data["essence_placements"]["groups"].items():
            for menu, records in menus.items():
                for record in records:
                    if record["effect"] != name:
                        continue
                    found.add(group)
                    assert (menu, record["min_ml"]) == (("Extra",10) if bonus == "Insight" else ("Prefix",1))
                    assert record["stat"] == stat and record["bonus_type"] == bonus
                    assert record["effect_detail"] == detail and record["quarantined"]
                    assert not record["rankable"] and len(record["values_by_ml"]) == 36
                    assert (record["values_by_ml"][0], record["values_by_ml"][-1]) == ((0,5) if bonus == "Insight" else (1,12))
        assert found == ({"Necklaces","Rings","Trinkets"} if bonus == "Insight" else expected)
        assert all(option["effect"] != name for option in data["essence_crafting"])

def test_one_line_spellpower_tooltips_and_ml23_source_conflict():
    from src.essence_source import WIKI_WEAPON_SPELLPOWER
    data = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    rows = [(group, menu, r) for group, menus in data["essence_placements"]["groups"].items()
            for menu, records in menus.items() for r in records
            if r["effect"].removeprefix("Insightful ") in WIKI_WEAPON_SPELLPOWER]
    assert len(rows) == 180
    singles = []
    for group, menu, record in rows:
        insight = record["effect"].startswith("Insightful ")
        primary = record.get("parts", [record])[0]
        assert primary["values_by_ml"][22] == (61 if insight else 122)
        assert primary["magnitude_from"] == "ddowiki"
        if (insight and menu == "Extra") or (not insight and (menu == "Suffix" or group in {"Armors", "Gloves", "Trinkets"})):
            assert "parts" not in record
            singles.append(record)
    assert len(singles) == 110


def test_four_weapon_compounds_have_separate_receipted_units_and_shared_floor():
    from src.essence_source import WIKI_WEAPON_PROC_PARTS
    data = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    for group in ("Melee weapons", "Ranged weapons"):
        records = data["essence_placements"]["groups"][group]["Prefix"]
        for name, expected in WIKI_WEAPON_PROC_PARTS.items():
            if name == "Dynamic":
                assert all(r["effect"] != name for r in records)
                recipe = next(r for r in data["essence_placements"]["groups"]["Shields"]["Prefix"] if r["effect"] == name)
            else:
                recipe = next(r for r in records if r["effect"] == name)
            assert recipe["min_ml"] == 20
            assert [p["source_stat"] for p in recipe["parts"]] == list(expected)
            for part in recipe["parts"]:
                values = part["values_by_ml"]
                assert values[:19] == [None] * 19 and all(isinstance(v, str) for v in values[19:])
                assert part["unit"] == "proc" and part["magnitude_from"] == "ddowiki"
            if name == "Electrifying":
                values = recipe["parts"][0]["values_by_ml"]
                assert values[19] == "4d20 + 44 lightning damage" and values[-1] == "7d20 + 74 lightning damage"
            if name == "Annihilating":
                assert recipe["parts"][0]["values_by_ml"][19] == "2420 HP threshold; Fortitude DC 72"
            if name == "Mauling":
                assert recipe["parts"][0]["values_by_ml"][-1] == "7d8 on a critical hit"


def test_all_ordinary_skill_curves_and_exact_placements():
    from src import essence_source as source
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    shard = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())
    curve = list(map(int, shard["values_by_ml"]["effects"]["Skill"]))
    assert curve[30] == 20
    curve[30] = 21
    all_names = source.wiki_recipe_names()
    menus = source.wiki_placement_receipts(all_names)
    extra = source.wiki_placement_receipts(all_names, "essence_wiki_host_placements.csv")
    for name in source.WIKI_ORDINARY_SKILLS:
        found = set()
        for group, options in data["essence_placements"]["groups"].items():
            for menu, records in options.items():
                for r in records:
                    if r["effect"] == name:
                        assert r["values_by_ml"] == curve and r["bonus_type"] == "Competence"
                        assert r["magnitude_from"] == "ddowiki"
                        found.add((group, menu))
        assert found == set(menus.get(name, []) + extra.get(name, []))


def test_u81_lore_penetration_and_critical_ability_receipts():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]

    def item(group, menu, recipe):
        return next(row for row in groups[group][menu] if row["recipe"] == recipe)

    for element in ("Acid", "Cold", "Electricity", "Fire", "Force", "Light", "Negative", "Positive", "Repair", "Sonic"):
        row = item("Orbs", "Suffix", element + " Lore")
        assert row["bonus_type"] == "Equipment" and row["unit"] == "pct"
        assert row["values_by_ml"][0] == 6 and row["values_by_ml"][-1] == 24
    for part in item("Trinkets", "Suffix", "Spell Lore")["parts"]:
        assert part["values_by_ml"][0] == 1 and part["values_by_ml"][-1] == 14
    penetration = item("Trinkets", "Extra", "Insightful Spell Penetration")
    assert penetration["min_ml"] == 10
    assert penetration["values_by_ml"][12:16] == [2, 3, 3, 3]
    assert penetration["values_by_ml"][21] == 4
    for ability in ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom"):
        name = ability + " Damaging Effect"
        for group in ("Melee weapons", "Ranged weapons"):
            row = item(group, "Extra", name)
            assert row["values_by_ml"][0] == 1 and row["values_by_ml"][-1] == 4
            assert "critical hit" in row["effect_detail"]
        assert all(option["family"] != "Ranged" for option in data["essence_crafting"] if option["effect"] == name)
    assert [part["source_stat"] for part in item("Trinkets", "Prefix", "Changeling")["parts"]] == [
        "Transmutation Spell Focus", "Spell Resistance"]
    assert [part["source_stat"] for part in item("Cloaks", "Prefix", "Willful")["parts"]] == [
        "Wisdom", "Will Save"]


def test_spellpower_partial_retirement_needs_only_the_orb_component():
    from unittest.mock import patch
    from src import essence_source as source
    root = Path(__file__).resolve().parents[1]
    curves = json.loads((root / "data/seed/compendium/essence_crafting.json").read_text())["values_by_ml"]["effects"]
    groups = {}
    for (effect, group), menu in source.WIKI_PLACEMENT_OVERRIDES.items():
        groups.setdefault(group, {}).setdefault(menu, []).append({"effect": effect})
    kwargs = dict(wiki_point_rows=curves, wiki_groups=groups)
    baseline = source.build_catalog(**kwargs)
    orb = [r for options in baseline["groups"]["Orbs"].values() for r in options
           if any(p.get("evidence_status") == "unknown" for p in r.get("parts", []))]
    assert len(orb) == 20
    hosts = {group for group, menus in baseline["groups"].items()
             if any(row["recipe"] == "Earth Attuned" for row in menus.get("Prefix", []))}
    assert hosts == {"Melee weapons", "Ranged weapons"}


def test_u81_compound_and_individual_host_reconciliation():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    for name, menu in (("Incite", "Suffix"), ("Armor-Piercing", "Prefix"), ("Constitution", "Prefix")):
        assert all(row["effect"] != name for row in groups["Shields"][menu])
    for stat in ("Insightful Shatter", "Insightful Stunning", "Insightful Vertigo"):
        assert any(row["effect"] == stat for row in groups["Melee weapons"]["Extra"])
        assert all(row["effect"] != stat for row in groups["Ranged weapons"]["Extra"])
    ring = {row["recipe"]:row for row in groups["Rings"]["Prefix"]}
    assert ring["Celebrated"]["parts"][1]["values_by_ml"][19:] == [5,6,6,6,6,6,6,7,7,7,7,7,7,8,8,8,8]
    assert ring["Flame Absorbing"]["parts"][1]["values_by_ml"][-1] == 24
    assert ring["Frost Absorbing"]["parts"][1]["values_by_ml"][-1] == 17
    for name in ("Outlander's", "Relentless", "Sabotaging", "Thieving"):
        part = next(p for p in ring[name]["parts"] if p["stat"] == "Deception")
        assert part["values_by_ml"][19] == 7 and part["values_by_ml"][-1] == 13
        assert "qualifying sneak attacks" in part["effect_detail"]


def test_spell_resistance_orb_and_attack_mode_recipes():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    def names(group, menu):
        return {row["recipe"] for row in groups[group][menu]}
    assert "Spell Resistance" in names("Orbs", "Prefix")
    assert "Doubleshot" in names("Ranged weapons", "Suffix") - names("Melee weapons", "Suffix")
    assert "Doublestrike" in names("Melee weapons", "Suffix") - names("Ranged weapons", "Suffix")
    assert "Doublestrike" not in names("Shields", "Suffix")
    assert "Melee Alacrity" in names("Melee weapons", "Prefix") - names("Ranged weapons", "Prefix")
    bullying = next(r for r in groups["Bracers"]["Prefix"] if r["recipe"] == "Bullying")
    threat = next(p for p in bullying["parts"] if p["source_stat"] == "Melee Threat")
    assert threat["values_by_ml"][19] == 91 and threat["values_by_ml"][-1] == 143


def test_crafted_speed_save_scope_and_shield_implement():
    data = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    def prefix(host, name):
        return next(r for r in groups[host]["Prefix"] if r["recipe"] == name)
    for recipe, host in (("Swift","Rings"), ("Flowing","Boots"), ("Champion's","Boots")):
        parts = prefix(host, recipe)["parts"]
        assert [(p["stat"],p["values_by_ml"][19:]) for p in parts[:3]] == [
            ("Movement Speed",[30]*17), ("Melee Alacrity",[15]*17), ("Ranged Alacrity",[15]*17)]
    ranged = prefix("Trinkets", "Ranged Alacrity")
    assert ranged["stat"] == "Ranged Alacrity" and ranged["bonus_type"] == "Enhancement"
    for recipe in ("Slaying","Soul Capturing"):
        parts = prefix("Shields",recipe)["parts"]
        assert parts[-1]["bonus_type"] == "Implement" and parts[-1]["values_by_ml"][19:] == list(range(20,37))
        assert all(p["bonus_type"] != "Implement" for p in prefix("Armors",recipe)["parts"])
    for host,name in (("Trinkets","Illusory"),("Rings","Enchanting"),("Rings","Spellmaster's"),("Belts","Spellwarded")):
        p = prefix(host,name)["parts"][-1]
        assert p["quarantined"] and p["bonus_type"] == "Resistance" and p["stat"].startswith("Saves against")


def test_lucky_stabilized_and_warded_scopes_remain_distinct():
    from src import spell_focus
    data = json.loads((Path(__file__).resolve().parents[1] / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    def prefix(host, name):
        return next(row for row in groups[host]["Prefix"] if row["recipe"] == name)
    parts = prefix("Belts","Lucky")["parts"]
    assert {p["source_stat"] for p in parts if p["bonus_type"] == "Luck"} == set(spell_focus.GOOD_LUCK_TARGETS)
    assert {p["source_stat"] for p in prefix("Belts","Stabilized")["parts"]} == {"Constitution","Negative Absorption","Deathblock"}
    assert all(p["quarantined"] for p in prefix("Rings","Warded")["parts"])
    wintry = prefix("Shields","Wintry")["parts"]
    assert "amount unprinted" in wintry[-1]["values_by_ml"][-1]


def test_poison_ward_fallback_is_only_the_unquantified_resistance_sibling():
    from src import essence_source as source
    curves = json.loads((Path(__file__).resolve().parents[1] / "data/seed/compendium/essence_crafting.json").read_text())["values_by_ml"]["effects"]
    for name in source.POISON_RESISTANCE_HOLDS:
        row = source.wiki_recipe_with_component_fallback({"name":name}, curves)
        assert row["enchantments"][-1]["name"] == "Poison Resistance"
        assert "modifiers" not in row["enchantments"][-1]


def test_u81_scoped_saves_and_unprinted_proc_quantities():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / "web/data/items.json").read_text())
    groups = data["essence_placements"]["groups"]
    def find(group, menu, name):
        return next(r for r in groups[group][menu] if r["recipe"] == name)
    for effect in ("Enchantment Resistance", "Illusion Resistance", "Spell Saves"):
        row = find("Trinkets", "Extra", "Insightful " + effect)
        assert row["quarantined"] and row["bonus_type"] == "Insight"
        assert row["min_ml"] == 10 and row["values_by_ml"][9] == 2
        assert "Will" not in row["stat"]
    for effect in ("Desert Sand", "Resonant", "Honed"):
        proc = find("Melee weapons", "Prefix", effect)["parts"][0]
        assert proc["unit"] == "proc"
        assert any(word in proc["values_by_ml"][-1] for word in ("unprinted", "unknown"))
    parts = find("Melee weapons", "Prefix", "Night's Grasp")["parts"]
    assert parts[1]["values_by_ml"][19] == "2 Dexterity damage per hit"
    assert parts[1]["values_by_ml"][-1] == "4 Dexterity damage per hit"
    assert find("Belts", "Prefix", "Watchful")["parts"][0]["values_by_ml"][-1] == 7
    assert len([r for r in groups["Orbs"]["Prefix"] + groups["Orbs"]["Suffix"]
                if any(p.get("evidence_status") == "unknown" for p in r.get("parts", []))]) == 20
    poison = find("Trinkets", "Prefix", "Poison Ward")
    assert poison["descriptive_craft"] and poison["parts"][-1]["evidence_status"] == "unknown"
    assert "values_by_ml" not in poison["parts"][-1]
    assert poison["parts"][0]["values_by_ml"][-1] == 12


def test_1313_qualifying_damage_shares_one_prefix_with_hit_and_paired_stat():
    root = Path(__file__).resolve().parents[1]
    groups = json.loads((root / "web/data/items.json").read_text())["essence_placements"]["groups"]
    recipes = {
        "Assassin's": ("Doublestrike", {"Belts", "Boots", "Gloves", "Rings"}),
        "Outlander's": ("Doubleshot", {"Gloves", "Necklaces", "Rings"}),
        "Relentless": ("Deadly", {"Belts", "Boots", "Rings"}),
        "Sabotaging": ("Seeker", {"Gloves", "Goggles", "Rings"}),
        "Thieving": ("Accuracy", {"Gloves", "Necklaces", "Rings"}),
    }
    hit = [7,8,8,8,9,9,9,10,10,10,11,11,11,12,12,12,13]
    damage = [11,12,12,13,13,14,14,15,15,16,16,17,17,18,18,19,19]
    assert all(row["effect"] != "Deception" for row in groups["Goggles"]["Prefix"])
    for recipe, (paired_stat, hosts) in recipes.items():
        found = []
        for host, menus in groups.items():
            for menu, rows in menus.items():
                for row in rows:
                    if row.get("recipe") != recipe:
                        continue
                    found.append(host)
                    assert menu == "Prefix" and row["min_ml"] == 20
                    parts = {p["stat"]: p for p in row["parts"]}
                    assert len(row["parts"]) == 3
                    assert set(parts) == {paired_stat, "Deception", "Sneak Attack Damage"}
                    for stat, curve in (("Deception", hit), ("Sneak Attack Damage", damage)):
                        p = parts[stat]
                        assert p["sourced"] and not p["quarantined"]
                        assert (p["bonus_type"], p["unit"]) == ("Enhancement", "flat")
                        assert p["values_by_ml"] == [None] * 19 + curve
        assert sorted(found) == sorted(hosts)
    options = json.loads((root / "web/data/items.json").read_text())["essence_crafting"]
    ring_options = [o for o in options if o["effect"] in recipes]
    assert sorted(o["effect"] for o in ring_options) == sorted(recipes)
    for option in ring_options:
        assert (option["family"], option["menu"], option["compound"]) == ("Ring", "Prefix", True)
        assert len(option["affixes"]) == 3
        part = next(a for a in option["affixes"] if a["stat"] == "Sneak Attack Damage")
        assert (part["bonus_type"], part["values_by_ml"]) == ("Enhancement", [None] * 19 + damage)
