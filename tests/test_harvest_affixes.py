"""#907 — switched families take their enchantments from our own wiki harvest.

The overlay matches an item's harvested affixes against gear-planner's as one set,
never one at a time, keeps an item whole when any mapped call was unreadable, and
refuses a dump it does not fully describe."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import harvest_affixes as HA  # noqa: E402
from src import planner_items  # noqa: E402

DATASET = os.path.join(ROOT, "web", "data", "items.json")


def _rec(name, affixes, slot="Weapon"):
    return {"name": name, "slot": slot, "affixes": [{"name": n, "type": t, "value": v} for n, t, v in affixes]}


def _apply(raw, records):
    return HA.apply(raw, {"records": records})


def test_two_legitimate_affixes_of_one_name_both_survive():
    gp = _rec("Amplin", [("Spell Focus Mastery", "Quality", "2"), ("Spell Focus Mastery", "Exceptional", "2")])
    out, st = _apply([gp], {"Amplin": {"affixes": [["Spell Focus Mastery", "Quality", 2],
                                                   ["Spell Focus Mastery", "Exceptional", 2]]}})
    assert out[0]["affixes"] == gp["affixes"] and st["unchanged"] == 2 and st["replaced"] == 0


def test_a_value_and_a_type_are_replaced_in_place_and_gaps_are_added():
    gp = _rec("W", [("Enhancement Bonus (Weapon)", "Enhancement", "+15"), ("Acid Lore", "Equipment", "5"),
                    ("Seeker", "Exceptional", "3"), ("Holy", "Bool", 1)])
    out, st = _apply([gp], {"W": {"affixes": [["Enhancement Bonus (Weapon)", "Enhancement", 15],
                                              ["Acid Lore", "Equipment", 15], ["Seeker", "Insight", 3],
                                              ["Deadly", "Competence", 4]]}})
    assert out[0]["affixes"] == [
        {"name": "Enhancement Bonus (Weapon)", "type": "Enhancement", "value": "+15"},
        {"name": "Acid Lore", "type": "Equipment", "value": "15"},
        {"name": "Seeker", "type": "Insight", "value": "3"},
        {"name": "Holy", "type": "Bool", "value": 1},
        {"name": "Deadly", "type": "Competence", "value": "4"}], "order kept; Holy untouched; Deadly added"
    assert (st["unchanged"], st["replaced"], st["added"]) == (1, 2, 1)


def test_an_item_with_an_unreadable_mapped_call_keeps_its_affixes_whole():
    gp = _rec("Magi Staff", [("Wizardry", "Enhancement", "100")])
    out, st = _apply([gp], {"Magi Staff": {"affixes": [], "unread": ["Wizardry"]}})
    assert out[0] is gp and st["kept_whole"] == 1


def test_other_families_are_not_touched():
    gp = _rec("Costume", [("Strength", "Enhancement", "5")], slot="Cosmetic")
    out, _ = _apply([gp], {"Costume": {"affixes": [["Strength", "Enhancement", 6]]}})
    assert out[0] is gp


def test_a_switched_record_the_harvest_never_saw_is_refused():
    _, st = _apply([_rec("New Blade", [])], {"Other": {"affixes": []}})
    assert any("New Blade" in p for p in st["problems"])


def test_a_weapon_kind_on_a_non_weapon_keeps_the_item_whole():
    gp = _rec("Unreviewed Shield", [("Enhancement Bonus (Armor)", "Enhancement", "+5")], slot="Offhand")
    out, st = _apply([gp], {"Unreviewed Shield": {"affixes": [["Enhancement Bonus (Weapon)", "Enhancement", 5]]}})
    assert out[0] is gp and st["weapon_kind_on_non_weapon"] == 1


def test_values_use_gear_planners_spelling():
    assert HA.fmt("Enhancement Bonus (Weapon)", 5) == "+5" and HA.fmt("Orb Bonus", 4) == "+4"
    assert HA.fmt("Enhancement Bonus (Weapon)", -1) == "-1" and HA.fmt("Strength", 6) == "6"


def test_the_committed_shard_covers_the_vendored_dump():
    with open(planner_items.RAW_PATH, encoding="utf-8") as fh:
        raw = json.load(fh)
    _, st = HA.apply(raw, HA.load())
    assert st["problems"] == [] and st["records"] > 3000


def test_the_build_stamps_the_switch():
    if not os.path.exists(DATASET):
        raise AssertionError("web/data/items.json is missing — build it first")
    with open(DATASET, encoding="utf-8") as fh:
        ha = json.load(fh)["metadata"]["planner_coverage"]["harvest_affixes"]
    # #907 — every family switched: weapons first (56 replaced, 39 kept whole), then
    # armor, offhand, jewelry, clothing and quivers. `added` is the wiki-stated affixes
    # gear-planner never parsed (mostly rune arms, already supplied downstream).
    assert set(ha["families"]) >= {"Weapon", "Armor", "Offhand", "Ring", "Helm", "Boots"}
    # 129/31/415 when every family first switched; then the qualified-text rule was
    # narrowed to mapped calls (a qualified augment slot produces no affix) and 141
    # presence templates gained a mapper, so far fewer items are kept whole.
    # Tier 3 (typed effects) then read 3,167 more affixes exactly as gear-planner has
    # them, typed Distant Incite on both Crownblade cloaks, and added Chulchannad's
    # Claw's Cold Absorption; a declined form (charge absorption, Enhanced Ghostly)
    # keeps an item whole only beside a read call of its own template (3 items).
    # Skills' Stat Skills, Linguistics and Persuasion branches (2026-10-25) freed 57
    # items (57 variants) and confirmed 200 affixes, all exactly as gear-planner has
    # them, so replaced/added did not move. Command's default amount and the four
    # parameterless Special Skills then freed 13 more and confirmed 35 affixes.
    # The tier-2 ruling's named forms becoming Declined freed 80 items (80 variants)
    # and confirmed 168 affixes, all exactly as gear-planner has them. #941's signed
    # Wizardry numbers, Profane Life Force spelling and Wizardry IV/VIII (the code's
    # Magi/Archmagi) freed 14 more and confirmed 39.
    # Magi/Archmagi and the two Pirate effects then became presences: 21 affixes
    # confirmed, kept_whole unchanged (the decline had already freed those items).
    # An enhancement of 0 then became the Masterwork presence the template renders:
    # 12 items (13 variants) freed, 23 affixes confirmed.
    # The #907 close-out read Eidolon's `29<u></u>` and declined Exceptional Resistance
    # (Reflex): 2 freed, 6 confirmed. The 18 still whole are accepted (evidence doc).
    assert ha["replaced"] == 126 and ha["added"] == 32 and ha["kept_whole"] == 1
    assert ha["complete_records"] == 24
    assert ha["unchanged"] == 24225
    assert ha.get("weapon_kind_on_non_weapon", 0) == 0


def test_reviewed_tactics_lists_do_not_depend_on_planner_affixes():
    shard = HA.load()
    for name, duration in (("Belt of Whirling Blades", 6), ("Legendary Belt of Whirling Blades", 11),
                           ("The Brass Admiral", 11)):
        slot = "Helm" if name == "The Brass Admiral" else "Belt"
        for old in ([], [{"name": "obsolete", "type": "Insight", "value": "99"}]):
            result, stats = HA.apply([{"slot": slot, "name": name, "affixes": old}], shard)
            affixes = {a["name"]: (a["type"], a["value"]) for a in result[0]["affixes"]}
            assert affixes["Tendon Slice"] == ("Untyped", str(duration))
            assert affixes["Combat Mastery"] == ("Insight", "3" if duration == 6 else "6")
            assert "obsolete" not in affixes
            assert stats["complete_records"] == 1
            if slot == "Helm":
                assert affixes["Max Filigree Slots"] == ("Untyped", "3")


def test_battered_shield_affixes_survive_planner_removal():
    shard = HA.load()
    for name in HA.BATTERED_SHIELDS:
        raw = {"name": name, "slot": "Offhand", "affixes": []}
        result, stats = HA.apply([raw], shard)
        assert stats["complete_records"] == 1
        assert [(a["name"], a["type"], a["value"]) for a in result[0]["affixes"]] == [
            ("Armor Class", "Shield", "6"), ("Enhancement Bonus (Armor)", "Enhancement", "+3"),
            ("Acid Guard", "Bool", 1), ("Acid Absorption", "Enhancement", "15"),
            ("Absorb Enchantment Spells", "Bool", 1),
        ]


def test_epic_golden_guile_complete_affixes_survive_planner_removal():
    raw = {"name": "Epic Golden Guile", "slot": "Necklace", "affixes": []}
    result, stats = HA.apply([raw], HA.load())
    assert stats["complete_records"] == 1
    assert [(a["name"], a["type"], a["value"]) for a in result[0]["affixes"]] == [
        ("Ghostly", "Bool", 1), ("Bluff", "Competence", "17"), ("Diplomacy", "Competence", "17"),
        ("Alluring Skills Bonus", "Exceptional", "8"), ("Bluff", "Enhancement", "5"),
    ]


def test_chaos_bottles_use_complete_wiki_affixes_without_planner_rows():
    shard = HA.load()
    for name, potency, wizardry, sheltering in [
        ("Chaos in a Bottle", 52, 129, 16), ("Legendary Chaos in a Bottle", 98, 269, 33),
    ]:
        raw = {"name": name, "slot": "Trinket", "affixes": []}
        result, stats = HA.apply([raw], shard)
        assert [(a["name"], a["type"], a["value"]) for a in result[0]["affixes"]] == [
            ("Spell Turmoil", "Bool", 1), ("Potency", "Equipment", str(potency)),
            ("Wizardry", "Enhancement", str(wizardry)), ("Magical Sheltering", "Enhancement", str(sheltering)),
            ("Taint of Chaos", "Bool", 1),
        ]
        assert stats["complete_records"] == 1


def test_dissonance_robes_have_complete_wiki_lists_without_planner_affixes():
    shard = HA.load()
    for name, armor, power, resist in [
        ("Epic Robe of Dissonance", 6, 111, 36), ("Legendary Robe of Dissonance", 15, 146, 51),
    ]:
        result, stats = HA.apply([{"name": name, "slot": "Armor", "affixes": []}], shard)
        assert [(a["name"], a["type"], a["value"]) for a in result[0]["affixes"]] == [
            ("Armor Class", "Armor", str(armor)), ("Enhancement Bonus (Armor)", "Enhancement", f"+{armor}"),
            ("Spell Resonance", "Bool", 1), ("Soundproof", "Bool", 1),
            ("Sonic Spell Power", "Equipment", str(power)), ("Force Spell Power", "Equipment", str(power)),
            ("Sonic Resistance", "Enhancement", str(resist)),
        ]
        assert stats["complete_records"] == 1


def test_charged_robes_have_complete_wiki_lists_without_planner_affixes():
    expected = {
        "Epic Ironweave Robe": [
            ("Armor Class", "Armor", "6"), ("Greater Spark clicky", "Bool", 1),
            ("Enhancement Bonus (Armor)", "Enhancement", "+6"), ("Wizardry", "Enhancement", "195"),
            ("Lightning Lore", "Equipment", "16"), ("Electric Spell Power", "Equipment", "111"),
            ("Armor Class", "Deflection", "8"),
        ],
        "Regalia of the Phoenix": [
            ("Greater Inferno clicky", "Bool", 1), ("Evocation Focus", "Equipment", "1"),
            ("Fire Spell Power", "Equipment", "78"), ("Fire Lore", "Equipment", "13"),
            ("Feather Falling", "Bool", 1), ("Suppressed Power", "Bool", 1),
        ],
    }
    shard = HA.load()
    for name, affixes in expected.items():
        result, stats = HA.apply([{"name": name, "slot": "Armor", "affixes": []}], shard)
        assert [(a["name"], a["type"], a["value"]) for a in result[0]["affixes"]] == affixes
        assert stats["complete_records"] == 1


def test_reviewed_offhands_have_complete_wiki_lists_without_planner_affixes():
    expected = {
        "Bijio": [
            ('Armor Class', 'Shield', '11'),
            ('Universal Spell Power', 'Implement', '15'),
            ('Enhancement Bonus (Armor)', 'Enhancement', '+5'),
            ('Proof Against Poison', 'Enhancement', '6'),
            ('Proof Against Disease', 'Enhancement', '6'),
            ('Fire Absorption', 'Enhancement', '20'),
            ('Efficient Metamagic - Empower Healing', 'Enhancement', '1'),
            ('Positive Spell Power', 'Equipment', '72'),
        ],
        "Crystalline Ward": [
            ('Armor Class', 'Shield', '12'),
            ('Universal Spell Power', 'Implement', '15'),
            ('Enhancement Bonus (Armor)', 'Enhancement', '+5'),
            ('Arcane Casting Dexterity', 'Untyped', '5'),
            ('Potency', 'Equipment', '60'),
            ('Magical Sheltering', 'Insight', '9'),
            ('Magical Sheltering', 'Quality', '4'),
        ],
        "Dalorent's Seal": [
            ('Armor Class', 'Shield', '8'),
            ('Universal Spell Power', 'Implement', '12'),
            ('Enhancement Bonus (Armor)', 'Enhancement', '+4'),
            ('Sacred', 'Bool', 1),
            ('Positive Spell Power', 'Equipment', '60'),
            ('Radiance', 'Equipment', '60'),
            ('Lesser Turning', 'Bool', 1),
        ],
        "Dethek Runestone": [
            ('Armor Class', 'Shield', '23'),
            ('Universal Spell Power', 'Implement', '39'),
            ('Enhancement Bonus (Armor)', 'Enhancement', '+13'),
            ('Permanent Efficacy', 'Bool', 1),
            ('Positive Spell Power', 'Insight', '71'),
            ('Armor Class', 'Natural', '13'),
            ('Stone Paws', 'Bool', 1),
            ('Runic Revitalization', 'Bool', 1),
        ],
        "Legendary Crystalline Ward": [
            ('Armor Class', 'Shield', '27'),
            ('Universal Spell Power', 'Implement', '29'),
            ('Enhancement Bonus (Armor)', 'Enhancement', '+15'),
            ('Arcane Casting Dexterity', 'Untyped', '10'),
            ('Potency', 'Equipment', '98'),
            ('Magical Sheltering', 'Insight', '16'),
            ('Magical Sheltering', 'Quality', '8'),
        ],
        "Shield of Tireless Aid": [
            ('Armor Class', 'Shield', '10'),
            ('Universal Spell Power', 'Implement', '15'),
            ('Enhancement Bonus (Armor)', 'Enhancement', '+5'),
            ('Positive Spell Power', 'Equipment', '66'),
            ('Healing Amplification', 'Exceptional', '20'),
            ('Healers Bounty', 'Bool', 1),
        ],
        "Sphere of Waves": [
            ('Universal Spell Power', 'Implement', '28'),
            ('Enhancement Bonus', 'Enhancement', '+15'),
            ('Paragon Cerulean Wave', 'Bool', 1),
            ('Frozen Storm Lore', 'Equipment', '21'),
            ('Power of the Frozen Storm', 'Equipment', '145'),
            ('Cold Resistance', 'Enhancement', '51'),
        ],
        "Thunder-Forged Orb": [
            ('Enhancement Bonus', 'Enhancement', '+9'),
            ('Thunder-Forged', 'Bool', 1),
        ],
    }
    shard = HA.load()
    for name, affixes in expected.items():
        result, stats = HA.apply([{"name": name, "slot": "Offhand", "affixes": []}], shard)
        assert [(a["name"], a["type"], a["value"]) for a in result[0]["affixes"]] == affixes
        assert stats["complete_records"] == 1


def test_rune_arm_table_reconstructs_all_owned_fields_and_keeps_three_holds():
    from collections import Counter
    tiers = HA._charge_tiers()
    assert Counter(tier for _, tier in tiers.values()) == {"2": 11, "3": 18, "4": 18, "5": 79}
    with open(planner_items.RAW_PATH, encoding="utf-8") as stream:
        raw = json.load(stream)
    def charge(item):
        return [a for a in item['affixes'] if a['name'] == 'Maximum Charge Tier']
    assert {i['url'] for i in raw if charge(i)} == {
        '/page/Item:Coronach_(historic)', '/page/Item:The_Astral_Projector', '/page/Item:The_Epic_Astral_Projector'}
    result, _ = HA.apply(raw, HA.load())
    seen = set()
    for item in result:
        key = (item.get('url'), item.get('ml'))
        if key in tiers:
            _, value = tiers[key]
            assert charge(item) == [{'name': 'Maximum Charge Tier', 'type': 'Untyped', 'value': value}]
            seen.add(key)
    assert seen == set(tiers)


def test_minor_artifact_capacity_matches_each_printed_item_and_level():
    from collections import Counter
    capacities = HA._artifact_capacities()
    assert Counter(capacities.values()) == {"1": 1, "3": 37, "4": 34, "5": 29}
    with open(planner_items.RAW_PATH, encoding="utf-8") as stream:
        raw = json.load(stream)
    name = "Max Filigree Slots"
    assert [i["name"] for i in raw if any(a["name"] == name for a in i["affixes"])] == ["The Brass Admiral"]
    result, _ = HA.apply(raw, HA.load())
    matched = set()
    for item in result:
        key = (item.get("url"), item.get("ml"))
        if key in capacities:
            assert key not in matched
            matched.add(key)
            expected = {"name": name, "type": "Untyped", "value": capacities[key]}
            assert item["affixes"][0] == expected
            assert sum(a["name"] == name for a in item["affixes"]) == 1
    assert matched == set(capacities)
    voice = next(i for i in raw if i["name"] == "Epic Voice of the Master")
    for changed in [dict(voice, ml=29), dict(voice, url="/page/Item:Voice_of_the_Master")]:
        unmatched, _ = HA.apply([changed], HA.load())
        assert not any(a["name"] == name for a in unmatched[0]["affixes"])


def test_shield_bonus_table_replaces_only_exact_shield_fields():
    from collections import Counter

    bonuses = HA._shield_bonuses()
    assert Counter(kind for _, _, kind in bonuses) == {
        "Large shields": 119, "Small shields": 48, "Bucklers": 56, "Tower shields": 72,
    }
    with open(planner_items.RAW_PATH, encoding="utf-8") as stream:
        raw = json.load(stream)

    def key(item):
        return item.get("url"), item.get("ml"), item.get("type")

    def shield_affixes(item):
        return [a for a in item["affixes"] if a["name"] == "Armor Class" and a.get("type") == "Shield"]

    migrated = [i for i in raw if key(i) in bonuses]
    assert len(migrated) == len(bonuses) == 295
    assert all(not shield_affixes(i) for i in migrated)
    restored, _ = HA.apply(migrated, HA.load())
    for item in restored:
        expected = {"name": "Armor Class", "type": "Shield", "value": bonuses[key(item)]}
        assert shield_affixes(item) == [expected]
        assert item["affixes"][0] == expected

    held = [i for i in raw if "Spectre Deflector (" in i["name"]]
    assert len(held) == 9
    assert all(key(i) not in bonuses and shield_affixes(i) for i in held)
    control = migrated[0]
    for changed in [dict(control, ml=0), dict(control, type="Orbs"), dict(control, url="")]:
        result, _ = HA.apply([changed], {})
        assert not shield_affixes(result[0])


def test_rendered_armor_table_fingerprints_and_affix_placement():
    import csv
    import hashlib
    from collections import defaultdict
    from pathlib import Path

    directory = Path(HA.SHARD_PATH).parent
    def read(name):
        with (directory / name).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    groups = defaultdict(list)
    for row in read("armor_ac.csv"):
        suffix = row["item_path"].removeprefix("/page/Item:")
        groups[row["armor_type"], suffix[0].upper()].append(
            "|".join((suffix, row["minimum_level"], row["armor_class"])))
    expected = {(r["armor_type"], r["group"]): (int(r["row_count"]), r["sha256"])
                for r in read("armor_ac_groups.csv")}
    assert len(expected) == 63 and sum(n for n, _ in expected.values()) == 605
    assert set(groups) == set(expected)
    for key, lines in groups.items():
        digest = hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()
        assert (len(lines), digest) == expected[key]

    bonuses = HA._armor_bonuses()
    with open(planner_items.RAW_PATH, encoding="utf-8") as stream:
        raw = json.load(stream)
    def identity(item):
        return item.get("url"), item.get("ml")
    def armor_affixes(item):
        return [a for a in item["affixes"] if (a["name"], a.get("type")) == ("Armor Class", "Armor")]

    migrated = [item for item in raw if identity(item) in bonuses]
    assert len(migrated) == len(bonuses) == 598
    assert all(not armor_affixes(item) for item in migrated)
    restored, _ = HA.apply(migrated, HA.load())
    for item in restored:
        source = {"name": "Armor Class", "type": "Armor", "value": bonuses[identity(item)]}
        assert armor_affixes(item) == [source]
        assert item["affixes"][0] == source
    sample = migrated[0]
    for change in [dict(sample, ml=0), dict(sample, type="Cloth armor"), dict(sample, url="")]:
        controls, _ = HA.apply([change], {})
        assert not armor_affixes(controls[0])


def test_cloth_armor_receipt_and_order():
    import csv
    import hashlib
    from pathlib import Path

    with (Path(HA.SHARD_PATH).parent / "cloth_armor_ac.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    lines = ["|".join((r["item_path"].removeprefix("/page/Item:"), r["minimum_level"],
                       r["armor_class"], r["named_bonus"])) for r in rows]
    assert len(set(lines)) == len(rows) == 251
    assert hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest() == (
        "256817f38a8bdd74f6937801e0cd173a78d21dc49e82adea7ce977d8ded92f0b")
    with open(planner_items.RAW_PATH) as stream:
        raw = [i for i in json.load(stream) if i["type"] == "Cloth armor"]
    receipt = {(r["item_path"], int(r["minimum_level"])): r for r in rows}
    grants = HA._cloth_armor_grants()
    assert len(grants) == 219 and sum(map(len, grants.values())) == 273
    result, _ = HA.apply(raw, HA.load())
    assert {(i["url"], i["ml"]) for i in raw} == set(receipt)
    for original, item in zip(raw, result):
        key = (item["url"], item["ml"])
        row = receipt[key]
        def armor_fields(record):
            return [(idx, a["value"]) for idx, a in enumerate(record["affixes"])
                    if a["name"] == "Armor Class" and a.get("type") == "Armor"]
        if key in grants:
            assert not armor_fields(original)
            assert armor_fields(item) == grants[key]
        elif row["source_route"] == "absent":
            assert row["armor_class"] == "0" and not armor_fields(item)
        else:
            assert armor_fields(item) == [(0, row["armor_class"])]
    sample = next(i for i in result if (i["url"], i["ml"]) in grants)
    try:
        HA.apply([sample], {})
    except ValueError as error:
        assert "Duplicate cloth armor bonus" in str(error)
    else:
        raise AssertionError("duplicate legacy cloth armor AC accepted")
