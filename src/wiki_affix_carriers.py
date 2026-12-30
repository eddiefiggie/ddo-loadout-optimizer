"""Reconstruct explicitly owned ordered affixes from exact item revisions."""
import csv
import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

from src import charged_absorption
from src.harvest_affixes import ROMAN_VOID_LORE, fmt, offhand_affixes, _OFFHAND_RECEIPTS

SHARD = Path(__file__).resolve().parents[1] / "data/seed/compendium/wiki_item_affixes.json"


@lru_cache(maxsize=2)
def _records(path, timestamp):
    return json.loads(path.read_text())["records"]


def signature(name, receipt):
    fields = [name, receipt["revid"], receipt["affixes"]]
    return hashlib.sha256(json.dumps(fields, separators=(",", ":")).encode()).hexdigest()


def offhand_signature(name, receipt, result):
    payload = [signature(name, receipt), result]
    return "offhand:" + hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()


@lru_cache(maxsize=1)
def _printed_effects(path, timestamp):
    with path.open(newline="") as stream:
        return {row["item"]: row for row in csv.DictReader(stream)}


def printed_carrier(name, receipt):
    path = SHARD.with_name("printed_affix_carrier_effects.csv")
    row = _printed_effects(path, path.stat().st_mtime_ns).get(name)
    if not row or receipt.get("unread") or receipt.get("revid") != int(row["revision"]):
        raise ValueError(f"{name}: missing printed effect or changed item revision")
    values = [list(grant) for grant in receipt["affixes"]]
    effect = row["printed_effect"]
    if effect == "Power":
        # Power rev608588 grants 10 maximum SP per rank. Item carriers
        # serialize that rank; set definitions serialize its point value.
        ranks = ("I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X")
        if values or row["printed_value"] not in ranks:
            raise ValueError(f"{name}: unexpected Power carrier or rank")
        values = [["Power", "Enhancement", ranks.index(row["printed_value"]) + 1]]
    elif effect == "Rough Hide":
        if len(values) != 4 or values[-1][:2] != ["Fortification", "Insight"]:
            raise ValueError(f"{name}: unexpected Rough Hide carrier")
        values.insert(3, ["Armor Class", "Primal Natural", int(row["printed_value"])])
    else:
        # Element Lore V/VI contributes 15/16 percent. The historical roster
        # encodes the printed rank, while the served item uses the percentage.
        rank = {"V": 5, "VI": 6}.get(row["printed_value"])
        if (effect not in ("Acid Lore", "Lightning Lore") or rank is None or len(values) != 6
                or values[2] != [effect, "Equipment", rank + 10]):
            raise ValueError(f"{name}: printed lore rank disagrees with typed item receipt")
        values[2][2] = rank
    digest = hashlib.sha256(json.dumps([signature(name, receipt), row],
                                       separators=(",", ":")).encode()).hexdigest()
    result = [dict(name=stat, type=bonus, value=fmt(stat, value, bonus))
              for stat, bonus, value in values]
    return "printed:" + digest, result


@lru_cache(maxsize=1)
def _lore_members(path, timestamp):
    archive = json.loads(path.read_text())["_retired"]["2026-10-19-own-item-harvest"]
    return archive["entries"]


def lore_rank_carrier(name, receipt, members, identity):
    """Serialize a printed rank only for an independently matching elemental Lore."""
    if not members or not receipt.get("affixes") or receipt.get("unread") or receipt["revid"] != identity[-1]:
        raise ValueError(f"{name}: incomplete Lore receipts")
    values = [list(row) for row in receipt["affixes"]]
    ranks = "I II III IV V VI VII VIII IX X XI XII".split()
    for member in members:
        stat, numeral = member["stat"], member["numeral"]
        if numeral not in ranks or member["category"] != f"Category:{stat} {numeral} items":
            raise ValueError(f"{name}: incorrect Lore category or rank")
        rank = ranks.index(numeral) + 1
        label = "Cold Lore" if stat == "Ice Lore" else stat
        target = [label, "Equipment", rank + 10]
        if values.count(target) != 1:
            raise ValueError(f"{name}: ambiguous or mismatched typed Lore grant")
        values[values.index(target)][2] = rank
    evidence = [signature(name, receipt), identity, [[m["category"], m["numeral"]] for m in members]]
    digest = hashlib.sha256(json.dumps(evidence, separators=(",", ":")).encode()).hexdigest()
    return "lore:" + digest, [dict(name=s, type=b, value=fmt(s, v, b)) for s, b, v in values]


PARTIAL_WEAPON_HOSTS = frozenset(("The Cleaving Claw", "The Reaper of Lives"))


def first_weapon_enhancement(item, receipt):
    """Own only the first literal and exported grant on these two pinned pages."""
    from src.viktranium_weapon_hosts import UNIQUE_WEAPON_PAGES, unique_weapon_lines

    name = item["name"]
    if name not in PARTIAL_WEAPON_HOSTS:
        raise ValueError(f"{name}: unsupported partial enhancement owner")
    suffix = name.replace(" ", "_")
    revision, category, effect, _ = UNIQUE_WEAPON_PAGES[suffix]
    identity = ("/page/Item:" + suffix, 34, category, "Weapon")
    for key, expected in zip(("url", "ml", "type", "slot"), identity):
        if key in item and item[key] != expected:
            raise ValueError(f"{name}: partial enhancement identity mismatch")
    lines = unique_weapon_lines(suffix)
    match = re.fullmatch(r"\+(\d+) Enhancement Bonus", lines[0])
    if not match or sum("Enhancement Bonus" in line for line in lines) != 1:
        raise ValueError(f"{name}: ambiguous enhancement occurrence")
    stat, bonus = "Enhancement Bonus (Weapon)", "Enhancement"
    value = int(match[1])
    if (receipt.get("revid") != revision or receipt.get("unread")
            or receipt.get("affixes") != [[stat, bonus, value]]):
        raise ValueError(f"{name}: typed grant disagrees with literal weapon enhancement")
    tail = item.get("affixes")
    if not isinstance(tail, list) or len(tail) != 1 or not isinstance(tail[0], dict) or tail[0].get("name") != effect:
        raise ValueError(f"{name}: missing or overlapping residual affix")
    payload = [identity, revision, lines, signature(name, receipt), [0, 0]]
    digest = hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()
    return "partial:0:0:" + digest, [dict(name=stat, type=bonus, value=fmt(stat, value, bonus)), *tail]


# Individual item pages directly inspected on December 6. Record the first
# enchantment and the separate damage-row reading for the same revision.
ITEM_FIRST_GRANTS = {
    'Axe of the Unseen Blow': ('Axe_of_the_Unseen_Blow', 14, 'Hand Axes', 671289, '+5 Enhancement Bonus', 5),
    'Mace of Smiting': ('Mace_of_Smiting', 6, 'Heavy Maces', 633353, '+3 Enhancement Bonus', 3),
    'Mace of the Wraith': ('Mace_of_the_Wraith', 6, 'Heavy Maces', 633354, '+3 Enhancement Bonus', 3),
    "The Butcher's Teeth": ('The_Butcher%27s_Teeth', 35, 'Heavy Maces', 714116, '+16 Enhancement Bonus', 16),
    'Ironwood Khopesh (level 25)': ('Ironwood_Khopesh_(level_25)', 25, 'Khopeshes', 649658, '+7 Enhancement Bonus', 7),
    "Tchurvul's Kukri": ('Tchurvul%27s_Kukri', 8, 'Kukris', 672534, '+1 Enhancement Bonus', 1),
    'Poison-Tipped Crossbow': ('Poison-Tipped_Crossbow', 4, 'Light Crossbows', 666311, '+3 Enhancement Bonus', 3),
    "Belashyrra's Cleansed Scepter": ('Belashyrra%27s_Cleansed_Scepter', 16, 'Light Hammers', 690948, '+5 Enhancement Bonus', 5),
    "The Butcher's Tongue": ('The_Butcher%27s_Tongue', 35, 'Light Maces', 714117, '+16 Enhancement Bonus', 16),
    '+1 Starter Shortbow': ('%2B1_Starter_Shortbow', 2, 'Short Bows', 741918, '+1 Enhancement Bonus', 1),
    'Scorpion Tail Shortbow': ('Scorpion_Tail_Shortbow', 4, 'Short Bows', 634518, '+2 Enhancement Bonus', 2),
    'Gnashtooth Sickle': ('Gnashtooth_Sickle', 2, 'Sickles', 742879, '+2 Enhancement Bonus', 2),
    'Shining Crescents': ('Shining_Crescents', 10, 'Sickles', 722377, '+5 Enhancement Bonus', 5),
    'Earthshatter Warhammer': ('Earthshatter_Warhammer', 16, 'War Hammers', 742379, '+5 Enhancement Bonus', 5),
    'The Banhammer': ('The_Banhammer', 15, 'War Hammers', 669994, '+5 Enhancement Bonus', 5),
    "+1 Starter Great Axe": ("%2B1_Starter_Great_Axe", 2, "Great Axes", 627665, "+1 Enhancement Bonus", 1),
    "+2 Starter Great Axe": ("%2B2_Starter_Great_Axe", 4, "Great Axes", 627686, "+2 Enhancement Bonus", 2),
    "Drysvayla's Axe": ("Drysvayla%27s_Axe", 10, "Great Axes", 683312, "+5 Enhancement Bonus", 5),
    "Epic Riftmaker": ("Epic_Riftmaker", 28, "Great Axes", 630321, "+12 Enhancement Bonus", 12),
    "Great Axe of the Chained Soldier (historic)": ("Great_Axe_of_the_Chained_Soldier_(historic)", 12,
                                                    "Great Axes", 742886, "+5 Enhancement Bonus", 5),
    "Legendary Drysvayla's Axe": ("Legendary_Drysvayla%27s_Axe", 34, "Great Axes", 683313, "+15 Enhancement Bonus", 15),
    "Divinity, the Morninglord's Goal": ("Divinity,_the_Morninglord%27s_Goal", 28, "Bastard Swords",
                                         654106, "+15 Enhancement Bonus", 15),
    "Sanctity, the Morninglord's Keep": ("Sanctity,_the_Morninglord%27s_Keep", 28, "Great Swords",
                                         654045, "+15 Enhancement Bonus", 15),
}


def individual_first_grant(item, receipt):
    name = item["name"]
    if name not in ITEM_FIRST_GRANTS:
        raise ValueError(f"{name}: missing individual enhancement evidence")
    suffix, ml, category, rev, line, damage = ITEM_FIRST_GRANTS[name]
    identity = ["/page/Item:" + suffix, ml, category, "Weapon"]
    for key, value in zip(("url", "ml", "type", "slot"), identity):
        if key in item and item[key] != value:
            raise ValueError(f"{name}: individual enhancement identity changed")
    # Only these two revisions have a qualified reading, for the later
    # Paladin-only Coruscating and Metalline effects.
    unread = ["<qualified>"] if rev in (654106, 654045) else []
    grants = receipt.get("affixes", [])
    stat = "Enhancement Bonus (Weapon)"
    if (receipt.get("revid") != rev or receipt.get("unread", []) != unread
            or line != f"+{damage} Enhancement Bonus" or not grants
            or grants[0] != [stat, "Enhancement", damage]
            or sum(g[0] == stat for g in grants) != 1):
        raise ValueError(f"{name}: first grant disagrees with independent item or damage reading")
    tail = item["affixes"]
    if any(a["name"] == stat for a in tail):
        raise ValueError(f"{name}: duplicate enhancement owner")
    payload = [identity, rev, line, damage, unread, signature(name, receipt), len(tail)]
    digest = hashlib.sha256(json.dumps(payload, separators=(",", ":")).encode()).hexdigest()
    return "partial:item:first:" + digest, [dict(name=stat, type="Enhancement", value=f"+{damage}"), *tail]


CATEGORY_ENHANCEMENTS = {
    "Light armor": 412487, "Medium armor": 412492, "Heavy armor": 535846,
    "Docents": 412496, "Daggers": 671053,
    "Short Swords": 706056, "Tower shields": 326878, "Quarterstaffs": 671052,
    "Long Swords": 671061, "Mauls": 670924, "Large shields": 326875, "Clubs": 671051,
    "Cloth armor": 512261, "Scimitars": 671063, "Long Bows": 671066,
    "Handwraps": 670930, "Great Clubs": 670925,
    "Dwarven War Axes": 671067, "Kamas": 670928, "Small shields": 326877,
    "Falchions": 671064, "Bucklers": 326874,
    "Great Swords": 671062, "Great Crossbows": 670931, "Light Hammers": 670922, "Throwing Daggers": 670936,
    "Morningstars": 671055, "Bastard Swords": 670917, "Rapiers": 670919, "Darts": 671069,
}


# Printed syntax and bonus types on the thirteen ML27 category rows.
_CELESTIAL_LINES = {
    "Fortification +141%": ("Fortification", "Enhancement", 141),
    "Distant Diversion +22%": ("Distant Diversion", "Enhancement", 22),
    "Diversion +20%": ("Diversion", "Enhancement", 20),
    "Speed XV": ("Speed", "Enhancement", 15),
    "Quality Deadly +3": ("Deadly", "Quality", 3),
    "Dodge +13%": ("Dodge", "Enhancement", 13),
    "Quality Potency +23": ("Potency", "Quality", 23),
    "Doublestrike 14%": ("Doublestrike", "Enhancement", 14),
    "Quality Doublestrike 3%": ("Doublestrike", "Quality", 3),
    "Quality Reflex Save +3": ("Reflex Save", "Quality", 3),
    "Sheltering +33": ("Sheltering", "Enhancement", 33),
    "Parrying +6": ("Parrying", "Insight", 6),
}


def celestial_tail(lines, grants, tail):
    """Zip printed lines to typed grants, retaining the raw Blurry occurrence."""
    if (lines[0] != "+14 Enhancement Bonus" or lines.count("Blurry") != 1
            or len(grants) < len(lines) or not tail or tail[0].get("name") != "Blurry"):
        raise ValueError("incomplete Celestial category or residual receipt")
    result = []
    owned = set()
    for position, line in enumerate(lines[1:], 1):
        expected = _CELESTIAL_LINES.get(line)
        if line == "Blurry" and grants[position] == ["Blurry", "Bool", 1]:
            result.append(tail[0])
            continue
        if (expected is None or tuple(grants[position]) != expected or expected[0] in owned
                or sum(g[0] == expected[0] for g in grants) != 1):
            raise ValueError("Celestial literal occurrence and typed grant disagree")
        stat, bonus, value = expected
        owned.add(stat)
        result.append(dict(name=stat, type=bonus, value=fmt(stat, value, bonus)))
    if any(a.get("name") in owned for a in tail):
        raise ValueError("duplicate Celestial numeric ownership")
    return result + tail[1:]


def category_first_enhancement(item, receipt, row):
    """Resolve the sole first-line enhancement in a verified rendered category row."""
    name = item["name"]
    if not row or row["item"] != name or CATEGORY_ENHANCEMENTS.get(row["category"]) != int(row["category_revision"]):
        raise ValueError(f"{name}: invalid category enhancement receipt")
    if row["category"] in ("Large shields", "Tower shields", "Small shields", "Bucklers"):
        slot = "Offhand"
    elif row["category"] in ("Light armor", "Medium armor", "Heavy armor", "Cloth armor", "Docents"):
        slot = "Armor"
    else:
        slot = "Weapon"
    identity = (row["path"], int(row["ml"]), row["category"], slot)
    for field, expected in zip(("url", "ml", "type", "slot"), identity):
        if field in item and item[field] != expected:
            raise ValueError(f"{name}: category enhancement identity mismatch")
    match = re.fullmatch(r"\+([1-9]\d*) Enhancement Bonus", row["line"])
    stat = "Enhancement Bonus (Weapon)" if slot == "Weapon" else "Enhancement Bonus (Armor)"
    grants = receipt.get("affixes", [])
    if (not match or receipt.get("unread") or receipt.get("revid") != int(row["item_revision"])
            or not grants or grants[0] != [stat, "Enhancement", int(match[1])]
            or sum(g[0] == stat for g in grants) != 1 or any(g[1] == "Implement" for g in grants)):
        raise ValueError(f"{name}: typed first grant disagrees with category enhancement")
    tail = item.get("affixes")
    if not isinstance(tail, list) or any(not isinstance(a, dict) or a.get("name") == stat for a in tail):
        raise ValueError(f"{name}: invalid or overlapping partial affix tail")
    payload = [row, signature(name, receipt), [0, 0], len(tail)]
    path = SHARD.with_name("celestial_category_lines.csv")
    celestial = _printed_effects(path, path.stat().st_mtime_ns).get(name)
    if celestial:
        lines = celestial["lines"].split("|")
        if row["ml"] != "27" or lines[0] != row["line"]:
            raise ValueError(f"{name}: invalid Celestial identity or enhancement")
        # These individual pages corroborate the Blurry occurrence and the following
        # Deathblock IX, represented by two existing export entries.
        individual = {
            633989: ("Angelic Grace", "Bool", 1), 633990: ("Angelic Grace", "Bool", 1),
            633847: None, 631721: None, 631722: None, 634470: None, 634471: None,
            689822: ("Spell Focus Mastery", "Insight", 2),
            694882: ("Spell Focus Mastery", "Quality", 2),
            628772: ("Angelic Grace", "Bool", 1), 687029: ("Angelic Grace", "Bool", 1),
            647833: ("Angelic Grace", "Bool", 1), 633848: ("Angelic Grace", "Bool", 1),
        }
        revision = receipt["revid"]
        if revision in individual:
            deathblock = [dict(name="Negative Energy Absorption", type="Enhancement", value="27"),
                          dict(name="Deathblock", type="Bool", value=1)]
            if tail != deathblock:
                raise ValueError(f"{name}: changed Deathblock IX components")
            tail = [dict(name="Blurry", type="Bool", value=1), *tail]
            after = individual[revision]
            if after:
                effect, bonus, value = after
                if grants[len(lines):] != [[effect, bonus, value]]:
                    raise ValueError(f"{name}: changed grant after Deathblock IX")
                tail.append(dict(name=effect, type=bonus, value=fmt(effect, value, bonus)))
            payload.append(["Blurry", "Deathblock IX", after])
        tail = celestial_tail(lines, grants, tail)
        payload.append(lines)
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    grant = dict(name=stat, type="Enhancement", value=fmt(stat, int(match[1]), "Enhancement"))
    return "partial:category:0:0:" + digest, [grant, *tail]


@lru_cache(maxsize=1)
def _category_rows(path, timestamp):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    hosts = {row["item"]: row for row in rows}
    if len(hosts) != len(rows) or len({row["path"] for row in rows}) != len(rows):
        raise ValueError("duplicate first enhancement receipt")
    return hosts


def category_enhancement_hosts():
    path = SHARD.with_name("category_first_enhancements.csv")
    return _category_rows(path, path.stat().st_mtime_ns)


# Individual footwear tooltips print movement and attack magnitudes separately.
# Bind the legacy movement-valued carrier to the independent three-channel receipt.
_ITEM_SPEED = {
    628877: (21, 8), 631910: (30, 15), 699667: (22, 9), 699150: (30, 15),
    631196: (21, 8), 630145: (30, 15), 632353: (30, 15), 707450: (21, 8),
    635049: (28, 13), 632980: (30, 15),
    631375: (28, 13), 632436: (30, 15), 720046: (30, 15), 685405: (30, 15), 628786: (30, 15),
}


def _item_speed(row):
    movement, attack = _ITEM_SPEED[row["item_revision"]]
    with SHARD.with_name("speed_enchantment.json").open() as stream:
        receipt = json.load(stream)["harvested"].get("Item:" + row["name"], {})
    domain = {628877: ("Back items", "Cloak"), 631910: ("Back items", "Cloak"), 631375: ("Head items", "Helm"), 632436: ("Head items", "Helm"),
              720046: ("Trinket items", "Trinket"), 685405: ("Waist items", "Belt"),
              628786: ("Wrist items", "Bracers")}.get(row["item_revision"], ("Feet items", "Boots"))
    if ((row["type"], row["slot"]) != domain or receipt.get("provenance") != "stated"
            or receipt.get("raw") != "{{Speed|" + str(movement) + "}}"
            or receipt.get("value") != {"movement": movement, "melee": attack, "ranged": attack}):
        raise ValueError(f"{row['name']}: changed movement or attack speed")
    return f"Speed +{movement}%", ["Speed", "Enhancement", movement]


def printed_numeric_matches(line, grant):
    """Compare the complete literal, including units, to the independently typed item grant."""
    stat, bonus, value = grant
    if type(value) is not int or bonus == "Bool":
        return False
    if (stat, bonus) in (("Fortification", "Quality"), ("Healing Lore", "Quality")):
        return line == f"Quality {stat} +{value}%"
    if (stat, bonus) == ("Orb Bonus", "Orb"):
        return line == f"+{value} Orb Bonus"
    if stat == "Healing Amplification" and bonus in ("Equipment", "Competence"):
        qualifier = "Equipped" if bonus == "Equipment" else "Competence"
        return line == f"{qualifier} Healing Amplification +{value}"
    if (stat, bonus) == ("Mystic Diversion", "Insight"):
        return line == f"Insightful Mystic Diversion +{value}%"
    if (stat, bonus) == ("Linguistics", "Untyped"):
        return line == f"Linguistics {value}%"
    if (stat, bonus) == ("Doublestrike", "Insight"):
        return line == f"Insightful Doublestrike {value}%"
    if (stat, bonus, value) == ("Wizardry", "Enhancement", 6) and line == "Wizardry VI":
        return True
    if (stat, bonus, value) == ("Spell Focus", "Equipment", 1) and line == "Spell Focus I":
        return True
    if (stat, bonus) == ("Fortification", "Enhancement"):
        return line == f"Fortification +{value}%"
    if (stat, bonus) == ("Armor Class", "Natural"):
        return line == f"Natural Armor +{value}"
    if bonus == "Equipment" and stat in ("Cold Lore", "Negative Lore"):
        label = {"Cold Lore": "Ice Lore", "Negative Lore": "Void Lore"}[stat]
        return line == f"{label} +{value}%"
    if bonus == "Equipment" and stat in (
        "Sonic Lore", "Fire Lore", "Healing Lore", "Acid Lore", "Void Lore", "Ice Lore",
        "Radiance Lore", "Kinetic Lore", "Repair Lore", "Lightning Lore", "Blighted Lore", "Moonlit Haunt Lore", "Dark Restoration Lore",
    ):
        return line == f"{stat} +{value}%"
    if (stat, bonus) == ("Sonic Spell Power", "Insight"):
        return line == f"Insightful Resonance +{value}"
    if (stat, bonus, value) == ("Spell Lore", "Equipment", 8) and line == "Spell Lore VIII":
        return True
    if (stat, bonus) == ("Sonic Spell Power", "Equipment"):
        return line == f"Resonance +{value}"
    if (stat, bonus) == ("Elemental Resistance", "Competence"):
        return line == f"Competence Elemental Resistance - {value}"
    if (stat, bonus) == ("Armor Class", "Deflection"):
        return line == f"Protection +{value}"
    prefix = {"Insight": "Insightful ", "Quality": "Quality ", "Exceptional": "Exceptional "}.get(bonus, "")
    if stat == "Parrying":
        prefix = ""
    label = {"Acid Spell Power": "Corrosion", "Cold Spell Power": "Glaciation",
             "Positive Spell Power": "Devotion", "Negative Spell Power": "Nullification",
             "Electric Spell Power": "Magnetism", "Fire Spell Power": "Combustion",
             "Force Spell Power": "Impulse"}.get(stat, stat)
    if stat in ("Wizardry", "Evocation Focus", "Enchantment Focus", "Spell Penetration"):
        rank = {2: "II", 3: "III", 5: "V", 10: "X"}.get(value)
        if rank and line == f"{prefix}{label} {rank}":
            return True
    unit = "%" if stat in ("Cold Absorption", "Electric Absorption", "Fire Absorption", "Sonic Absorption") else ""
    return line == f"{prefix}{label} +{value}{unit}"


def ordered_numeric_hosts():
    path = SHARD.with_name("ordered_numeric_category_rows.json")
    return _records(path, path.stat().st_mtime_ns)


@lru_cache(maxsize=2)
def _rune_rows(path, timestamp, key):
    with path.open(newline="") as stream:
        records = list(csv.DictReader(stream))
    indexed = {record[key]: record for record in records}
    if len(indexed) != len(records):
        raise ValueError(f"Duplicate rune-arm host in {path.name}")
    return indexed


def _verify_rune_fields(row, observed):
    def evidence(filename, key):
        path = SHARD.with_name(filename)
        return _rune_rows(path, path.stat().st_mtime_ns, key).get(row["url"])

    tier = evidence("rune_arm_charge_tiers.csv", "path")
    fixed = evidence("fixed_rune_arm_grants.csv", "item_path")
    if not tier or not fixed:
        raise ValueError("Missing structural rune-arm receipt")
    ranks = {"1": "I", "2": "II", "3": "III", "4": "IV", "5": "V"}
    if (fixed["catalog_name"] != row["name"] or fixed["slot"] != row["slot"]
            or row["slot"] != "Offhand" or row["ml"] != int(fixed["ml"])
            or row["ml"] != int(tier["minimum_level"]) or row["item_revision"] != int(fixed["item_revision"])
            or [tier["legacy_affix_index"], fixed["imbue_position"], fixed["blast_position"]] != ["0", "0", "1"]
            or tier["maximum_charge_tier"] not in ranks):
        raise ValueError("Changed rune-arm structural identity or placement")
    prefix = [["Maximum Charge Tier", ranks[tier["maximum_charge_tier"]]],
              ["Rune Arm Imbue", fixed["imbue"]], fixed["blast"]]
    if observed != prefix:
        raise ValueError("Changed printed rune-arm tier, imbue or shot")


def _verify_rune_coordinates(row):
    _verify_rune_fields(row, row["lines"][:3])
    printed = row.get("printed_positions")
    expected = [3 + i for i in row["positions"]]
    if row["item_revision"] in (664488, 664492, 629170) and 2 in row["positions"]:
        if row["positions"] != [0, 1, 2]:
            raise ValueError("Changed Corruption of Nature coordinates")
        expected = [3, 4, 6]
    if (not isinstance(printed, list) or any(type(i) is not int for i in printed)
            or printed != expected):
        raise ValueError("Changed printed or exported rune-arm coordinate")
    return printed


# Exact legacy spellings. Electric Resistance 697608 and Inherent bonus
# 619637 document the U14 conversion. Parrying 682746 documents rank VIII.
def _legacy_category_grant(row, source, position, grant):
    identity = tuple(row[key] for key in (
        "name", "url", "ml", "type", "slot", "category_revision", "item_revision"))
    occurrence = (identity, source, position, row["lines"][source], tuple(grant))
    return occurrence in (
        (("St. Mu'Ray's Fire", "/page/Item:St._Mu%27Ray%27s_Fire", 24,
          "Rune Arms", "Offhand", 622595, 699676), 4, 1,
         "Inherent Electric Resistance - 10", ("Electric Resistance", "Insight", 10)),
        (("The Unspeakable Maw", "/page/Item:The_Unspeakable_Maw", 35,
          "Rune Arms", "Offhand", 622595, 714122), 4, 1,
         "Insightful Spell Lore II", ("Spell Lore", "Insight", 2)),
        (("Bracers of the Sun Soul", "/page/Item:Bracers_of_the_Sun_Soul", 20,
          "Wrist items", "Bracers", 206369, 628741), 2, 2,
         "Parrying VIII", ("Parrying", "Insight", 8)),
    )


def _verify_inserted_effect_coordinates(row, grants):
    ml = row["ml"]
    shield = row["type"] == "Large shields"
    if shield and ml in (15, 16, 17, 22, 23, 24):
        name = f"Wall of Wood (level {ml})"
        slot = "Offhand"
        bash = f"Shield Bashing +{10 if ml < 20 else 20}%"
        filename = "shield_bashing.csv"
        expected = dict(position="2", printed_label=bash, tooltip_type="Enhancement",
                        revision=str(row["category_revision"]))
        anchor, literal = 2, bash
        exported, printed = [0, 1, 2, 3, 4], [0, 1, 3, 4, 5]
        amp = "Exceptional" if ml in (15, 16) else "Equipment" if ml in (17, 22) else "Competence"
        channels = [("Universal Spell Power", "Implement"), ("Enhancement Bonus (Armor)", "Enhancement"),
                    ("Armor Class", "Natural"), ("Healing Amplification", amp),
                    ("Positive Spell Power", "Equipment")]
    elif row["type"] in ("Docents", "Cloth armor") and ml in (28, 32, 36):
        kind = "Docent" if row["type"] == "Docents" else "Robe"
        name = f"{'Epic' if ml == 28 else 'Legendary'} {kind} of Shadow (level {ml})"
        slot = "Armor"
        filename = "fixed_activated_effects.csv"
        expected = dict(effect="Nightshield clicky", printed="Nightshield", position="0",
                        uses_per_day="5", copies="1", bonus_type="Bool", slot=slot,
                        item_revision=str(row["item_revision"]))
        anchor, literal = 0, "Nightshield — 5 Charges"
        exported, printed = [0, 1], [1, 2]
        channels = [("Negative Spell Power", "Equipment"), ("Negative Lore", "Equipment")]
        if row["item_revision"] in (722758, 722759, 722760):
            exported.append(2)
            printed.append(4)
            channels.append(("Necromancy Focus", "Equipment"))
    elif ml == 27 and row["type"] in ("Heavy armor", "Medium armor"):
        name = "Epic Death's Rampart" if row["type"] == "Heavy armor" else "Epic Chain of Conviction"
        slot = "Armor"
        filename = "fixed_activated_effects.csv"
        expected = dict(effect="Nightshield clicky", printed="Nightshield", position="0",
                        uses_per_day="1", copies="1", bonus_type="Bool", slot=slot,
                        item_revision=str(row["item_revision"]))
        anchor, literal = 0, "Nightshield — 1 Charges"
        exported, printed = [0, 1, 4, 5], [1, 2, 5, 6]
        channels = [("Enhancement Bonus (Armor)", "Enhancement"), ("Spell Save", "Insight"),
                    ("Will Save", "Insight"), ("Fortitude Save", "Insight")]
    else:
        raise ValueError("Unsupported inserted effect coordinates")
    if (row["name"] != name or row["url"] != "/page/Item:" + name.replace(" ", "_").replace("'", "%27")
            or row["slot"] != slot or row["positions"] != exported
            or row["printed_positions"] != printed or len(grants) <= exported[-1]
            or len(row["lines"]) <= printed[-1] or row["lines"][anchor] != literal
            or row["lines"].count(literal) != 1
            or [tuple(grants[i][:2]) for i in exported] != channels):
        raise ValueError(f"{name}: inserted effect identity, channel or coordinates changed")
    with SHARD.with_name(filename).open(newline="") as stream:
        matches = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
    expected.update(catalog_name=name, category=row["type"], ml=str(ml))
    if len(matches) != 1 or any(matches[0][k] != v for k, v in expected.items()):
        raise ValueError(f"{name}: missing or conflicting inserted effect receipt")
    return printed


# Item revisions whose printed first two weapon lines were independently read
# alongside the complete Quarterstaffs category at revision 671052.
_STAFF_PREFIX_GRANTS = {
    627676: (3, 1), 741975: (18, 6), 628289: (15, 5), 688274: (29, 15),
    689887: (15, 5), 688276: (29, 15), 689891: (15, 5), 688278: (29, 15),
    722304: (9, 3), 722378: (29, 15), 654939: (29, 15), 633965: (2, 2),
    630275: (23, 6), 631529: (18, 6), 691215: (12, 5), 690660: (8, 3),
    690661: (28, 14), 699660: (11, 5), 700285: (35, 16), 645956: (30, 15),
    679486: (12, 4), 635010: (15, 5), 690675: (28, 15), 693665: (18, 6),
    691457: (29, 15), 691458: (29, 15), 690680: (29, 15), 635634: (21, 7),
}


_RELIQUARY_HEROIC = (629387, 629388, 629389, 629390, 629394, 629397, 629398, 629410, 629420, 629427)
_RELIQUARY_LEGENDARY = (632055, 632056, 632057, 632058, 632062, 632065, 632066, 632078, 632087, 632094)
_CLUB_PREFIX_GRANTS = {
    **dict.fromkeys(_RELIQUARY_HEROIC, (18, 5)), **dict.fromkeys(_RELIQUARY_LEGENDARY, (32, 15)),
    708893: (25, 8), 634493: (12, 5), 703490: (11, 5), 703495: (35, 16),
    633869: (18, 6), 629663: (21, 7), 714124: (35, 16), 633431: (32, 15),
    701975: (11, 5), 701999: (35, 16), 654048: (28, 15), 714344: (35, 16), 665376: (34, 15),
}


_DAGGER_PREFIX_GRANTS = {
    671180: (20, 6), 671230: (30, 15), 718922: (20, 6), 718927: (24, 7),
    716980: (28, 12), 718274: (32, 15), 716978: (36, 15),
}


def _casting_weapon_prefix(row):
    table = {"Quarterstaffs": _STAFF_PREFIX_GRANTS, "Clubs": _CLUB_PREFIX_GRANTS, "Daggers": _DAGGER_PREFIX_GRANTS}.get(row["type"], {})
    pair = table.get(row["item_revision"])
    if not pair or row["slot"] != "Weapon":
        return {}
    implement, enhancement = pair
    return {f"Spellcasting Implement +{implement}": ["Universal Spell Power", "Implement", implement],
            f"+{enhancement} Enhancement Bonus": ["Enhancement Bonus (Weapon)", "Enhancement", enhancement]}


def ordered_numeric_carrier(item, receipt, row):
    name = item["name"]
    revisions = {**CATEGORY_ENHANCEMENTS, "Finger items": 650636, "Back items": 206371, "Rune Arms": 622595, "Neck items": 206376, "Wrist items": 206369,
                 "Orbs": 383631, "Hand items": 206372, "Trinket items": 353097, "Head items": 206374,
                 "Waist items": 206367, "Feet items": 206368, "Eye items": 206373}
    if not row or row["name"] != name or revisions.get(row["type"]) != row["category_revision"]:
        raise ValueError(f"{name}: missing numeric category receipt")
    if row["type"] == "Finger items":
        no_requirement = (row["url"], row["ml"]) == ("/page/Item:Ring_of_Alertness", 1)
        if row.get("printed_ml") != ("None" if no_requirement else str(row["ml"])):
            raise ValueError(f"{name}: missing or changed printed level")
    for field in ("url", "ml", "type", "slot"):
        if field in item and item[field] != row[field]:
            raise ValueError(f"{name}: numeric category identity mismatch")
    if receipt.get("unread") or receipt.get("revid") != row["item_revision"]:
        raise ValueError(f"{name}: invalid numeric item revision")
    positions = row["positions"]
    lines = row["lines"]
    grants = receipt["affixes"]
    tail = item["affixes"]
    if not positions or positions != sorted(set(positions)) or not isinstance(tail, list):
        raise ValueError(f"{name}: invalid numeric positions")
    first = category_enhancement_hosts().get(name)
    offset = int(first is not None)
    output = list(tail)
    printed = _verify_rune_coordinates(row) if row["type"] == "Rune Arms" else positions
    if row["type"] != "Rune Arms" and "printed_positions" in row:
        printed = _verify_inserted_effect_coordinates(row, grants)
    # These printed occurrences remain in the export but have no typed grant.
    # Later grants therefore move by one on both the printed and export axes.
    staff_gap = {
        689891: (6, "Arcane Augmentation IX", "Arcane Augmentation", "Untyped", "9"),
        688278: (6, "Arcane Augmentation IX", "Arcane Augmentation", "Untyped", "9"),
        690660: (6, "Elemental Resonance +70", "Elemental Resonance", "Equipment", "70"),
        690661: (6, "Elemental Resonance +142", "Elemental Resonance", "Equipment", "142"),
        693665: (5, "Lesser Arcane Augmentation IX", "Lesser Arcane Augmentation", "Untyped", "9"),
        635634: (6, "Arcane Augmentation IX", "Arcane Augmentation", "Untyped", "9"),
    }.get(row["item_revision"])
    if row["item_revision"] in (628144, 628652, 630877, 631097):
        if (row["type"] != "Trinket items" or row["ml"] != 27 or row["slot"] != "Trinket"
                or positions != [0, 1, 2] or lines[1:2] != ["Efficient Metamagic - Intensify II"]
                or tail[:1] != [dict(name="Efficient Metamagic - Intensify", type="Enhancement", value="2")]
                or any(g[0] == "Efficient Metamagic - Intensify" for g in grants)):
            raise ValueError(f"{name}: changed Intensify occurrence")
    castigators = {
        631347: ("Hallowed Castigators", 15, 94, 14, 10, 1, "I", "Flamecleansed Fury"),
        632423: ("Legendary Hallowed Castigators", 29, 142, 21, 17, 2, "II", "Legendary Flamecleansed Fury"),
    }.get(row["item_revision"])
    if castigators:
        host, ml, devotion, lore, sheltering, discount, numeral, set_name = castigators
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"], row.get("printed_ml")) !=
                    ("Wrist items", "Bracers", ml, str(ml))
                or first is not None or tail or positions != [0, 1, 2] or printed != positions
                or lines != [f"Devotion +{devotion}", f"Healing Lore +{lore}%",
                             f"Insightful Sheltering +{sheltering}",
                             f"Efficient Metamagic - Empower Healing {numeral}", "Green Augment Slot", set_name]
                or grants != [["Positive Spell Power", "Equipment", devotion], ["Healing Lore", "Equipment", lore],
                              ["Sheltering", "Insight", sheltering]]
                or row.get("metamagic_receipt") != {"position": 3, "discount_sp": discount, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Hallowed Castigators Empower Healing source or ownership")
        # Enhancement is the existing internal representation, not a type stated by the tooltip.
        output = [dict(name="Efficient Metamagic - Empower Healing", type="Enhancement", value=str(discount))]
    letter_opener = {
        671180: ("Epic", 20, 6, 4, 111),
        671230: ("Legendary", 30, 15, 6, 146),
    }.get(row["item_revision"])
    if letter_opener:
        tier, ml, enhancement, blast, power = letter_opener
        host = f"{tier} Bejeweled Letter Opener"
        label = "Efficient Metamagic - Empower Healing II"
        set_and_socket = ["Red Augment Slot", f"{tier} Oasis of Morality"]
        if tier == "Legendary":
            set_and_socket.reverse()
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"], row.get("printed_ml")) !=
                    ("Daggers", "Weapon", ml, str(ml))
                or first is not None or tail or positions != list(range(6)) or printed != positions
                or lines != [f"Spellcasting Implement +{ml}", f"+{enhancement} Enhancement Bonus", "Keen",
                             f"Sonic Blast {blast}", f"Devotion +{power}", f"Resonance +{power}", label, *set_and_socket]
                or grants != [["Universal Spell Power", "Implement", ml],
                              ["Enhancement Bonus (Weapon)", "Enhancement", enhancement], ["Keen", "Bool", 1],
                              ["Sonic Blast", "Bool", 1], ["Positive Spell Power", "Equipment", power],
                              ["Sonic Spell Power", "Equipment", power]]
                or row.get("metamagic_receipt") != {"position": 6, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Bejeweled Empower Healing source or ownership")
        # Enhancement is the existing internal representation, not a type stated by the tooltip.
        output = [dict(name="Efficient Metamagic - Empower Healing", type="Enhancement", value="2")]
    lorrik = row["item_revision"] in (633293, 632564)
    if lorrik:
        heroic = row["item_revision"] == 633293
        host, ml = ("Lorrik's Necklace", 13) if heroic else ("Legendary Lorik's Necklace", 29)
        label = "Efficient Metamagic - Empower Healing II"
        prefix = ["Wisdom +6", "Wizardry VI"] if heroic else ["Insightful Wisdom +6", "Wizardry +283"]
        remainder = (["Lorikk's Champion"] if heroic else
                     ["Exceptional Healing Amplification +14", "Blue Augment Slot", "Green Augment Slot", "Legacy of Lorikk"])
        original = ([["Wisdom", "Enhancement", 6], ["Wizardry", "Enhancement", 6]] if heroic else
                    [["Wisdom", "Insight", 6], ["Wizardry", "Enhancement", 283], ["Healing Amplification", "Exceptional", 14]])
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_").replace("'", "%27")
                or (row["type"], row["slot"], row["ml"], row.get("printed_ml")) !=
                    ("Neck items", "Necklace", ml, str(ml))
                or first is not None or tail or positions != list(range(len(original))) or printed != positions
                or lines != [*prefix, label, *remainder] or grants != original
                or row.get("metamagic_receipt") != {"position": 2, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Lorrik Empower Healing source or ownership")
        # Preserve the existing internal rank representation; the tooltip does not state a bonus type.
        output = [dict(name="Efficient Metamagic - Empower Healing", type="Enhancement", value="2")]
    prototype_sources = {
        690547: ("Prototype I: Siren Test", 18, "Sonic", "IV", "Sonic Blast", "Resonance", "Sonic Lore", 52, 15, 5),
        690527: ("Legendary Prototype I: Siren Test", 32, "Sonic", "VI", "Sonic Blast", "Resonance", "Sonic Lore", 76, 22, 10),
        690548: ("Prototype II: Cooling Mechanism", 18, "Cold", "IV", "Cold Bolts", "Glaciation", "Ice Lore", 52, 15, 5),
        690529: ("Legendary Prototype II: Cooling Mechanism", 32, "Cold", "VI", "Cold Bolts", "Glaciation", "Ice Lore", 76, 22, 10),
        690549: ("Prototype III: Propulsion Module", 18, "Fire", "IV", "Exploding Fire Shot", "Combustion", "Fire Lore", 52, 15, 5),
        690530: ("Legendary Prototype III: Propulsion Module", 32, "Fire", "VI", "Exploding Fire Shot", "Combustion", "Fire Lore", 76, 22, 10),
        690550: ("Prototype IV: Discharge System", 18, "Electrical", "IV", "Electrical Blast", "Magnetism", "Lightning Lore", 52, 15, 5),
        690531: ("Legendary Prototype IV: Discharge System", 32, "Electrical", "VI", "Electrical Blast", "Magnetism", "Lightning Lore", 76, 22, 10),
        690551: ("Prototype V: Byproduct Disposal", 18, "Acid", "IV", "Acid Shot", "Corrosion", "Acid Lore", 52, 15, 5),
        690532: ("Legendary Prototype V: Byproduct Disposal", 32, "Acid", "VI", "Acid Shot", "Corrosion", "Acid Lore", 76, 22, 10),
        690552: ("Prototype VI: Impact Redistributor", 18, "Force", "IV", "Force Shot", "Impulse", "Kinetic Lore", 52, 15, 5),
        690533: ("Legendary Prototype VI: Impact Redistributor", 32, "Force", "VI", "Force Shot", "Impulse", "Kinetic Lore", 76, 22, 10),
        690553: ("Prototype VII: Flash Transferal", 18, "Light", "IV", "Light Spirals", "Radiance", "Radiance Lore", 52, 15, 5),
        690534: ("Legendary Prototype VII: Flash Transferal", 32, "Light", "VI", "Light Spirals", "Radiance", "Radiance Lore", 76, 22, 10),
    }
    if row["item_revision"] in prototype_sources:
        host, ml, element, roman, shot, power_label, lore_label, power, lore, focus = prototype_sources[row["item_revision"]]
        # The two Discharge receipts already use Electric Spell Power and Lightning Lore.
        discharge = row["item_revision"] in (690550, 690531)
        typed_power = ("Electric Spell Power" if discharge else "Radiance"
                       if row["item_revision"] in (690553, 690534) else f"{element} Spell Power")
        typed_lore = ("Lightning Lore" if discharge else "Kinetic Lore"
                      if row["item_revision"] in (690552, 690533) else "Radiance Lore"
                      if row["item_revision"] in (690553, 690534) else f"{element} Lore")
        label = "Efficient Metamagic - Empower II"
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Rune Arms", "Offhand", ml)
                or tail or first is not None or positions != [0, 1, 2] or printed != [3, 4, 5]
                or lines != [["Maximum Charge Tier", "V"], ["Rune Arm Imbue", f"{element} {roman}"],
                             shot, f"Insightful {power_label} +{power}", f"{lore_label} +{lore}%",
                             f"Rune Arm Focus +{focus}", label]
                or grants != [[typed_power, "Insight", power], [typed_lore, "Equipment", lore],
                              ["Rune Arm Focus", "Equipment", focus]]
                or row.get("metamagic_receipt") != {
                    "rendered_position": 5, "normalized_position": 6, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed {host.split(": ")[-1]} Empower source or ownership")
        # Structural rune-arm effects keep their independent owners; compatibility bucket only.
        output = [dict(name="Efficient Metamagic - Empower", type="Enhancement", value="2")]
    if row["item_revision"] == 632761:
        label = "Efficient Metamagic - Empower II"
        if (name != "Legendary Ring of Thelis" or row["url"] != "/page/Item:Legendary_Ring_of_Thelis"
                or (row["type"], row["slot"], row["ml"], row.get("printed_ml")) != ("Finger items", "Ring", 29, "29")
                or tail or first is not None or positions != [0, 1] or printed != positions
                or lines != ["Wizardry +283", "Spell Resistance +40", label, "Magical Efficiency 10%"]
                or grants != [["Wizardry", "Enhancement", 283], ["Spell Resistance", "Enhancement", 40]]
                or row.get("metamagic_receipt") != {"position": 2, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Legendary Thelis Empower source or ownership")
        # Magical Efficiency keeps its separate fixed-equipment owner at position 3.
        output = [dict(name="Efficient Metamagic - Empower", type="Enhancement", value="2")]
    storm = {642566: ("Storm Signet", 3, 12, 11, 15, 1, "I"),
             642564: ("Legendary Storm Signet", 33, 38, 56, 37, 2, "II")}.get(row["item_revision"])
    if storm:
        host, ml, magnetism, resistance, absorption, rank, numeral = storm
        label = f"Efficient Metamagic - Maximize {numeral}"
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"], row["printed_ml"]) != ("Finger items", "Ring", ml, str(ml))
                or tail or first is not None or positions != [0, 1, 2] or printed != positions
                or lines != [f"Quality Magnetism +{magnetism}", f"Electric Resistance +{resistance}",
                             f"Electric Absorption +{absorption}%", label]
                or grants != [["Electric Spell Power", "Quality", magnetism], ["Electric Resistance", "Enhancement", resistance],
                              ["Electric Absorption", "Enhancement", absorption]]
                or row.get("metamagic_receipt") != {"position": 3, "rank": rank, "rules_revision": 741329,
                                                   "discount_sp": 2 * rank, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Storm Signet Maximize source or ownership")
        # Keep the rank in the legacy compatibility format; #1192 applies the discount once.
        output = [dict(name="Efficient Metamagic - Maximize", type="Enhancement", value=str(rank))]
    twisting = {648909: (18, 3, 5, 17), 648911: (23, 4, 6, 17),
                648910: (24, 4, 7, 17), 648913: (25, 5, 7, 20)}.get(row["item_revision"])
    if twisting:
        ml, seeker, resistance, skills = twisting
        label = f"Exceptional Seeker +{seeker}"
        host = f"Bracers of Twisting Shade (level {ml})"
        # #697: the engraved label is not the applied type described in the exact tooltip.
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"], row["printed_ml"]) != ("Wrist items", "Bracers", ml, str(ml))
                or tail or first is not None or positions != [0, 1, 2, 3, 4] or printed != positions
                or lines != ["Blurry", f"Disable Device +{skills}", f"Search +{skills}", label, f"Resistance +{resistance}"]
                or grants != [["Blurry", "Bool", 1], ["Disable Device", "Competence", skills], ["Search", "Competence", skills],
                              ["Seeker", "Insight", seeker], ["Resistance", "Resistance", resistance]]
                or row.get("seeker_tooltip_receipt") != {"position": 3, "printed": label, "stated_bonus_type": "Insight",
                                                       "confirmation": seeker, "critical_damage_before_multipliers": seeker}):
            raise ValueError(f"{name}: changed Twisting Shade Seeker tooltip or ownership")
    for i, source in zip(positions, printed, strict=True):
        export_index = i - offset
        if lorrik and i >= 2:
            source += 1
            export_index += 1
        if row["item_revision"] in (628144, 628652, 630877, 631097) and i >= 1:
            source += 1
            export_index += 1
        reliquary_taint = row["item_revision"] in _RELIQUARY_LEGENDARY and i == 4
        if reliquary_taint:
            effect = "Legendary Vile Grip of the Hidden Hand"
            with SHARD.with_name("vile_grip.csv").open(newline="") as stream:
                anchors = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            fields = ("category", "ml", "effect", "catalog_name", "position", "copies", "item_revision")
            expected = ["Clubs", "32", effect, name, "5", "1", str(row["item_revision"])]
            maximize = dict(name="Efficient Metamagic - Maximize", type="Enhancement", value="2")
            if (len(anchors) != 1 or [anchors[0][k] for k in fields] != expected
                    or lines[4:7] != ["Efficient Metamagic - Maximize II", effect, "Taint of Evil"]
                    or output[4:5] != [maximize] or any(a["name"] == effect for a in tail)
                    or grants[i] != ["Taint of Evil", "Bool", 1]):
                raise ValueError(f"{name}: changed separate grip or metamagic occurrence")
            source, export_index = 6, 5
        if row["item_revision"] == 690680 and i >= 2:
            if (row["name"] != "The Eclipse Itself" or row["type"] != "Quarterstaffs"
                    or lines[2:3] != ["Nearly Finished"] or item.get("crafting", [])[:1] != ["Nearly Finished"]
                    or any(a["name"] == "Nearly Finished" for a in tail)):
                raise ValueError(f"{name}: changed separately declared crafting marker")
            source += 1
        if row["item_revision"] in (689433, 689444) and i == 2:
            amount, hp = (50, 12) if row["item_revision"] == 689433 else (195, 41)
            anchor = dict(name="Undying", type="Enhancement", value=str(amount))
            if (lines[2:4] != [f"Undying +{amount}", f"Profane Lifeforce +{hp}"]
                    or output[2:3] != [anchor] or output.count(anchor) != 1
                    or grants[i] != ["False Life", "Profane", hp]):
                raise ValueError(f"{name}: changed incapacitation range or hit points")
            source += 1
            export_index += 1
        if row["item_revision"] in (664488, 664492, 629170) and i == 2:
            hide = {664488: 4, 664492: 5, 629170: 6}[row["item_revision"]]
            anchor = dict(name="Armor Class", type="Primal Natural", value=str(hide))
            if (lines[5:] != [f"Rough Hide +{hide}", "Insightful Intelligence +3"] or output[2:3] != [anchor]
                    or output.count(anchor) != 1 or grants[i] != ["Intelligence", "Insight", 3]):
                raise ValueError(f"{name}: changed intervening Rough Hide or Intelligence")
            export_index += 1
        if row["item_revision"] in (631350, 632425) and i >= 3:
            rank = 1 if row["item_revision"] == 631350 else 3
            anchor = {"name": "Illusory Death", "value": str(rank)}
            if lines[3] != f"Illusory Death {rank}" or output[3:4] != [anchor] or output.count(anchor) != 1:
                raise ValueError(f"{name}: changed Illusory Death occurrence")
            source += 1
            export_index += 1
        if row["item_revision"] in (635101, 632998) and i >= 2:
            from .nearly_finished import host_menus
            legendary = row["item_revision"] == 632998
            abilities = ["Intelligence", "Wisdom", "Charisma"] if legendary else ["Charisma", "Intelligence", "Wisdom"]
            value = 6 if legendary else 3
            expected = {(a, "Insight", value, "Nearly Finished", "flat", f"https://ddowiki.com/index.php?oldid={row['item_revision']}")
                        for a in abilities}
            menu = host_menus().get(name, [])
            if (lines[2] != "Nearly Finished" or row.get("printed_choices") != [f"Insightful {a} +{value}" for a in abilities]
                    or len(menu) != 3 or {(r["stat"], r["bonus_type"], r["value"], r["pool"], r["unit"], r["wiki_url"]) for r in menu} != expected):
                raise ValueError(f"{name}: changed Nearly Finished choices")
            source += 1
        if staff_gap and i >= staff_gap[0]:
            pos, label, stat, bonus, value = staff_gap
            anchor = dict(name=stat, type=bonus, value=value)
            if (row["type"] != "Quarterstaffs" or row["category_revision"] != 671052
                    or lines[pos:pos+1] != [label] or output[pos:pos+1] != [anchor]
                    or output.count(anchor) != 1 or any(g[0] == stat for g in grants)):
                raise ValueError(f"{name}: changed intervening staff grant")
            source += 1
            export_index += 1
        # The Cloak's Spearblock and the Vestments' Stunning occupy export
        # slots without a typed carrier grant. The raw occurrence stays owned.
        gap = {
            690671: (2, "Divine Augmentation IX", "Divine Augmentation", "Untyped", "9"),
            635684: (2, "Extra Smites 2", "Smite Evil Charges", "Untyped", "2"),
            634866: (2, "Spearblock II", "Spearblock", "Untyped", "2"),
            632948: (2, "Spearblock VIII", "Spearblock", "Untyped", "8"),
            708648: (3, "Quality Stunning +1", "Stunning", "Quality", "1"),
            654027: (3, "Quality Stunning +3", "Stunning", "Quality", "3"),
        }.get(row["item_revision"])
        if gap and i == gap[0]:
            pos, label, effect, kind, magnitude = gap
            anchor = dict(name=effect, type=kind, value=magnitude)
            if (lines[pos] != label or output[export_index:export_index+1] != [anchor]
                    or output.count(anchor) != 1 or any(g[0] == effect for g in grants)):
                raise ValueError(f"{name}: changed intervening accessory grant")
            source += 1
            export_index += 1
        if i == 2 and row["item_revision"] in (628878, 631911):
            with SHARD.with_name("fear_metalline.csv").open(newline="") as stream:
                owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["effect"] == "Immunity to Fear"]
            if (len(owners) != 1 or owners[0]["item_revision"] != str(row["item_revision"])
                    or owners[0]["position"] != "2" or owners[0]["copies"] != "1"
                    or lines[2] != "Immunity to Fear" or any(a["name"] == lines[2] for a in tail)):
                raise ValueError(f"{name}: changed separate immunity occurrence")
            source += 1
        if i == 2 and row["item_revision"] in (722758, 722759, 722760):
            hp = dict(name="False Life", type="Enhancement", value="40")
            if lines[3] != "Superior False Life" or output[2:3] != [hp] or output.count(hp) != 1:
                raise ValueError(f"{name}: changed Superior False Life occurrence")
            export_index += 1
        if type(i) is not int or not offset <= i < len(grants) or source >= len(lines) or export_index > len(output):
            raise ValueError(f"{name}: numeric position out of range")
        stat, bonus, value = grants[i]
        staff = _casting_weapon_prefix(row)
        staff_prefix = (i == source and i in (0, 1) and lines[:2] == list(staff)
                        and staff.get(lines[source]) == grants[i])
        dagger_rank = {671180: 4, 671230: 6}.get(row["item_revision"])
        dagger_presence = dagger_rank and row["type"] == "Daggers" and source == i and (
            (i == 2 and lines[i] == "Keen" and grants[i] == ["Keen", "Bool", 1])
            or (i == 3 and lines[i] == f"Sonic Blast {dagger_rank}" and grants[i] == ["Sonic Blast", "Bool", 1]))
        grace = row["item_revision"] in (629992, 632116) and source == i == 4 and (
            lines[i] == "Freedom of Movement" and grants[i] == [lines[i], "Bool", 1])
        staff_lore = (row["item_revision"] in (688274, 689891, 688278, 633965, 630275)
                      and row["type"] == "Quarterstaffs" and source == i == 2 and bonus == "Equipment"
                      and stat in ("Blighted Lore", "Firestorm Lore", "Silver Flame Lore")
                      and lines[source] == f"{stat} +{value}%")
        eclipse_spell_lore = (row["item_revision"], source, i, lines[source], stat, bonus, value) == (
            690680, 4, 3, "Spell Lore +12", "Spell Lore", "Equipment", 12)
        staff_roman = (row["item_revision"], source, lines[source], stat, bonus, value) in (
            (693665, 6, "Necromancy Focus III", "Necromancy Focus", "Equipment", 3),
            (635634, 7, "Spell Lore VI", "Spell Lore", "Equipment", 6))
        staff_holy = (row["type"] == "Quarterstaffs" and source == i == 4 and grants[i] == ["Holy", "Bool", 1]
                      and (row["item_revision"], lines[source]) in ((633965, "Holy 1"), (630275, "Holy 5")))
        raid_armor_enhancement = (row["type"] in ("Heavy armor", "Medium armor") and "printed_positions" in row
                                and (source, i) == (1, 0) and lines[source] == "+11 Enhancement Bonus"
                                and grants[i] == ["Enhancement Bonus (Armor)", "Enhancement", 11])
        wall_prefix = False
        if row["type"] == "Large shields" and "printed_positions" in row and i == source and i < 2:
            rev, implement, enhancement, shield = {
                15: (635745, 12, 4, 10), 16: (635746, 15, 5, 11), 17: (635747, 15, 5, 11),
                22: (635748, 18, 6, 14), 23: (635749, 18, 6, 14), 24: (635750, 21, 7, 15),
            }[row["ml"]]
            expected = [(f"Spellcasting Implement +{implement}", ["Universal Spell Power", "Implement", implement]),
                        (f"+{enhancement} Enhancement Bonus", ["Enhancement Bonus (Armor)", "Enhancement", enhancement])]
            if (row["item_revision"], row.get("shield_bonus"), lines[i], grants[i]) != (rev, shield, *expected[i]):
                raise ValueError(f"{name}: changed Wall of Wood shield or enhancement receipt")
            wall_prefix = True
        wall_equipment_amp = (row["type"] == "Large shields" and "printed_positions" in row
                              and (source, i) == (4, 3) and lines[source] == "Equipment Healing Amplification +40"
                              and grants[i] == ["Healing Amplification", "Equipment", 40])
        if (lines.count(lines[source]) != 1 or sum(g[0] == stat for g in grants) != 1
                or any(a.get("name") == stat for a in tail) or not (printed_numeric_matches(lines[source], grants[i])
                        or reliquary_taint or (row["item_revision"] == 703495 and i == source == 2
                            and lines[source] == "Lingering Acidic Burn" and grants[i] == [lines[source], "Bool", 1])
                        or (row["item_revision"] in (649171, 649173, 649162) and i == source == 2
                            and lines[source] == "Ghostly" and grants[i] == ["Ghostly", "Bool", 1])
                        or (row["item_revision"] == 636033 and i == source == 1
                            and lines[source] == "Dodge +14%" and grants[i] == ["Dodge", "Enhancement", 14])
                        or (i == source == {635049: 2, 632980: 2, 631375: 3, 632436: 3, 685405: 0, 628786: 1}.get(row["item_revision"])
                            and (lines[source], grants[i]) == _item_speed(row))
                        or (row["item_revision"] == 722364 and i == source == 5 and lines[i] == "Deception"
                            and grants[i] == ["Deception", "Bool", 1])
                        or (row["item_revision"] in (631350, 632425, 635101, 632998, 632743, 634196, 691080, 691081, 633070) and row["type"] == "Orbs" and i == source == 0
                            and (lines[0], grants[0]) == (f"Spellcasting Implement +{row['ml']}", ["Universal Spell Power", "Implement", row["ml"]]))
                        or (row["item_revision"] in (689433, 689444) and source == 3 and i == 2)
                        or (row["item_revision"] in (648909, 648911, 648910, 648913, 691071, 691072, 629763, 631119, 632337)
                            and lines[source] in ("Blurry", "Soundproof", "Anthem") and grants[i] == [lines[source], "Bool", 1])
                        or (row["item_revision"] == 635447 and i == source == 1 and lines[source] == "Improved Deception"
                            and grants[i] == ["Improved Deception", "Enhancement", 5])
                        or (row["item_revision"] in (631350, 632425) and (source, i) == (6, 5)
                            and lines[source] == "Taint of Evil" and grants[i] == ["Taint of Evil", "Bool", 1])
                        or (row["item_revision"] in (635101, 632998) and i == 3 and source == 4
                            and (stat, bonus) == ("Negative Lore", "Insight") and lines[source] == f"Insightful Void Lore +{value}%")
                        or (twisting and i == source == 3)
                        or dagger_presence or grace or eclipse_spell_lore or staff_roman or staff_prefix or staff_lore or staff_holy or raid_armor_enhancement or wall_prefix or wall_equipment_amp or _legacy_category_grant(row, source, i, grants[i]))):
            raise ValueError(f"{name}: ambiguous numeric line or typed mismatch at {i}")
        # Keep the engraved alias as intake for the existing #697 reconciliation.
        # The bound tooltip and typed receipt are Insight; the compiled grant remains Insight.
        intake_bonus = "Exceptional" if twisting and stat == "Seeker" else bonus
        output.insert(export_index, dict(name=stat, type=intake_bonus, value=fmt(stat, value, intake_bonus)))
    first_token = None
    if first:
        if first["line"] != lines[0]:
            raise ValueError(f"{name}: prior enhancement occurrence changed")
        first_token, output = category_first_enhancement(dict(item, affixes=output), receipt, first)
    payload = [row, signature(name, receipt), first_token, len(tail)]
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    prefix = "partial:category:lines:" if first else "partial:lines:"
    return prefix + digest, output


# Each entry identifies a separately owned effect between the activation and a
# target grant: printed line, table, effect revision, literal, stored value/type.
_ACTIVATED_INSERTS = {
    "Wolf Whistle": [(1, "fixed_ranked_equipment", 527599, "Heightened Awareness 2", "Heightened Awareness", "2", "Insight")],
    "Epic Wolf Whistle": [(1, "fixed_ranked_equipment", 527601, "Heightened Awareness 4", "Heightened Awareness", "4", "Insight")],
    "Legendary Wolf Whistle": [(1, "fixed_ranked_equipment", 527603, "Heightened Awareness 6", "Heightened Awareness", "6", "Insight")],
    "Twisted Talisman": [(1, "fixed_named_effect_families", 206376, "Blood Sacrifice", "Blood Sacrifice", "Blood Sacrifice", "Bool"),
                        (2, "fixed_equipment_lore", 635639, "Void Lore +10%", "Void Lore", "10", "Equipment")],
    "The Magic Conch": [(2, "fixed_equipment_lore", 635390, "Sonic Lore +9%", "Sonic Lore", "9", "Equipment")],
    "Bloodrage Symbiont": [(3, "fixed_sensory_defense", 527640, "Proof Against Poison +6", "Proof Against Poison", "6", "Enhancement")],
    "Epic Token of the Proven": [(1, "fixed_guard_procs", 697806, "Invisibility Guard", "Invisibility Guard", "Invisibility Guard", "Bool")],
    "Epic Helm of the Red Dragon": [(2, "fixed_accessory_families", 206374, "Magma Surge Guard", "Magma Surge Guard", "Magma Surge Guard", "Bool")],
    "Legendary Helm of the Red Dragon": [(2, "fixed_guard_immunities", 632461, "Legendary Magma Surge Guard", "Legendary Magma Surge Guard", "Legendary Magma Surge Guard", "Bool")],
}

# Retained raw occurrences also identify whether the typed item list contains them.
_ACTIVATED_RETAINED = {
    "Noxious Embers": (2, "Efficient Metamagic - Enlarge I", "Efficient Metamagic - Enlarge", "Enhancement", "1", False),
    "Epic Noxious Embers": (1, "Efficient Metamagic - Enlarge II", "Efficient Metamagic - Enlarge", "Enhancement", "2", False),
    "Thaarak Bracelet": (2, "DR 3/Lawful", "DR", "Lawful", "3", False),
    "Bloodrage Symbiont": (2, "DR 5/-", "DR", "-", "5", False),
    "Legendary Dusk Heart": (1, "Dusk", "Dusk", "Bool", 1, True),

    "Epic Helm of the Red Dragon": (3, "Improved Fire Augmentation IX", "Improved Fire Augmentation", "Untyped", "9", False),
    "Legendary Helm of the Red Dragon": (3, "Improved Fire Augmentation IX", "Improved Fire Augmentation", "Untyped", "9", False),
}


def verified_activation_coordinates(row, grants, tail):
    name = row["name"]
    lines = row["lines"]
    inserted = set()
    for pos, table, revision, literal, effect, value, bonus in _ACTIVATED_INSERTS.get(name, ()):
        with SHARD.with_name(table + ".csv").open(newline="") as stream:
            anchors = [r for r in csv.DictReader(stream) if r["effect"] == effect and r["catalog_name"] == name]
        fields = ("item_path", "ml", "category", "slot", "item_revision", "position", "revision", "printed", "bonus_type", "copies")
        expected = [row["url"], str(row["ml"]), row["type"], row["slot"], str(row["item_revision"]),
                    str(pos), str(revision), value, bonus, "1"]
        if (len(anchors) != 1 or [anchors[0][field] for field in fields] != expected or lines[pos:pos+1] != [literal]
                or any(a["name"] == effect for a in tail)):
            raise ValueError(f"{name}: changed independent {effect} occurrence")
        inserted.add(pos)
    retained = _ACTIVATED_RETAINED.get(name)
    coords = []
    typed, export = 0, 1
    for printed in range(1, len(lines)):
        if printed in inserted:
            continue
        if retained and printed == retained[0]:
            _, literal, stat, bonus, value, in_receipt = retained
            raw = dict(name=stat, type=bonus, value=value)
            if (lines[printed] != literal or tail[1:2] != [raw] or tail.count(raw) != 1
                    or (in_receipt and grants[typed:typed+1] != [[stat, bonus, value]])):
                raise ValueError(f"{name}: retained {stat} occurrence changed")
            typed += int(in_receipt)
        else:
            coords.append([printed, typed, export])
            typed += 1
        export += 1
    return coords


# The Shadow Phase activation stays in the export. Deathblock is independently
# inserted by the defense builder. Cloth also has a distinct named armor bonus.
_SHADOWSCALE_BODY = {
    708532: ("Shadowscale Outfit", "Cloth armor", 11), 708683: ("Shadowscale Robe", "Cloth armor", 11),
    708602: ("Shadow Dragonhide Armor", "Light armor", 21), 708496: ("Shadow Dragonscale Armor", "Medium armor", 30),
    708437: ("Shadow Dragonplate Armor", "Heavy armor", 36), 687524: ("Shadowscale Docent", "Docents", [25, 13, 5]),
}


def shadowscale_coordinates(row, grants, tail):
    name, domain, ac = _SHADOWSCALE_BODY[row["item_revision"]]
    cloth = domain == "Cloth armor"
    activation = "Shadow Phase — 3 Charges (Recharged/Day:3)"
    lines = [activation] + (["Armor Bonus +10"] if cloth else []) + [
        "+11 Enhancement Bonus", "Deathblock", "Fortification +130%", "Ghostly", "From The Shadows"]
    if ((row["name"], row["url"], row["type"], row["slot"], row["ml"]) !=
            (name, "/page/Item:" + name.replace(" ", "_"), domain, "Armor", 26)
            or row.get("body_ac") != ac or row.get("caster_level") != 30 or row["lines"] != lines
            or grants != [["Enhancement Bonus (Armor)", "Enhancement", 11], ["Fortification", "Enhancement", 130],
                          ["Ghostly", "Bool", 1], ["From The Shadows", "Bool", 1]]):
        raise ValueError(f"{name}: changed Shadowscale armor prefix")
    with SHARD.with_name("defensive_effects.csv").open(newline="") as stream:
        owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["effect"] == "Deathblock"]
    fields = ("category", "slot", "ml", "item_revision", "revision", "position", "copies")
    if (len(owners) != 1 or [owners[0][key] for key in fields] !=
            [domain, "Armor", "26", str(row["item_revision"]), "695513", "2", "1"]
            or any(a["name"] in ("Deathblock", "Armor Class") for a in tail)):
        raise ValueError(f"{name}: changed Deathblock or armor ownership")
    if cloth:
        with SHARD.with_name("cloth_armor_ac.csv").open(newline="") as stream:
            owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
        if len(owners) != 1 or [owners[0][k] for k in ("minimum_level", "armor_class", "named_bonus", "named_index")] != [
                "26", "11", "Armor Bonus +10", "2"]:
            raise ValueError(f"{name}: changed named armor bonus")
    return [[printed + int(cloth), i, i+1] for i, printed in enumerate((1, 3, 4, 5))]


def activated_prefix_carrier(item, receipt, row):
    """The activation occupies printed/export slot zero, outside the typed stat list."""
    name = item["name"]
    if not row or row["name"] != name or receipt.get("revid") != row["item_revision"] or receipt.get("unread"):
        raise ValueError(f"{name}: missing or changed activated item receipt")
    categories = {("Trinket items", "Trinket"): 353097, ("Head items", "Helm"): 206374}
    individual = row.get("source_kind") == "individual item"
    if individual:
        domains = {("Trinket items", "Trinket"), ("Head items", "Helm"), ("Finger items", "Ring"), ("Cloth armor", "Armor"), ("Docents", "Armor"),
                   ("Neck items", "Necklace"), ("Wrist items", "Bracers"), ("Hand items", "Gloves"),
                   ("Waist items", "Belt"), ("Eye items", "Goggles"), ("Heavy armor", "Armor"), ("Light armor", "Armor"), ("Medium armor", "Armor"),
                   ("Quarterstaffs", "Weapon"), ("Clubs", "Weapon"), ("Back items", "Cloak"), ("Orbs", "Offhand")}
        if (row["type"], row["slot"]) not in domains or "category_revision" in row:
            raise ValueError(f"{name}: invalid individual item domain")
    elif categories.get((row["type"], row["slot"])) != row["category_revision"]:
        raise ValueError(f"{name}: invalid activated category")
    if any(key in item and item[key] != row[key] for key in ("url", "ml", "slot", "type")):
        raise ValueError(f"{name}: activated host identity changed")
    lines = row["lines"]
    activation = re.fullmatch(r"([^—]+) — ([1-9][0-9]*) Charges(?: \(Recharged/Day:[1-9][0-9]*\))?", row["activation"])
    if not activation or not lines or lines[0] != row["activation"]:
        raise ValueError(f"{name}: incorrect printed activation")
    clicky = dict(name=activation[1] + " clicky", type="Bool", value=1)
    tail = item["affixes"]
    if not tail or tail[0] != clicky or sum(a["name"] == clicky["name"] for a in tail) != 1:
        raise ValueError(f"{name}: invalid retained activation")
    grants = receipt["affixes"]
    coords = row["coordinates"]
    retained = {"Epic Dusk Heart": "Dusk"}.get(name)
    start = int(retained is not None)
    if retained and (lines[1:2] != [retained] or grants[:1] != [[retained, "Bool", 1]]
                     or tail[1:2] != [dict(name=retained, type="Bool", value=1)]):
        raise ValueError(f"{name}: changed retained fixed effect")
    expected_coords = [[i+1, i, i+1] for i in range(start, len(lines)-1)]
    activated_staff = {
        ("Legendary Master Transmuter's Staff", 688279): [
            ("Spellcasting Implement +31", ["Universal Spell Power", "Implement", 31]),
            ("+15 Enhancement Bonus", ["Enhancement Bonus (Weapon)", "Enhancement", 15])],
        ("Legendary Staff of Arcane Power", 720050): [
            ("+15 Enhancement Bonus", ["Enhancement Bonus (Weapon)", "Enhancement", 15])],
    }.get((name, row["item_revision"]), [])
    activated_club = (name, row["item_revision"]) in (
        ("Legendary Scepter of the Fleshweaver", 689643), ("Legendary Scepter of the Ogre Magi", 632827))
    if activated_club:
        activated_staff = [("Spellcasting Implement +31", ["Universal Spell Power", "Implement", 31]),
                           ("+15 Enhancement Bonus", ["Enhancement Bonus (Weapon)", "Enhancement", 15])]
    if activated_staff:
        if (not individual or row["type"] != ("Clubs" if activated_club else "Quarterstaffs") or row["slot"] != "Weapon"
                or lines[1:1+len(activated_staff)] != [label for label, _ in activated_staff]
                or grants[:len(activated_staff)] != [grant for _, grant in activated_staff]):
            raise ValueError(f"{name}: changed post-activation weapon prefix")
    armor_prefix = {690586: 2, 689635: 15, 689633: 6, 689636: 15, 632498: 15, 631203: 4, 632356: 15, 689655: 15, 632955: 15, 632982: 15, 635554: 5, 708477: 2}.get(row["item_revision"])
    if armor_prefix and (not individual or row["slot"] != "Armor" or lines[1] != f"+{armor_prefix} Enhancement Bonus"
                         or grants[0] != ["Enhancement Bonus (Armor)", "Enhancement", armor_prefix]):
        raise ValueError(f"{name}: changed post-activation armor enhancement")
    if row["item_revision"] not in _SHADOWSCALE_BODY and not armor_prefix and not activated_staff and individual and grants and grants[0][0].startswith("Enhancement Bonus ("):
        value = grants[0][2]
        if (row["slot"] not in ("Armor", "Weapon") or grants[0] != [f"Enhancement Bonus ({row['slot']})", "Enhancement", value]
                or lines[1] != f"+{value} Enhancement Bonus"
                or tail[1:2] != [dict(name=grants[0][0], type="Enhancement", value=f"+{value}")]):
            raise ValueError(f"{name}: changed retained armor enhancement")
        expected_coords = expected_coords[1:]
    if row["item_revision"] != 629702 and not activated_staff and individual and lines[1].startswith("Spellcasting Implement"):
        ml = row["ml"]
        if (row["slot"] not in ("Weapon", "Offhand") or lines[1] != f"Spellcasting Implement +{ml}"
                or grants[0] != ["Universal Spell Power", "Implement", ml]
                or tail[1:2] != [dict(name="Universal Spell Power", type="Implement", value=str(ml))]):
            raise ValueError(f"{name}: changed retained Implement")
        expected_coords = expected_coords[1:]
        if row["slot"] == "Weapon":
            if (lines[2] != "+15 Enhancement Bonus" or grants[1] != ["Enhancement Bonus (Weapon)", "Enhancement", 15]
                    or tail[2:3] != [dict(name=grants[1][0], type="Enhancement", value="+15")]):
                raise ValueError(f"{name}: changed retained weapon enhancement")
            expected_coords = expected_coords[1:]
    armor_sources = {"Gorgon Armor": ("Earthen Guard", "Earthen Guard", 3, "Bool", "fixed_guard_immunities.csv", 708380),
                     "Legendary Gorgon Armor": ("Legendary Stone Guard", "Legendary Stone Guard", 3, "Bool", "fixed_guard_immunities.csv", 708430),
                     "Legendary Smuggler's Gear": ("Haste Guard", "Haste Guard", 4, "Bool", "fixed_guard_procs.csv", 697802),
                     "Legendary Stinkpelt's Hide": ("Proof Against Poison", "11", 3, "Enhancement", "fixed_sensory_defense.csv", 527640)}
    if name in armor_sources:
        effect, value, pos, bonus, filename, revision = armor_sources[name]
        with SHARD.with_name(filename).open(newline="") as stream:
            anchors = [r for r in csv.DictReader(stream) if r["catalog_name"] == name and r["effect"] == effect]
        fields = ("item_path", "item_revision", "category", "slot", "ml", "position", "printed", "bonus_type", "revision", "copies")
        expected = [row["url"], str(row["item_revision"]), row["type"], row["slot"], str(row["ml"]), str(pos),
                    value, bonus, str(revision), "1"]
        literal = value if bonus == "Bool" else f"{effect} +{value}"
        if (len(anchors) != 1 or [anchors[0][key] for key in fields] != expected or lines[pos:pos+1] != [literal]
                or any(a["name"] == effect for a in tail)):
            raise ValueError(f"{name}: changed intervening armor effect")
        expected_coords = [[i, i-1-int(i>pos), i-int(i>pos)] for i in range(2, len(lines)) if i != pos]
    if name in ("Perfected Torc of Prince Raiyum-de II", "Scorched Bracers", "Legendary Scorched Bracers"):
        if row["slot"] == "Necklace":
            pos, filename, effect, literal, value, bonus, revision = (1, "fixed_named_effect_families.csv", "The Mummy's Gift",
                "The Mummy's Gift", "The Mummy's Gift", "Bool", 206376)
        else:
            pos, filename, effect, bonus, revision = 2, "fixed_ac_and_tier_labels.csv", "Armor Class", "Armor", row["item_revision"]
            value = "4" if name == "Scorched Bracers" else "14"
            literal = f"Armor Bonus +{value}"
        with SHARD.with_name(filename).open(newline="") as stream:
            anchors = [r for r in csv.DictReader(stream) if r["catalog_name"] == name and r["effect"] == effect]
        fields = ("item_path", "item_revision", "category", "slot", "ml", "position", "printed", "bonus_type", "revision", "copies")
        expected = [row["url"], str(row["item_revision"]), row["type"], row["slot"], str(row["ml"]), str(pos),
                    value, bonus, str(revision), "1"]
        if (len(anchors) != 1 or [anchors[0][key] for key in fields] != expected
                or lines[pos] != literal or any(a["name"] == effect for a in tail)):
            raise ValueError(f"{name}: changed independent fixed grant")
        expected_coords = [[i, i-1-int(i>pos), i-int(i>pos)] for i in range(1, len(lines)) if i != pos]
    eye_positions = {"Epic Dragon's Eye": 2, "Legendary Dragon's Eye": 2, "Perfected Dragon's Eye": 4}
    if name in eye_positions:
        pos = eye_positions[name]
        # The builder independently restores Magical Efficiency at this printed position.
        with SHARD.with_name("fixed_ranked_equipment.csv").open(newline="") as stream:
            anchors = [r for r in csv.DictReader(stream) if r["catalog_name"] == name and r["effect"] == "Magical Efficiency"]
        expected_anchor = [row["url"], str(row["item_revision"]), str(row["ml"]), row["slot"], row["type"],
                           "674412", str(pos), "10", "Enhancement", "1"]
        fields = ("item_path", "item_revision", "ml", "slot", "category", "revision", "position", "printed", "bonus_type", "copies")
        if (len(anchors) != 1 or [anchors[0][key] for key in fields] != expected_anchor
                or lines[pos:pos+1] != ["Magical Efficiency 10%"] or any(a["name"] == "Magical Efficiency" for a in tail)):
            raise ValueError(f"{name}: changed Magical Efficiency occurrence")
        expected_coords = [[i, i-1-int(i>pos), i-int(i>pos)] for i in range(1, len(lines)) if i != pos]
    restored_effects = []
    if name == "Perfected Darkstorm Helm":
        restored_effects = [(1, "Alchemical Air Attunement", "fixed_alchemical_attunements.csv", 206374, 1),
                            (2, "Legendary Electric Storm", "fixed_accessory_families.csv", 206374, 1)]
        expected_coords = [[3, 0, 1], [4, 1, 2], [5, 2, 3], [6, 3, 4]]
    elif name == "Perfected Helm of the Red Dragon":
        restored_effects = [(2, "Legendary Magma Surge Guard", "fixed_guard_immunities.csv", 633922, 2)]
        if (lines[3:4] != ["Improved Fire Augmentation IX"]
                or tail[1:2] != [dict(name="Improved Fire Augmentation", type="Untyped", value="9")]):
            raise ValueError(f"{name}: changed retained augmentation")
        expected_coords = [[1, 0, 1], [4, 1, 3], [5, 2, 4], [6, 3, 5]]
    elif name == "Epic Deific Diadem":
        if lines[1:2] != ["Deific Focus II"] or tail[1:2] != [dict(name="Deific Focus", type="Sacred", value="2")]:
            raise ValueError(f"{name}: changed retained Deific Focus")
        expected_coords = [[2, 0, 2], [3, 1, 3], [4, 2, 4]]
    for printed, effect, filename, revision, position in restored_effects:
        with SHARD.with_name(filename).open(newline="") as stream:
            anchors = [r for r in csv.DictReader(stream) if r["catalog_name"] == name and r["effect"] == effect]
        fields = ("printed", "bonus_type", "item_path", "item_revision", "ml", "slot", "category", "revision", "position", "copies")
        expected = [effect, "Bool", row["url"], str(row["item_revision"]), str(row["ml"]), row["slot"],
                    row["type"], str(revision), str(position), "1"]
        if (len(anchors) != 1 or [anchors[0][key] for key in fields] != expected or lines[printed] != effect
                or any(a["name"] == effect for a in tail)):
            raise ValueError(f"{name}: changed independent {effect} occurrence")
    if row["item_revision"] in _SHADOWSCALE_BODY:
        expected_coords = shadowscale_coordinates(row, grants, tail)
    if name in _ACTIVATED_INSERTS or name in _ACTIVATED_RETAINED:
        expected_coords = verified_activation_coordinates(row, grants, tail)
    if armor_prefix and [1, 0, 1] not in expected_coords:
        expected_coords.insert(0, [1, 0, 1])
    if not coords or coords != expected_coords or coords[-1][1] >= len(grants):
        raise ValueError(f"{name}: incorrect activation coordinates")
    output = list(tail)
    for printed, typed, exported in coords:
        stat, bonus, value = grants[typed]
        if (lines.count(lines[printed]) != 1 or sum(g[0] == stat for g in grants) != 1
                or any(a["name"] == stat for a in tail) or not (
                    row["item_revision"] in _SHADOWSCALE_BODY or (armor_prefix and (printed, typed, exported) == (1, 0, 1)) or (lines[printed], grants[typed]) in activated_staff
                    or (row["item_revision"] == 720046 and (printed, typed, exported) == (4, 3, 4)
                        and (lines[printed], grants[typed]) == _item_speed(row))
                    or (row["item_revision"] in (635380, 635390) and (printed, typed, exported) == (1, 0, 1)
                        and lines[printed] == "Soundproof" and grants[typed] == ["Soundproof", "Bool", 1])
                    or (row["item_revision"], printed, typed, exported, lines[printed], stat, bonus, value) in (
                        (629702, 1, 0, 1, "Spellcasting Implement +28", "Universal Spell Power", "Implement", 28),
                        (629702, 4, 3, 4, "Insightful Spell Lore V", "Spell Lore", "Insight", 5),
                        (629702, 6, 5, 6, "Taint of Evil", "Taint of Evil", "Bool", 1),
                        (630560, 3, 1, 2, "Lesser Displacement", "Lesser Displacement", "Bool", 1),
                        (628518, 3, 2, 3, "Lesser Displacement", "Lesser Displacement", "Bool", 1),
                        (690580, 2, 1, 2, "Spell Lore VI", "Spell Lore", "Equipment", 6))
                    or printed_numeric_matches(lines[printed], grants[typed])
                    or stat == "Dodge" and bonus == "Enhancement" and lines[printed] == f"Dodge +{value}%"
                    or name in eye_positions and (stat, bonus, value, lines[printed]) ==
                       ("Universal Spell Lore", "Exceptional", 5, "Exceptional Universal Spell Lore +5%")
                    or name == "Perfected Helm of the Red Dragon" and (stat, bonus, value, lines[printed]) ==
                       ("Armor-Piercing", "Insight", 11, "Insightful Armor-Piercing 11%")
                    or name == "Legendary Severed Tentacle" and (stat, bonus, value, lines[printed]) ==
                       ("Doublestrike", "Quality", 3, "Quality Doublestrike 3%")
                    # The Spelllore template ruling (#884) explicitly resolves this base rank to 3%.
                    or name == "Noxious Embers" and row["item_revision"] == 633792 and
                       (stat, bonus, value, lines[printed]) == ("Spell Lore", "Equipment", 3, "Spell Lore III")
                    or name == "Twisted Talisman" and (stat, bonus, value, lines[printed]) ==
                       ("False Life", "Profane", 15, "Profane Lifeforce +15")
                    or name == "Thaarak Bracelet" and (stat, bonus, value, lines[printed]) ==
                       ("False Life", "Vitality", 20, "Vitality +20")
                    or (name, stat) in (("Mindfury Symbiont", "Constitution"), ("Mindfury Symbiont", "Fortitude Save"), ("Bloodrage Symbiont", "Constitution"), ("Bloodrage Symbiont", "Will Save"))
                       and bonus == "Penalty" and value == -2 and lines[printed] == f"{stat} -2"
                    or name == "Legendary Ring of Baphomet" and (stat, bonus, value, lines[printed]) ==
                       ("Alignment Absorption", "Enhancement", 22, "Alignment Absorption +22%")
                    or stat == "Listen" and bonus == "Penalty" and value == -7 and lines[printed] == "Listen -7")):
            raise ValueError(f"{name}: ambiguous or changed grant at {printed}")
        output.insert(exported, dict(name=stat, type=bonus, value=fmt(stat, value, bonus)))
    payload = [row, signature(name, receipt), len(tail)]
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return "partial:item:activated:" + digest, output


# Already-owned fixed grants in the observed prefix, keyed by the literal line.
_PASSIVE_FIXED = {
    "Feat: Mobility": ("fixed_ranked_equipment", 600577, "Feat: Mobility", "1", "Bool"),
    "Proof Against Poison +8": ("fixed_sensory_defense", 527640, "Proof Against Poison", "8", "Enhancement"),
    "Legendary Demonic Shield": ("fixed_guard_procs", 509118, "Legendary Demonic Shield", "Legendary Demonic Shield", "Bool"),
    "Demonic Shield": ("fixed_wards_lore", 352754, "Demonic Shield", "1", "Bool"),
    "Life Shield": ("fixed_category_procs", 699587, "Life Shield", "Life Shield", "Bool"),
    "Hallowed +13": ("fixed_wards_lore", 408649, "Hallowed", "13", "Enhancement"),
    "Overwhelming Incineration": ("fixed_category_procs", 670928, "Overwhelming Incineration", "Overwhelming Incineration", "Bool"),
    "Suppress Madness": ("fixed_named_effect_families", 353097, "Suppress Madness", "Suppress Madness", "Bool"),
    "Greater Heroism": ("fixed_accessory_families", 206376, "Greater Heroism", "Greater Heroism", "Bool"),
    "Magical Efficiency 5%": ("fixed_ranked_equipment", 527620, "Magical Efficiency", "5", "Enhancement"),
    "Deathblock": ("defensive_effects", 695513, "Deathblock", "29", None),
    "Unstoppable Staggering Blow": ("fixed_accessory_families", 650636, "Unstoppable Staggering Blow", "Unstoppable Staggering Blow", "Bool"),
    "Armor-Piercing 12%": ("fixed_enhancement_combat", 399204, "Armor-Piercing", "12", "Enhancement"),
    "Armor-Piercing 20%": ("fixed_enhancement_combat", 399208, "Armor-Piercing", "20", "Enhancement"),
    "Hallowed +2": ("fixed_wards_lore", 408649, "Hallowed", "2", "Enhancement"),
    "Stunning +15": ("fixed_enhancement_combat", 395891, "Stunning", "15", "Enhancement"),
    "Superior Reinforced Fists": ("fixed_accessory_families", 353097, "Superior Reinforced Fists", "Superior Reinforced Fists", "Bool"),
    "Insightful Spell Lore V": ("fixed_wards_lore", 395131, "Spell Lore", "5", "Insight"),
    "Healing Lore +12%": ("fixed_wards_lore", 628161, "Healing Lore", "12", "Equipment"),
    "Hallowed +10": ("fixed_wards_lore", 408649, "Hallowed", "10", "Enhancement"),
    "Insightful Assassinate +2": ("fixed_vorpal_insight", 508440, "Assassinate", "2", "Insight"),
    "Insightful Assassinate +8": ("fixed_vorpal_insight", 508440, "Assassinate", "8", "Insight"),
    "Magical Efficiency 10%": ("fixed_ranked_equipment", 674412, "Magical Efficiency", "10", "Enhancement"),
    "Pierce Adamantine": ("fixed_accessory_families", 206372, "Pierce Adamantine", "Pierce Adamantine", "Bool"),
    "Scorching Sun": ("fixed_accessory_families", 206372, "Scorching Sun", "Scorching Sun", "Bool"),
    "Greater Dispelling Guard": ("fixed_accessory_families", 206372, "Greater Dispelling Guard", "Greater Dispelling Guard", "Bool"),
}

_PASSIVE_RETAINED = {
    "+15 Orb Bonus": ("Orb Bonus", "Orb", "+15"),
    "Lifeblood of the Undead Prince": ("Lifeblood of the Undead Prince", "Bool", 1),
    "Arcane Augmentation IX": ("Arcane Augmentation", "Untyped", "9"),
    "Efficient Metamagic - Embolden II": ("Efficient Metamagic - Embolden", "Enhancement", "2"),
    "Extra Smites 2": ("Smite Evil Charges", "Untyped", "2"),
    "Shadow Striker": ("Shadow Striker", "Bool", 1),
}


_ORB_SHIELDS = {
    "Death's Handiwork": (690654, 15, 3),
    "Legendary Death's Handiwork": (690658, 29, 6),
    "Increased Potential": (690650, 14, 3),
    "Epic Increased Potential": (690652, 28, 6),
}
_NETHER_LEVELS = {16: 649299, 17: 649309, 18: 649290, 23: 649253, 24: 649313, 25: 649311}


# Literal preceding lines at these exact item revisions. Some historical
# structural entries have no type field. Keep their original representation.
_TYPED_ACCESSORY_REVISIONS = {685090, 685294, 691213, 629680, 632142, 707238, 707240, 631504, 677087, 677088, 677089, 685489, 685411, 634406, 632804, 635065, 632983, 681172, 635466, 715900, 707244, 635728, 633536, 701975, 701999, 689074, 628877, 631910, 635851, 628619, 633078, 633891, 744751,
                             707241, 707248, 690556, 690557, 690558, 690559, 690560,
                             690516, 690518, 690517, 690519, 690520,
                             690537, 690538, 690539, 690540, 690541}


_ITEM_PREFIXES = {
    ("Alarphon's Staff", 741975): {"Elemental Manipulation": ("Elemental Manipulation", "Bool", 1)},
    ("Echo of Wave", 722304): {"Cerulean Wave": ("Cerulean Wave", "Bool", 1),
        "Frozen Storm Lore +11%": ("Frozen Storm Lore", "Equipment", "11")},
    ("Shamanic Staff", 679486): {"True Chaos": ("True Chaos", "Bool", 1)},
    ("Staff of Irian", 690675): {"Deific Focus III": ("Deific Focus", "Sacred", "3"),
        "Purifying Flame Lore +21%": ("Purifying Flame Lore", "Equipment", "21")},
    ("Mantle of the Deep", 690655): {"Efficient Metamagic - Maximize II": ("Efficient Metamagic - Maximize", "Enhancement", "2")},
    ("Guardian's Cloak (level 27)", 649933): {f"{effect} VI": (effect, "Untyped", "6") for effect in ("Axeblock", "Spearblock")},
    ("Club of the Holy Flame (starter)", 742180): {
        "Starter": ("Starter", "Bool", 1), "Greater Good": ("Greater Good", "Bool", 1),
    },
    ("The Unbreakable Divinity", 715900): {"Extra Smites 3": ("Smite Evil Charges", "Untyped", "3"), "Temperance of Spirit": ("Temperance of Spirit", "Bool", 1)},
    ("Robe of the Magi", 708657): {
        "Required Class: Wizard, Sorcerer, Bard (UMD: 0)": ("Class Required: Wizard, Sorcerer, Bard (UMD", None, "0"),
    },
    ("Drowned Priest's Torch", 629663): {'+7 Enhancement Bonus': ('Enhancement Bonus (Weapon)', 'Enhancement', '+7')},
    ('Marro, the Bone of Demons', 633431): {'+15 Enhancement Bonus': ('Enhancement Bonus (Weapon)', 'Enhancement', '+15')},
    ('The Slayer of the Living', 665376): {'+15 Enhancement Bonus': ('Enhancement Bonus (Weapon)', 'Enhancement', '+15')},
    ('+1 Starter Heavy Mace', 627668): {'+1 Enhancement Bonus': ('Enhancement Bonus (Weapon)', 'Enhancement', '+1')},
    ('+1 Starter Quarterstaff', 627676): {'+1 Enhancement Bonus': ('Enhancement Bonus (Weapon)', 'Enhancement', '+1')},
    ("The Shadow Lord's Arcana", 714344): {'+16 Enhancement Bonus': ('Enhancement Bonus (Weapon)', 'Enhancement', '+16'), 'Legendary Negation': ('Legendary Negation', 'Bool', 1)},
    ("Storna's Pendant", 685535): {'Sacred +3': ('Turn Undead', 'Enhancement', '3'), 'Insightful Faith': ('Faith', 'Bool', 1)},
    ('Thorn Boots', 635466): {'Rough Hide +3': ('Armor Class', 'Primal Natural', '3')},
    ("Mori's Focus", 633536): {
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Soul Tear": ("Soul Tear", "Bool", 1),
    },
    ("Lightning Coil", 722368): {
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Static Attraction": ("Static Attraction", "Bool", 1),
    },
    ("Muck's Ascension", 701975): {
        "+5 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+5"),
        "Acid Intensity +13%": ("Acid Intensity", "Enhancement", "13"),
    },
    ("Legendary Muck's Ascension", 701999): {
        "+16 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+16"),
        "Acid Intensity +25%": ("Acid Intensity", "Enhancement", "25"),
    },
    ("Crystalline Gauntlets", 681172): {
        "Spell Absorption - 20 Charges (Recharged/Day: 10)": ("Spell Absorption clicky", "Bool", 1),
    },
    ("Page Regalia: Unsanctioned Arcana", 689074): {
        "Turn the Page — 5 Charges": ("Turn the Page clicky", "Bool", 1),
    },
    ("Cape of the Roc", 628877): {
        "Roc's Strength — 3 Charges": ("Roc's Strength clicky", "Bool", 1),
        "Feather Falling": ("Feather Falling", "Bool", 1),
    },
    ("Legendary Cape of the Roc", 631910): {
        "Roc's Strength — 5 Charges": ("Roc's Strength clicky", "Bool", 1),
        "Feather Falling": ("Feather Falling", "Bool", 1),
    },
    ("Wolfinson's Monocular Enhancer", 635851): {"Reconstruct — 1 Charges": ("Reconstruct clicky", "Bool", 1)},
    ("Manual of Stealthy Pilfering", 633424): {"Good Luck +2": ("Good Luck", "Luck", "2")},
    ("Legendary Storna's Pendant", 685433): {
        "Sacred +14": ("Turn Undead", "Enhancement", "14"),
        "Insightful Faith": ("Faith", "Bool", 1),
    },
    ("Blood of Blossoms", 628619): {"Enhanced Ki +3": ("Ki", "Untyped", "3")},
    ("Helm of Eternal Day", 685227): {"Undying +90": ("Undying", "Enhancement", "90")},
    ("Legendary Helm of Eternal Day", 685365): {"Undying +270": ("Undying", "Enhancement", "270")},
    ("Legendary Thorn Boots", 633078): {"Rough Hide +5": ("Armor Class", "Primal Natural", "5")},
    ("Pendant of Bottled Moonlight", 633891): {"Enchanting Death 3": ("Enchanting Death", None, "3")},
    ("Pendant of Bottled Moonlight", 744751): {"Enchanting Death 3": ("Enchanting Death", None, "3")},
    ("Stone Shoes", 635065): {"Weighty Asset": ("Weighty Asset", "Bool", 1)},
    ("Legendary Stone Shoes", 632983): {"Weighty Asset": ("Weighty Asset", "Bool", 1)},
    ('Piledriver', 633964): {'Curse of Clumsiness': ('Curse of Clumsiness', 'Bool', 1)},
    ('Shield of the Demonic Soldier', 634640): {'Dazing IV': ('Dazing', 'Enhancement', '8')},
    ('Buckler of the Demonic Soldier', 628823): {'Dazing IV': ('Dazing', 'Enhancement', '8')},
    ('Duergarcraft Large Shield', 719253): {'Legendary Conditioning +15%': ('False Life (%)', 'Legendary', '15')},
    ('Duergarcraft Small Shield', 719254): {'Legendary Conditioning +10%': ('False Life (%)', 'Legendary', '10')},
    ('Duergarcraft Tower Shield', 719251): {'Legendary Conditioning +20%': ('False Life (%)', 'Legendary', '20')},
    ('Small Shield of the Golden Age', 678598): {'Legendary Conditioning +10%': ('False Life (%)', 'Legendary', '10')},
    ('Large Shield of the Golden Age', 678599): {'Legendary Conditioning +15%': ('False Life (%)', 'Legendary', '15')},
    ('Buckler of the Golden Age', 678597): {'Legendary Conditioning +5%': ('False Life (%)', 'Legendary', '5')},
    ('Tower Shield of the Golden Age', 678600): {'Legendary Conditioning +20%': ('False Life (%)', 'Legendary', '20')},
    ('Tower Shield of the Fallen Age', 635579): {'Rough Hide +7': ('Armor Class', 'Primal Natural', '7')},
    ('Legendary Duergarcraft Large Shield', 719247): {'Legendary Conditioning +15%': ('False Life (%)', 'Legendary', '15')},
    ('Legendary Duergarcraft Small Shield', 719249): {'Legendary Conditioning +10%': ('False Life (%)', 'Legendary', '10')},
    ('Legendary Duergarcraft Tower Shield', 719250): {'Legendary Conditioning +20%': ('False Life (%)', 'Legendary', '20')},
    ('Legendary Small Shield of the Golden Age', 678634): {'Legendary Conditioning +10%': ('False Life (%)', 'Legendary', '10')},
    ('Legendary Large Shield of the Golden Age', 678633): {'Legendary Conditioning +15%': ('False Life (%)', 'Legendary', '15')},
    ('Legendary Buckler of the Golden Age', 678632): {'Legendary Conditioning +5%': ('False Life (%)', 'Legendary', '5')},
    ('Legendary Tower Shield of the Golden Age', 678622): {'Legendary Conditioning +20%': ('False Life (%)', 'Legendary', '20')},
    ('Legendary Tower Shield of the Fallen Age', 633098): {'Rough Hide +14': ('Armor Class', 'Primal Natural', '14')},
    ('Mythic Bone Crusher', 633655): {'Exceptional Stunning +2': ('Stunning', 'Exceptional', '2')},
    ("Rahl's Might", 678008): {'Improved Destruction': ('Improved Destruction', 'Bool', 1)},
    ("Rahl's Might", 744072): {'Improved Destruction': ('Improved Destruction', 'Bool', 1)},
    ('Legendary Souleater', 632963): {'Legendary Trap the Soul': ('Legendary Trap the Soul', 'Bool', 1)},
    ("The Slime Father's Staff", 714120): {'Legendary Slime': ('Legendary Slime', 'Bool', 1), 'Revel in Blood (Bludgeoning)': ('Revel in Blood (Bludgeoning)', 'Bool', 1)},
    ("Templar's Bastion", 708411): {'DR 5/Evil': ('DR', 'Evil', '5')},
    ("Epic Templar's Bastion", 708417): {'DR 15/Evil': ('DR', 'Evil', '15')},
    ("Legendary Templar's Bastion", 633060): {'DR 50/Evil': ('DR', 'Evil', '50')},
    ("Templar's Docent", 635260): {'DR 5/Evil': ('DR', 'Evil', '5')},
    ("Epic Templar's Docent", 630539): {'DR 15/Evil': ('DR', 'Evil', '15')},
    ("Legendary Templar's Docent", 633062): {'DR 50/Evil': ('DR', 'Evil', '50')},
    ('Full Plate of the Defender', 708403): {'Attack Bonus +2': ('Accuracy', 'Competence', '2')},
    ('Cavalry Plate (level 4)', 717898): {'DR 10/Chaotic': ('DR', 'Chaotic', '10')},
    ('Cavalry Plate (level 8)', 717897): {'DR 10/Chaotic': ('DR', 'Chaotic', '10')},
    ('Cavalry Plate (level 12)', 717896): {'DR 10/Chaotic': ('DR', 'Chaotic', '10')},
    ('Cavalry Plate (level 16)', 717895): {'DR 14/Chaotic': ('DR', 'Chaotic', '14')},
    ('Epic Cavalry Plate (level 20)', 717894): {'DR 15/Chaotic': ('DR', 'Chaotic', '15')},
    ('Epic Cavalry Plate (level 24)', 717893): {'DR 20/Chaotic': ('DR', 'Chaotic', '20')},
    ('Epic Cavalry Plate (level 28)', 717892): {'DR 30/Chaotic': ('DR', 'Chaotic', '30')},
    ('Legendary Cavalry Plate (level 32)', 718278): {'DR 30/Chaotic': ('DR', 'Chaotic', '30')},
    ('Legendary Cavalry Plate (level 36)', 715363): {'DR 30/Chaotic': ('DR', 'Chaotic', '30')},
    ('Epic Full Plate of the Ringleader', 708421): {'DR 15/-': ('DR', '-', '15')},
    ('Drow Outrunner Armor', 708474): {'Quality Proof Against Poison +1': ('Proof Against Poison', 'Quality', '1')},
    ('Legendary Drow Outrunner Armor', 647809): {'Quality Proof Against Poison +2': ('Proof Against Poison', 'Quality', '2')},
    ('Legendary Infested Chainmail', 644166): {'DR 30/Good': ('DR', 'Good', '30')},
    ('Legendary Infested Scalemail', 644167): {'DR 30/Good': ('DR', 'Good', '30')},
    ('Legendary Infested Armor', 632492): {'DR 30/Good': ('DR', 'Good', '30')},
    ('Epic Infested Armor', 630187): {'DR 15/Good': ('DR', 'Good', '15')},
    ("Elocator's Habiliment", 708498): {'Displacement — 5 Charges (Recharged/Day:2)': ('Displacement clicky', 'Bool', 1), 'Attack Bonus +2': ('Accuracy', 'Competence', '2')},
    ("Epic Stinkpelt's Hide", 630478): {'Cloudkill — 2 Charges': ('Cloudkill clicky', 'Bool', 1)},
    ('Docent of Insight', 629554): {'Quality Armor Bonus +2': ('Armor Class', 'Quality', '2')},
    ('Epic Docent of Insight', 629993): {'Quality Armor Bonus +4': ('Armor Class', 'Quality', '4')},
    ("Emissary's Stone", 652062): {'Quality Stunning +1': ('Stunning', 'Quality', '1')},
    ("Legendary Emissary's Stone", 652063): {'Quality Stunning +3': ('Stunning', 'Quality', '3')},
    ('Epic Coronach', 699587): {'Coronach': ('Coronach', 'Bool', 1)},
    ('Knives Eternal', 699631): {'Spike Guard': ('Spike Guard', 'Bool', 1)},
    ('Necronomicannon', 676775): {'Ghostly': ('Ghostly', 'Bool', 1), 'Trap the Soul': ('Trap the Soul', 'Bool', 1)},
    ('Legendary Necronomicannon', 722687): {'Ghostly': ('Ghostly', 'Bool', 1), 'Legendary Trap the Soul': ('Legendary Trap the Soul', 'Bool', 1)},
    ('Machination of Madness', 690653): {'Taint of Chaos': ('Taint of Chaos', 'Bool', 1), 'Rune Arm Charge Rate: 30%': ('Rune Arm Charge Rate', 'Enhancement', '30')},
    ('Echo of the Wand of Orcus', 714124): {'Legendary Negation': ('Legendary Negation', 'Bool', 1)},
    ('Spiral, the Voice of the Elements', 654048): {'Elemental Spiral': ('Elemental Spiral', 'Bool', 1)},
    ("The Inferno's Demands", 690211): {'Keen': ('Keen', 'Bool', 1), 'Fire Vulnerability': ('Fire Vulnerability', 'Bool', 1)},
    ("The Inferno's Desire", 672490): {'Mind Tear': ('Mind Tear', 'Bool', 1)},
    ("Lindal's Mighty Belt", 633258): {'Extra Lay on Hands 3': ('Extra Lay on Hands', None, '3'), 'Extra Smites 3': ('Smite Evil Charges', 'Untyped', '3')},
    ('Tattered Scrolls of the Broken One', 681153): {'Sacred +13': ('Turn Undead', 'Enhancement', '13')},
    ("Legendary Cloak of the City's Champion", 640703): {'Extra Smites 2': ('Smite Evil Charges', 'Untyped', '2')},
    ('Page Regalia: Exiled Tactica', 681175): {'Undying +270': ('Undying', 'Enhancement', '270')},
    ('Entropic Heartstone', 629812): {'Required Trait: Chaotic (UMD: 0)': ('Required Trait: Chaotic (UMD', None, '0'), '+5 Enhancement Bonus': ('Enhancement Bonus (Armor)', 'Enhancement', '+5'), 'Physical Sheltering +19': ('Physical Sheltering', 'Enhancement', '19'), 'Quality Physical Sheltering +4': ('Physical Sheltering', 'Quality', '4')},
    ('Legendary Entropic Heartstone', 632167): {'Required Trait: Chaotic (UMD: 0)': ('Required Trait: Chaotic (UMD', None, '0'), '+13 Enhancement Bonus': ('Enhancement Bonus (Armor)', 'Enhancement', '+13'), 'Physical Sheltering +33': ('Physical Sheltering', 'Enhancement', '33'), 'Quality Physical Sheltering +8': ('Physical Sheltering', 'Quality', '8')},
    ('Arcane Shard', 628289): {'Efficient Metamagic - Maximize II': ('Efficient Metamagic - Maximize', 'Enhancement', '2')},
    ('Creeping Dust Conduit', 689887): {'Power of Creeping Dust +94': ('Power of Creeping Dust', 'Equipment', '94')},
    ('Legendary Creeping Dust Conduit', 688276): {'Power of Creeping Dust +142': ('Power of Creeping Dust', 'Equipment', '142')},
    ('Legendary Echo of Wave', 722378): {'Legendary Cerulean Wave': ('Legendary Cerulean Wave', 'Bool', 1)},
    ('Reflection of Wave', 654939): {'Paragon Cerulean Wave': ('Paragon Cerulean Wave', 'Bool', 1)},
    ('Staff of the Winter Solstice', 691458): {'Shielded by Moonlight': ('Shielded by Moonlight', 'Bool', 1)},
    ('Staff of the Demonic Resurrector', 699660): {'Blighted Lore +13%': ('Blighted Lore', 'Equipment', '13')},
    ('Legendary Staff of the Demonic Resurrector', 700285): {'Blighted Lore +25%': ('Blighted Lore', 'Equipment', '25')},
    ('Staff of the Summer Solstice', 691457): {"Titania's Warmth": ("Titania's Warmth", 'Bool', 1), 'Purifying Flame Lore +22%': ('Purifying Flame Lore', 'Equipment', '22')},
    ('Immaculate Globe', 631527): {'Stability': ('Stability', 'Bool', 1)},
    ('Epic Immaculate Globe', 630184): {'Permanent Efficacy': ('Permanent Efficacy', 'Bool', 1), 'Superior Stability': ('Superior Stability', 'Bool', 1)},
    ('Legendary Immaculate Globe', 632481): {'Permanent Efficacy': ('Permanent Efficacy', 'Bool', 1), 'Superior Stability': ('Superior Stability', 'Bool', 1)},
    ('Glasses of the Studious Mage', 685181): {'Efficient Metamagic - Empower I': ('Efficient Metamagic - Empower', 'Enhancement', '1')},
    ('Legendary Glasses of the Studious Mage', 710245): {'Efficient Metamagic - Empower II': ('Efficient Metamagic - Empower', 'Enhancement', '2')},
    ('Goggles of Perception', 631182): {'Attack Bonus +2': ('Accuracy', 'Competence', '2')},
    ("Baphomet's Reign", 700300): {"Legendary Conditioning +15%": ("False Life (%)", "Legendary", "15")},
    ("Black Pearl Ring", 628574): {"Frozen Depths Lore +22%": ("Frozen Depths Lore", "Equipment", "22")},
    ("Ring of Thelis", 634268): {"Efficient Metamagic - Empower II": ("Efficient Metamagic - Empower", "Enhancement", "2")},
    ("Tumbleweed", 635625): {"Attack Bonus +2": ("Accuracy", "Competence", "2")},
    ("Boots of Blessed Travels", 628666): {"Quality Armor Mastery +2": ("Armor Mastery", "Quality", "2"),
                                           "Freedom of Movement": ("Freedom of Movement", "Bool", 1)},
    ("Bugkickers", 685052): {"Enhanced Ki +1": ("Ki", "Untyped", "1"), "Crippling": ("Crippling", "Bool", 1)},
    ("Legendary Bugkickers", 703079): {"Enhanced Ki +5": ("Ki", "Untyped", "5"), "Crippling": ("Crippling", "Bool", 1)},
    ("Knife Toed Boots", 631667): {"Thorn Guard +4": ("Thorn Guard", None, "4")},
    ("Knife Toed Boots", 741850): {"Thorn Guard +4": ("Thorn Guard", None, "4")},
    ("Legendary Knife Toed Boots", 632514): {"Thorn Guard +6": ("Thorn Guard", None, "6")},
    ("Legendary Knife Toed Boots", 741842): {"Thorn Guard +6": ("Thorn Guard", None, "6")},
    ("Epic Headman's Hood", 630153): {"Blood Rage": ("Blood Rage", "Bool", 1)},
    ("Helm of the Artblade", 685230): {"Power of Creeping Dust +87": ("Power of Creeping Dust", "Equipment", "87")},
    ("Legendary Helm of the Artblade", 685368): {"Power of Creeping Dust +156": ("Power of Creeping Dust", "Equipment", "156")},
    ("Plume of Adherence", 633996): {"Efficient Metamagic - Maximize I": ("Efficient Metamagic - Maximize", "Enhancement", "1")},
    ("Wallwatch Circlet", 635751): {"Tendon Slice +6": ("Tendon Slice", "Untyped", "6")},
    ("Legendary Wallwatch Circlet", 633161): {"Tendon Slice +10": ("Tendon Slice", "Untyped", "10")},
    ("Purple Chiton Pouch", 707336): {"Power in Pact +1": ("Power in Pact", "Enhancement", "1")},
    ("Legendary Purple Chiton Pouch", 707321): {"Power in Pact +3": ("Power in Pact", "Enhancement", "3")},
    ("Shard of Xoriat", 634625): {"Summon Xoriat Horror — 3 Charges": ("Summon Xoriat Horror clicky", "Bool", 1)},
    ("Demogorgon's Reign", 703543): {"Curse Absorption - 10 Charges (Recharged/Day: 10)": ("Curse Absorption clicky", "Bool", 1)},
    ("Legendary Fragment of a Flayed Mind", 632301): {"Enhanced Ki +4": ("Ki", "Untyped", "4")},
    ("Legendary Corroded Iron Figurine", 691883): {"Insightful Stunning +6": ("Stunning", "Insight", "6")},
    ("Adherent's Pendant", 628161): {"Required Class: Paladin (UMD: 0)": ("Required Class: Paladin (UMD", None, "0")},
    ("Epic Adherent's Pendant", 629817): {"Required Class: Paladin (UMD: 16)": ("Required Class: Paladin (UMD", None, "16")},
    ("Sign of Xoriat", 634749): {"Required Trait: Chaotic (UMD: 20)": ("Required Trait: Chaotic (UMD", None, "20"),
                                 "Shout — 3 Charges": ("Shout clicky", "Bool", 1)},
    ("Conduit of the Soul", 629110): {"Lesser Divine Augmentation IX": ("Lesser Divine Augmentation", None, "9")},
    ("Legendary Conduit of the Soul", 631977): {"Divine Augmentation IX": ("Divine Augmentation", "Untyped", "9")},
    ("Elder's Focus", 629716): {"Efficient Metamagic - Extend I": ("Efficient Metamagic - Extend", "Enhancement", "1")},
    ("Chains of Yeenoghu", 699244): {"Blood Rage": ("Blood Rage", "Bool", 1)},
    ("Epic Locus of Vol", 693990): {label: (label, "Bool", 1) for label in ("Taint of Evil", "Fearsome", "Blood Rage", "Manslayer")},
}


# Unconditional first-line implements observed on these individual item pages.
_FIRST_IMPLEMENT = {
    690585: ("Sickles", 15), 672977: ("Sickles", 15), 672978: ("Sickles", 18), 691106: ("Sickles", 33),
    678601: ("Long Swords", 13), 678635: ("Long Swords", 33),
    640343: ("Long Bows", 20), 720054: ("Long Bows", 30),
    649948: ("War Hammers", 15), 649254: ("War Hammers", 21),
    629663: ("Clubs", 21), 633431: ("Clubs", 32), 665376: ("Clubs", 34),
    714344: ("Clubs", 35), 627668: ("Heavy Maces", 3), 627676: ("Quarterstaffs", 3),
    699661: ("Great Clubs", 11), 700286: ("Great Clubs", 35), 744104: ("Long Swords", 33),
    693680: ("Great Clubs", 15), 666294: ("Heavy Crossbows", 30),
    631308: ("Heavy Picks", 29), 672535: ("Kukris", 29),
    722368: ("Light Maces", 28), 633536: ("Light Maces", 29),
    691105: ("Repeating Heavy Crossbows", 33), 631504: ("Orbs", 29),
    701975: ("Clubs", 11), 701999: ("Clubs", 35),
}

_WEAPON_PREFIX = {
    714124: (35, 16), 654048: (28, 15), 690211: (29, 15), 672490: (29, 15),
    628289: (15, 5), 689887: (15, 5), 688276: (29, 15), 722378: (29, 15),
    700285: (35, 16), 645956: (30, 15), 654939: (29, 15), 699660: (11, 5),
    691457: (29, 15), 691458: (29, 15),
}
_ZERO_SHIELD_ORBS = {707886, 681162, 631504, 630184, 700642, 700643, 631527, 632481}
_FALSE_LIFE_RANKS = {"Lesser False Life": 5, "Greater False Life": 30, "Superior False Life": 40}


def shadow_retained_prefix(row, grants):
    """The activation has its own owner. The historical carrier spells Lore as its rank."""
    ml, name = row["ml"], row["name"]
    kind = {"Docents": "Docent", "Cloth armor": "Robe"}[row["type"]]
    charges, roman, rank, false_life = {12: (2, "IV", 4, "Improved False Life"),
                                      16: (3, "V", 5, "Greater False Life"),
                                      20: (5, "VI", 6, "Superior False Life"),
                                      24: (5, "VI", 6, "Superior False Life")}[ml]
    expected_name = f"{'Epic ' if ml >= 20 else ''}{kind} of Shadow (level {ml})"
    activation = f"Nightshield — {charges} Charges" + (" (Recharged/Day:3)" if ml == 16 else "")
    with SHARD.with_name("fixed_activated_effects.csv").open(newline="") as stream:
        anchors = [a for a in csv.DictReader(stream) if a["item_path"] == row["url"]]
    fields = ("catalog_name", "item_revision", "ml", "category", "slot", "effect", "printed",
              "uses_per_day", "position", "copies")
    expected = (name, str(row["item_revision"]), str(ml),row["type"], "Armor", "Nightshield clicky",
                "Nightshield", str(charges), "0", "1")
    path = SHARD.with_name("roman_element_lore.json")
    entry = dict(stat="Void Lore", numeral=roman, **{"from": str(rank), "to": str(rank+10)},
                 category=f"Category:Void Lore {roman} items")
    if (name != expected_name or row["url"] != "/page/Item:" + name.replace(" ", "_")
            or row.get("effect_revision") != 718160 or row["lines"][0] != activation
            or row["lines"][2:4] != [f"Void Lore {roman}", false_life]
            or len(anchors) != 1 or tuple(anchors[0][k] for k in fields) != expected
            or _lore_members(path, path.stat().st_mtime_ns).get(name) != [entry]
            or grants[1:2] != [["Negative Lore", "Equipment", rank+10]]):
        raise ValueError(f"{name}: changed Shadow activation, Lore or False Life")
    hp = {"Improved False Life": 20, **_FALSE_LIFE_RANKS}[false_life]
    return {f"Void Lore {roman}": ("Negative Lore", "Equipment", str(rank)),
            false_life: ("False Life", "Enhancement", str(hp))}


def _dazing_rank_receipt():
    with SHARD.with_name("affix_tooltip.json").open() as stream:
        return json.load(stream)["harvested"]["Dazing"]


# Direct item tooltips establish the rank of each hit or critical-hit proc.
# The legacy Bool grant records its presence. Rank and trigger stay in the receipt.
_BUG_KILLER_RANKS = {
    667648: (5, 2), 667654: (10, 3), 667663: (15, 4),
    667669: (20, 4), 667675: (25, 5), 667687: (30, 6),
}

_SERIES_WEAPON_LINES = {
    672709: ("Rapiers", 14, "Turbulent Burst", "Treason", "Metalline", "Aligned"),
    672640: ("Rapiers", 15, "Piercing 3"),
    672748: ("Scimitars", 16, "Peals of Thunder", "Cloudburst"),
    700638: ("Scimitars", 26, "Greater Evil Outsider Bane"),
    713487: ("Short Swords", 3, "Shattermantle", "Bewildering 1"),
    672851: ("Short Swords", 33, "Flamescale"),
    743834: ("Great Swords", 11, "Wild Frenzy +50", "Bleeding 3", "Unbalancing"),
    629814: ("Short Swords", 16, "Poison Blast 4"),
    640352: ("Short Swords", 20, "Poison Blast 4"),
    633584: ("Morningstars", 2, "Bodyfeeder"),
    634732: ("Morningstars", 8, "Shrieking"),
    699528: ("Handwraps", 27, "Deadly +10"),
    672478: ("Kamas", 8, "Absolute Law", "Cold Resistance +30"),
    666239: ("Great Crossbows", 33, "Meltscale", "Lingering Acidic Burn"),
    633523: ("Great Clubs", 4, "Proficiency: Greatclub", "Screaming"),
    672353: ("Handwraps", 8, "Flaming Burst", "Reflex Save +4"),
    672352: ("Handwraps", 6, "Vicious", "Ribcracker III"),
    666220: ("Great Crossbows", 13, "Deception III", "Eldritch III", "Vorpal", "Stealth Strike"),
    666232: ("Great Crossbows", 28, "Deception IX", "Eldritch VI", "Sovereign Vorpal", "Stealth Strike"),
    630979: ("Great Swords", 15, "True Law", "Bloodletter IV"),
    **{revision: ("Throwing Daggers", ml, *((f"Vermin Bane {rank}",) * 4), "Returning")
       for revision, (ml, rank) in _BUG_KILLER_RANKS.items()},
    678012: ('Short Swords', 4, 'Keen'),
    672812: ('Short Swords', 2, 'Flaming'),
    672713: ('Scimitars', 2, 'Flaming'),
    672635: ('Rapiers', 2, 'Flaming'),
    672436: ('Kamas', 2, 'Flaming'),
    672410: ('Handwraps', 2, 'Flaming'),
    627666: ('Great Swords', 2, 'Flaming'),
    672417: ("Handwraps", 18, "Phantasmal Killer — 3 Charges", "Acid Burst", "Acid Blast",
             "Thaarak Corrosion", "Nightmares", "Inherent Acid Resistance - 10"),
    641211: ('Morningstars', 29, 'Impact'),
    687382: ('Scimitars', 28, 'Identity Crisis', 'Keen'),
    678009: ('Short Swords', 14, 'Hemorrhaging', 'Keen'),
    672344: ("Handwraps", 20, "Animal Bane 4", "Feeding 20"),
    672375: ("Handwraps", 30, "Animal Bane 6", "Feeding 30"),
    683275: ("Handwraps", 10, "Chilling 3", "Freezing 7"),
    683276: ("Handwraps", 34, "Chilling 7", "Freezing 16"),
    672469: ("Kamas", 29, "Unholy 6", "Keen"),
    672482: ("Kamas", 15, "Unholy 4", "Keen"),
    672471: ("Kamas", 29, "Coruscating 6", "Keen"),
    672484: ("Kamas", 15, "Coruscating 4", "Keen"),
    672476: ("Kamas", 2, "Electrifying 2"),
    668179: ('Darts', 4, 'Slowburst', 'Entangling Yarn', 'Impactful 2', 'Bludgeoning 2', 'Returning'),
    668225: ('Darts', 32, 'Legendary Slowburst', 'Legendary Entangling Yarn', 'Impactful 6', 'Bludgeoning 6', 'Returning'),
    713315: ('Darts', 30, 'Brilliance of the Shattered Sun', 'Ghostbane 6', 'Flaming Blast 6', 'Good Blast 6', 'Returning'),
    666207: ('Great Crossbows', 7, 'Cursespewing', 'Aligned', 'Ghost Touch'),
    666249: ('Great Crossbows', 31, 'Legendary Cursespewing', 'Aligned', 'Ghost Touch'),
    635243: ('Falchions', 29, 'Harnessed Lightning', 'Keen'),
    640436: ('Great Clubs', 20, 'Greater Regeneration', 'Anarchic Burst 4', 'Icy Blast 4', 'Impact'),
    635690: ('Falchions', 12, 'Bleeding 3', 'Humanoid Bane 3', 'Bodyfeeder'),
    632580: ('Falchions', 31, 'Bleeding 6', 'Humanoid Bane 6', 'Feeding 30'),
    668219: ('Darts', 30, 'Bleeding 6', 'Tidal 6', 'Crushing Tsunami', 'Ghostbane 6', 'Concentrated Corrosive Salt', 'Returning'),
    628973: ('Bastard Swords', 5, 'Electrifying 2'),
    700640: ('Bastard Swords', 26, 'Greater Human Bane'),
    683319: ('Dwarven War Axes', 10, 'Acidic 3'),
    683321: ('Dwarven War Axes', 34, 'Acidic 7'),
    633717: ('Falchions', 8, 'Keen'),
    649867: ('Falchions', 12, 'Screaming'),
    649866: ('Falchions', 13, 'Screaming'),
    649870: ('Falchions', 14, 'Shrieking 2'),
    649883: ('Falchions', 25, 'Wailing', 'Cacophony'),
    628396: ('Dwarven War Axes', 14, 'Life-Devouring', 'Strength Sapping', 'Weakening', 'Incite +15%'),
    668202: ('Darts', 20, 'Returning', 'Flaming'),
    700633: ('Bastard Swords', 7, 'Lesser Human Bane', 'Hemorrhaging'),
    700619: ('Great Crossbows', 26, 'Greater Human Bane', 'Heartseeker VI', 'Frostbite'),
    700630: ('Great Crossbows', 7, 'Lesser Human Bane', 'Heartseeker I', 'Frostbite'),
    670766: ('Great Crossbows', 34, 'Legendary Paralysis'),
    666233: ('Great Crossbows', 28, 'Identity Crisis'),
    679489: ('Falchions', 33, 'Flamescale'),
    649877: ('Falchions', 23, 'Shrieking 2', 'Cacophony'),
    649879: ('Falchions', 24, 'Shrieking 2', 'Cacophony'),
    699181: ('Dwarven War Axes', 11, 'Coruscating 3', 'Blazing 7', 'Sunburst 45', 'Limb Chopper'),
    699983: ('Dwarven War Axes', 35, 'Coruscating 7', 'Blazing 16', 'Sunburst 117', 'Limb Chopper'),
    713466: ('Great Clubs', 7, 'Anarchic 2', 'Chilling 2'),
    640346: ('Bastard Swords', 20, 'Keen', 'Destruction', 'Shocking Blast 4'),
    640319: ('Bastard Swords', 30, 'Keen', 'Improved Destruction', 'Shocking Blast 6'),
    672555: ('Light Hammers', 5, 'Negative Energy Absorption +16%', 'Negative Resistance +14', 'Blazing 5', 'Coruscating 2'),
    672550: ('Light Hammers', 10, 'Negative Energy Absorption +20%', 'Negative Resistance +21', 'Blazing 7', 'Coruscating 3'),
    672551: ('Light Hammers', 15, 'Negative Energy Absorption +24%', 'Negative Resistance +29', 'Blazing 9', 'Coruscating 4'),
    672552: ('Light Hammers', 20, 'Negative Energy Absorption +27%', 'Negative Resistance +36', 'Blazing 10', 'Coruscating 4'),
    672553: ('Light Hammers', 25, 'Negative Energy Absorption +31%', 'Negative Resistance +44', 'Blazing 12', 'Coruscating 5'),
    672554: ('Light Hammers', 30, 'Negative Energy Absorption +35%', 'Negative Resistance +51', 'Blazing 14', 'Coruscating 6'),
    742747: ('Scimitars', 10, 'Flameblade', 'Fiery 3', 'Flaming Blast 3'),
    742748: ('Scimitars', 15, 'Flameblade', 'Fiery 4', 'Flaming Blast 4'),
    742749: ('Scimitars', 20, 'Flameblade', 'Fiery 4', 'Flaming Blast 4'),
    742750: ('Scimitars', 25, 'Flameblade', 'Fiery 5', 'Flaming Blast 5'),
    742751: ('Scimitars', 30, 'Flameblade', 'Fiery 9', 'Flaming Blast 9'),
    707096: ('Scimitars', 10, 'Thornblade', 'Acidic 3', 'Poison Blast 3'),
    707097: ('Scimitars', 15, 'Thornblade', 'Acidic 4', 'Poison Blast 4'),
    707098: ('Scimitars', 20, 'Thornblade', 'Acidic 4', 'Poison Blast 4'),
    707099: ('Scimitars', 25, 'Thornblade', 'Acidic 5', 'Poison Blast 5'),
    707100: ('Scimitars', 30, 'Thornblade', 'Acidic 6', 'Poison Blast 6'),
    744183: ('Short Swords', 10, 'Shadowblade', 'Impactful 3', 'Force Blast 3'),
    744184: ('Short Swords', 15, 'Shadowblade', 'Impactful 4', 'Force Blast 4'),
    744185: ('Short Swords', 20, 'Shadowblade', 'Impactful 4', 'Force Blast 4'),
    744186: ('Short Swords', 25, 'Shadowblade', 'Impactful 5', 'Force Blast 5'),
    744187: ('Short Swords', 30, 'Shadowblade', 'Impactful 6', 'Force Blast 6'),
}


# Shield Bonus comes from the infobox and precedes the first enchantment in the export.
# Each tuple binds the minimum level, shield AC, enhancement and Ghostbane rank.
_SPECTRE_BUCKLERS = {
    722692: (4, 3, 2, 2), 722693: (8, 4, 3, 2), 722694: (12, 5, 4, 3),
    722695: (16, 7, 5, 4), 722696: (20, 8, 6, 4), 722697: (24, 9, 7, 5),
    722698: (28, 14, 12, 6), 722690: (32, 15, 13, 6), 722691: (36, 17, 15, 7),
}


_INDIVIDUAL_WEAPON_PREFIXES = {
    666384: ("Repeating Heavy Crossbows", 14, "Poison IV", "Doubleshot 5%", "Keen"),
    666386: ("Repeating Heavy Crossbows", 15, "Poison V", "Doubleshot 5%", "Keen"),
    666391: ("Repeating Heavy Crossbows", 16, "Poison V", "Doubleshot 6%", "Keen"),
    666402: ("Repeating Heavy Crossbows", 25, "Poison VII", "Doubleshot 8%", "Keen"),
    666403: ("Repeating Heavy Crossbows", 26, "Poison VIII", "Doubleshot 8%", "Keen"),
    666404: ("Repeating Heavy Crossbows", 27, "Poison VIII", "Doubleshot 9%", "Keen"),
    627686: ("Great Axes", 4, "+2 Enhancement Bonus", "Shock"),
    627665: ("Great Axes", 2, "+1 Enhancement Bonus", "Flaming"),
    629305: ("Great Clubs", 7, "Dampened", "+2 Enhancement Bonus"),
    672659: ('Rapiers', 1, 'Masterwork', 'Fire Touch'),
    666433: ('Repeating Light Crossbows', 1, 'Masterwork', 'Fire Touch'),
    629772: ('Short Bows', 1, 'Masterwork', 'Fire Touch'),
    672919: ('Sickles', 1, 'Masterwork', 'Fire Touch'),
    666426: ('Repeating Heavy Crossbows', 33, '+15 Enhancement Bonus'),
    668705: ('Repeating Light Crossbows', 4, '+2 Enhancement Bonus', 'Flaming Blast 2'),
    666478: ('Repeating Light Crossbows', 33, '+15 Enhancement Bonus', 'Dripping with Magma'),
    744112: ('Repeating Light Crossbows', 33, '+15 Enhancement Bonus', 'Dripping with Magma'),
    672981: ('Sickles', 33, '+15 Enhancement Bonus'),
    672657: ('Throwing Axes', 6, '+3 Enhancement Bonus'),
    629766: ("Heavy Maces", 1, "Masterwork", "Fire Touch"),
    632583: ("Heavy Picks", 31, "+15 Enhancement Bonus", "Overwhelming Shockwave", "Reverberating 6"),
    654107: ("Khopeshes", 28, "+15 Enhancement Bonus", "Fetters of Unreality", "Crippling Flames", "Hemorrhaging"),
    742535: ("Kukris", 20, "+6 Enhancement Bonus", "Improved Deception +17"),
    672505: ("Kukris", 5, "+1 Enhancement Bonus", "Deception"),
    700102: ('Repeating Heavy Crossbows', 11, '+5 Enhancement Bonus', 'Fiery 3', 'Toxic 7', 'Disintegrate 2'),
    683315: ('Throwing Axes', 10, '+5 Enhancement Bonus', 'Electrifying 3', 'Jolting 7', 'Limb Chopper', "Dragon's Edge 3", 'Returning'),
    742054: ('Light Hammers', 25, '+7 Enhancement Bonus', 'Ooze Bane 5', 'Bludgeoning 5', 'Smashing 12'),
    667627: ('Throwing Hammers', 27, 'Returning', '+10 Enhancement Bonus', 'Aligned'),
    707037: ('Shurikens', 11, '+5 Enhancement Bonus', 'Unholy 3', 'Crushing 7', 'Disintegrate 2', 'Vampirism 1', 'Returning'),
    668737: ('Shurikens', 28, '+12 Enhancement Bonus', 'Returning'),
    701508: ('Khopeshes', 11, '+5 Enhancement Bonus', 'Slashing 3', 'Gashing 7'),
    629704: ('War Hammers', 9, '+3 Enhancement Bonus', 'Whelming Shockwave', 'Blunt Trauma', 'Lesser Boneshatter', 'Giant Bane 3'),
    678686: ('Heavy Picks', 27, '+15 Enhancement Bonus', 'Entropic 6', 'Maiming 6', 'Armor-Piercing 19%'),
    668708: ('Repeating Heavy Crossbows', 20, '+6 Enhancement Bonus', 'Flamebitten', 'Flaming Blast 4'),
    713339: ('Throwing Daggers', 20, '+9 Enhancement Bonus', 'Poisonous 4'),
    672348: ('Handwraps', 28, '+12 Enhancement Bonus', 'Holy VI', 'Solar VI', 'Impact'),
    631408: ('Heavy Maces', 28, '+15 Enhancement Bonus', 'Maiming 6', 'Impact', 'Doublestrike 15%'),
    672364: ('Handwraps', 15, 'Spiked', '+4 Enhancement Bonus', 'Bleed'),
    672365: ('Handwraps', 16, 'Spiked', '+5 Enhancement Bonus', 'Bleed'),
    672366: ('Handwraps', 17, 'Spiked', '+5 Enhancement Bonus', 'Hemorrhaging'),
    687101: ('Throwing Axes', 34, '+15 Enhancement Bonus', 'Electrifying 7', 'Jolting 16', 'Limb Chopper', "Dragon's Edge 7", 'Returning'),
    631808: ('Heavy Maces', 29, '+15 Enhancement Bonus', 'Reverberating 6'),
    632152: ('War Hammers', 29, '+15 Enhancement Bonus', 'Legendary Whelming Shockwave', 'Blunt Trauma', 'Bonesplitter', 'Giant Bane 6'),
    632168: ('Short Swords', 30, '+15 Enhancement Bonus', 'Poison Blast 6', 'Legendary Paralysis', 'Armor-Piercing 21%'),
    668710: ('Repeating Heavy Crossbows', 30, '+15 Enhancement Bonus', 'Flamebitten', 'Flaming Blast 6'),
    743659: ('Kukris', 30, '+15 Enhancement Bonus', 'Improved Deception +20', 'Utter Disintegration', 'Legendary Paralysis'),
    666477: ('Repeating Light Crossbows', 33, '+15 Enhancement Bonus', 'Force Blast 7', 'Impactful 7', 'Sovereign Vorpal', 'Entropic 7'),
    683736: ('Rapiers', 34, '+15 Enhancement Bonus', 'Electrifying 7', 'Jolting 16', 'Heartseeker VI'),
    641213: ('Morningstars', 29, '+15 Enhancement Bonus', 'Fiery 6', 'Coruscating 6', 'Aligned'),
    672470: ('Kamas', 29, '+15 Enhancement Bonus', 'Negativity 6', 'Keen'),
    672472: ('Kamas', 29, '+15 Enhancement Bonus', 'Holy 6', 'Keen', 'Axiomatic 6'),
    683739: ('Khopeshes', 34, '+15 Enhancement Bonus', 'Chilling 7', 'Freezing 16'),
    668706: ('Repeating Light Crossbows', 23, '+7 Enhancement Bonus'),
    668754: ('Shurikens', 33, '+15 Enhancement Bonus', 'Dripping with Magma'),
    633954: ('Heavy Maces', 14, '+5 Enhancement Bonus', 'Sun Burst', 'Righteous', 'Coruscating 2'),
    668741: ('Shurikens', 29, '+15 Enhancement Bonus'),
    683741: ('Rapiers', 10, '+5 Enhancement Bonus', 'Electrifying 3', 'Jolting 7', 'Heartseeker III'),
    672578: ('Light Hammers', 28, '+15 Enhancement Bonus', 'Impactful 6', 'Bludgeoning 6', 'Reverberating 6'),
    677122: ('Repeating Light Crossbows', 21, '+6 Enhancement Bonus', 'Nightshade Venom'),
    668738: ('Shurikens', 28, '+15 Enhancement Bonus'),
    641214: ('Morningstars', 15, '+5 Enhancement Bonus', 'Fiery 4', 'Coruscating 4', 'Aligned'),
    672483: ('Kamas', 15, '+5 Enhancement Bonus', 'Negativity 4', 'Keen'),
    672485: ('Kamas', 15, '+5 Enhancement Bonus', 'Holy 4', 'Keen', 'Axiomatic 4'),
    667157: ('Heavy Crossbows', 29, '+15 Enhancement Bonus'),
    722370: ('Kukris', 29, '+15 Enhancement Bonus'),
    635693: ('Heavy Picks', 12, '+5 Enhancement Bonus', 'Sonic Blast 3', 'Reverberating 3'),
    683738: ('Khopeshes', 10, '+5 Enhancement Bonus', 'Chilling 3', 'Freezing 7'),
    634126: ('Mauls', 12, 'Upgradeable - Tier 1', '+3 Enhancement Bonus', 'Stunning +6', 'Animal Bane', 'Unbalancing'),
    634127: ('Mauls', 16, 'Upgradeable - Tier 1', '+4 Enhancement Bonus', 'Stunning +8', 'Greater Animal Bane', 'Unbalancing', 'Staggering Blow'),
    630305: ('Mauls', 20, 'Upgradeable - Tier 1', '+5 Enhancement Bonus', 'Stunning +8', 'Greater Animal Bane', 'Unbalancing', 'Staggering Blow'),
    630306: ('Mauls', 24, 'Upgradeable - Tier 1', '+6 Enhancement Bonus', 'Stunning +12', 'Greater Animal Bane', 'Unbalancing', 'Staggering Blow'),
    649978: ('Great Swords', 24, 'Silver, Alchemical', '+7 Enhancement Bonus', 'Keen'),
    649983: ('Great Swords', 25, 'Silver, Alchemical', '+8 Enhancement Bonus', 'Keen'),
    649979: ('Great Swords', 26, 'Silver, Alchemical', '+8 Enhancement Bonus', 'Keen'),
    668211: ("Darts", 27, "Returning"),
    683312: ("Great Axes", 10, "+5 Enhancement Bonus", "Poisonous 3", "Toxic 7", "Limb Chopper"),
    683313: ("Great Axes", 34, "+15 Enhancement Bonus", "Poisonous 7", "Toxic 16", "Limb Chopper"),
    629765: ("Great Axes", 1, "Masterwork", "Fire Touch"),
    741929: ("Battle Axes", 20, "+6 Enhancement Bonus", "Keen"),
    645952: ("Battle Axes", 30, "Jerky — 3 Charges", "+15 Enhancement Bonus", "Keen"),
    635677: ("Battle Axes", 29, "+15 Enhancement Bonus"),
}


def _mad_brew_quicken(item, receipt, row, tail, *, legendary):
    revision, level, first, insight, rank = (711508, 35, 13, 6, 2) if legendary else (707241, 11, 4, 2, 1)
    name = "Legendary Mad Brew Bottle" if legendary else "Mad Brew Bottle"
    label = "Efficient Metamagic - Quicken " + ("II" if legendary else "I")
    grants = [["Conjuration Focus", "Equipment", first], ["Conjuration Focus", "Insight", insight]]
    if (item["name"] != name or row["url"] != "/page/Item:" + name.replace(" ", "_")
            or (row["type"], row["slot"], row["ml"]) != ("Neck items", "Necklace", level)
            or receipt.get("revid") != revision or receipt.get("unread") or receipt["affixes"] != grants
            or row["prefix" if legendary else "lines"] != [
                f"Conjuration Focus +{first}", f"Insightful Conjuration Focus +{insight}", label]
            or row["positions" if legendary else "coordinates"] != [[0, 0, 0], [1, 1, 1], [2, 2, 2]]
            or row.get("metamagic_receipt") != {"discount_sp": rank, "stated_bonus_type": None} or tail):
        raise ValueError(f"{item['name']}: changed Mad Brew Bottle Quicken source or ownership")
    # Enhancement is the existing internal rank carrier, not a type claimed by the tooltip.
    return label, ["Efficient Metamagic - Quicken", "Enhancement", rank]


def passive_item_carrier(item, receipt, row):
    name = item["name"]
    first_implement = _FIRST_IMPLEMENT.get(row["item_revision"]) if row else None
    implement_domain = first_implement and (row["type"], row["slot"]) == (
        first_implement[0], "Offhand" if first_implement[0] == "Orbs" else "Weapon")
    series = _SERIES_WEAPON_LINES.get(row["item_revision"]) if row else None
    direct_weapon = _INDIVIDUAL_WEAPON_PREFIXES.get(row["item_revision"]) if row else None
    if (not row or row["name"] != name or receipt.get("revid") != row["item_revision"] or receipt.get("unread")
            or not direct_weapon and not series and not implement_domain and (row["type"], row["slot"]) not in (("Long Bows", "Weapon"), ("Hand items", "Gloves"), ("Orbs", "Offhand"), ("Neck items", "Necklace"), ("Head items", "Helm"), ("Trinket items", "Trinket"), ("Feet items", "Boots"), ("Finger items", "Ring"), ("Quarterstaffs", "Weapon"), ("Eye items", "Goggles"), ("Docents", "Armor"), ("Cloth armor", "Armor"), ("Clubs", "Weapon"), ("Kamas", "Weapon"), ("Rune Arms", "Offhand"), ("Waist items", "Belt"), ("Wrist items", "Bracers"), ("Back items", "Cloak"), ("Light armor", "Armor"), ("Medium armor", "Armor"), ("Heavy armor", "Armor"), ("Small shields", "Offhand"), ("Large shields", "Offhand"), ("Tower shields", "Offhand"), ("Bucklers", "Offhand"), ("Daggers", "Weapon"), ("Mauls", "Weapon"), ("Long Swords", "Weapon"))
            or any(key in item and row[key] != item[key] for key in ("ml", "url", "type", "slot"))):
        raise ValueError(f"{name}: passive item receipt or identity changed")
    tail = item["affixes"]
    grants = receipt["affixes"]
    output, coords = [], []
    raw_index = typed = 0
    retained = dict(_PASSIVE_RETAINED)
    retained.update(_ITEM_PREFIXES.get((name, row["item_revision"]), {}))
    ranked = {}
    revision = row["item_revision"]
    if revision in (628659, 708258):
        book = revision == 628659
        label = "Efficient Metamagic - Empower Healing II"
        (host, domain, slot, ml, position) = (("Book of Amaunator", "Trinket items", "Trinket", 15, 0) if book else
            ("Breastplate of the Shining Sun", "Medium armor", "Armor", 20, 2))
        lines = ([label, "Exceptional Healing Amplification +20"] if book else
                 ["+6 Enhancement Bonus", "Resistance +6", label, "Vitality +20"])
        original = ([["Healing Amplification", "Exceptional", 20]] if book else
                    [["Enhancement Bonus (Armor)", "Enhancement", 6], ["Resistance", "Resistance", 6],
                     ["False Life", "Vitality", 20]])
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != (domain, slot, ml)
                or row["lines"] != lines or grants != original or tail
                or row.get("metamagic_receipt") != {"position": position, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Amaunator Empower Healing source or ownership")
        # This is the existing solver representation, not a type printed by the tooltip.
        grant = ["Efficient Metamagic - Empower Healing", "Enhancement", 2]
        grants = [*grants[:position], grant, *grants[position:]]
        ranked[label] = grant
    deathwarden = {
        629365: ("Deathwarden", 10, 3, 2, 1, "I", "Exceptional Devotion +10", "Healing Lore +11%",
                 [["Positive Spell Power", "Exceptional", 10], ["Healing Lore", "Equipment", 11]]),
        632042: ("Legendary Deathwarden", 29, 2, 1, 2, "II", "Exceptional Devotion +15", "Healing Lore +21%",
                 [["Healing Lore", "Equipment", 21], ["Positive Spell Power", "Exceptional", 15]]),
    }.get(revision)
    if deathwarden:
        host, ml, position, at, discount, numeral, devotion, lore, preexisting = deathwarden
        label = f"Efficient Metamagic - Empower Healing {numeral}"
        lines = (["Deathblock", devotion, lore, label] if position == 3 else
                 ["Deathblock", lore, label, devotion])
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Finger items", "Ring", ml)
                or row["lines"] != lines or grants != preexisting or tail
                or row.get("metamagic_receipt") != {
                    "position": position, "discount_sp": discount, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Deathwarden Empower Healing source or ownership")
        # Preserve existing internal rank representation; this is not a claimed bonus type.
        grant = ["Efficient Metamagic - Empower Healing", "Enhancement", discount]
        grants = [*grants[:at], grant, *grants[at:]]
        ranked[label] = grant
    if series:
        domain, level, *labels = series
        if ((row["type"], row["slot"], row["ml"]) != (domain, "Weapon", level)
                or row["lines"][1:] != labels or name not in category_enhancement_hosts()):
            raise ValueError(f"{name}: changed item series, level, rank or order")
        for label in labels:
            if label in ("Life-Devouring", "Strength Sapping", "Wailing", "Slowburst", "Legendary Slowburst", "Brilliance of the Shattered Sun",
                         "Cursespewing", "Legendary Cursespewing", "Harnessed Lightning",
                         "Greater Regeneration", "Crushing Tsunami"):
                retained[label] = (label, "Bool", 1)
            elif label == "Incite +15%":
                ranked[label] = ["Incite", "Enhancement", 15]
            elif label in ("Sunburst 45", "Sunburst 117"):
                retained[label] = ("Sunburst", None, label.split()[1])
            elif label.startswith("Negative Energy Absorption +"):
                retained[label] = ("Negative Energy Absorption", "Enhancement", label.split("+")[1][:-1])
            elif label in ("Heartseeker I", "Heartseeker VI"):
                ranked[label] = ["Heartseeker", "Bool", 1]
            elif label.startswith("Negative Resistance +"):
                ranked[label] = ["Negative Resistance", "Enhancement", int(label.split("+")[1])]
            else:
                ranked[label] = [re.sub(r" [0-9]+$", "", label), "Bool", 1]
    if revision in (676775, 722687):
        del retained["Ghostly"]
        ranked["Ghostly"] = ["Ghostly", "Bool", 1]
    if revision in (672478, 666239, 633523, 672352):
        prefix = series[2]
        retained[prefix] = (prefix, "Bool", 1)
    if revision == 672352:
        ranked["Ribcracker III"] = ["Ribcracker", "Bool", 1]
    if revision == 699528:
        ranked["Deadly +10"] = ["Deadly", "Competence", 10]
    if revision in (666220, 666232):
        retained[series[2]] = ("Deception", None, "3" if revision == 666220 else "9")
        retained[series[3]] = ("Eldritch", None, "3" if revision == 666220 else "6")
    if revision in (628877, 631910):
        retained.pop("Feather Falling")
        ranked["Feather Falling"] = ["Feather Falling", "Bool", 1]
    if revision in (699667, 699150):
        minor = revision == 699667
        retained["Minor Action Boost Enhancement" if minor else "Action Boost Enhancement"] = (
            "Action Boost Charges", "Enhancement", "1" if minor else "3")
        ranked["Jet Propulsion"] = ["Jet Propulsion", "Bool", 1]
    paired = {
        629680: ("Potency", "Equipment", 60, 30), 632142: ("Potency", "Equipment", 98, 49),
        691213: ("Spell Focus Mastery", "Equipment", 7, 3),
        707238: ("Transmutation Focus", "Equipment", 4, 2), 707240: ("Transmutation Focus", "Equipment", 13, 6),
        685090: ("Doublestrike", "Quality", 1, 3), 685294: ("Doublestrike", "Quality", 3, 7),
    }.get(revision)
    if paired:
        stat, base, first, insight = paired
        if grants[:2] != [[stat, base, first], [stat, "Insight", insight]]:
            raise ValueError(f"{name}: changed paired item bonus types or values")
    red_abishai_maximize_sources = {
        690559: ("Ring of the Red Abishai", 5, 29, 14, 3, 1),
        690519: ("Epic Ring of the Red Abishai", 20, 55, 27, 6, 2),
        690540: ("Legendary Ring of the Red Abishai", 30, 75, 37, 9, 2),
    }
    if revision in red_abishai_maximize_sources:
        host, ml, insight, quality, evocation, rank = red_abishai_maximize_sources[revision]
        label = "Efficient Metamagic - Maximize " + ("I" if rank == 1 else "II")
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Finger items", "Ring", ml)
                or row["lines"] != [f"Insightful Combustion +{insight}", f"Quality Combustion +{quality}",
                                    f"Evocation Focus +{evocation}", label]
                or row["coordinates"] != [[0, 0, 0], [1, 1, 1], [2, 2, 2], [3, 3, 3]]
                or grants != [["Fire Spell Power", "Insight", insight], ["Fire Spell Power", "Quality", quality],
                              ["Evocation Focus", "Equipment", evocation]] or tail
                or row.get("metamagic_receipt") != {"position": 3, "rank": rank, "discount_sp": rank * 2,
                                                    "rules_revision": 741329, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Red Abishai Maximize source or ownership")
        # Internal rank carrier only; #1192 applies the exact reduction once.
        retained.pop(label, None)
        grant = ["Efficient Metamagic - Maximize", "Enhancement", rank]
        grants = [*grants, grant]
        ranked[label] = grant
    if revision == 690655:
        label = "Efficient Metamagic - Maximize II"
        if (name != "Mantle of the Deep" or row["url"] != "/page/Item:Mantle_of_the_Deep"
                or (row["type"], row["slot"], row["ml"]) != ("Back items", "Cloak", 15)
                or row["lines"] != [label, "Illusion Focus II"] or row["coordinates"] != [[0, 0, 0], [1, 1, 1]]
                or grants != [["Illusion Focus", "Equipment", 2], ["Feather Falling", "Bool", 1]]
                or tail != [dict(name="Feather Falling", type="Bool", value=1)]
                or row.get("metamagic_receipt") != {"position": 0, "rank": 2, "discount_sp": 4,
                                                    "rules_revision": 741329, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Mantle Maximize source or ownership")
        # Exact internal rank carrier, not a game bonus type. Feather Falling remains a separate raw effect.
        retained.pop(label, None)
        grant = ["Efficient Metamagic - Maximize", "Enhancement", 2]
        grants = [grant, *grants]
        ranked[label] = grant
    vizeran = {
        707244: ("Vizeran's Band", 11, 4, 2, 1, "I"),
        707248: ("Legendary Vizeran's Band", 35, 13, 6, 2, "II"),
    }.get(revision)
    if vizeran:
        host, ml, evocation, insight, rank, numeral = vizeran
        label = "Efficient Metamagic - Maximize " + numeral
        if (name != host or row["url"] != "/page/Item:" + host.replace("'", "%27").replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Finger items", "Ring", ml)
                or row["lines"] != [f"Evocation Focus +{evocation}", f"Insightful Evocation Focus +{insight}", label]
                or row["coordinates"] != [[0, 0, 0], [1, 1, 1], [2, 2, 2]]
                or grants != [["Evocation Focus", "Equipment", evocation], ["Evocation Focus", "Insight", insight]]
                or tail or row.get("metamagic_receipt") != {
                    "position": 2, "rank": rank, "discount_sp": rank * 2, "rules_revision": 741329, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Vizeran Maximize source or ownership")
        # Retain the internal carrier rank. #1192 applies the Wiki discount once.
        retained.pop(label, None)
        grant = ["Efficient Metamagic - Maximize", "Enhancement", rank]
        grants = [*grants, grant]
        ranked[label] = grant
    if revision in (629680, 632142):
        heroic = revision == 629680
        host = "Dusk Lenses" if heroic else "Legendary Dusk Lenses"
        level, potency, insight, maximize = (15, 60, 30, 1) if heroic else (29, 98, 49, 2)
        base = [["Potency", "Equipment", potency], ["Potency", "Insight", insight]]
        labels = ["Efficient Metamagic - Empower II",
                  "Efficient Metamagic - Maximize " + ("I" if heroic else "II")]
        # Preserve the existing internal rank carrier, not a Wiki-stated bonus type.
        compat = [["Efficient Metamagic - Empower", "Enhancement", 2],
                  ["Efficient Metamagic - Maximize", "Enhancement", maximize]]
        rule = {"revision": 741329, "stated_bonus_type": None,
                "discount_sp": {"Empower": 2, "Maximize": 2 * maximize}}
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Eye items", "Goggles", level)
                or row["lines"] != [f"Potency +{potency}", f"Insightful Potency +{insight}", *labels]
                or row.get("metamagic_receipt") != rule or grants != base or tail):
            raise ValueError(f"{name}: changed Dusk Lenses identity, rank, rule or ownership")
        grants = [*grants, *compat]
        ranked.update(zip(labels, compat))
    white_abishai_empower_sources = {
        690560: ("Ring of the White Abishai", 5, 29, 14, 3, 1),
        690520: ("Epic Ring of the White Abishai", 20, 55, 27, 6, 2),
        690541: ("Legendary Ring of the White Abishai", 30, 75, 37, 9, 2),
    }
    if revision in white_abishai_empower_sources:
        host, ml, insight, quality, evocation, rank = white_abishai_empower_sources[revision]
        label = "Efficient Metamagic - Empower " + ("I" if rank == 1 else "II")
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Finger items", "Ring", ml)
                or row["lines"] != [f"Insightful Glaciation +{insight}", f"Quality Glaciation +{quality}",
                                    f"Evocation Focus +{evocation}", label]
                or grants != [["Cold Spell Power", "Insight", insight], ["Cold Spell Power", "Quality", quality],
                              ["Evocation Focus", "Equipment", evocation]] or tail
                or row.get("metamagic_receipt") != {"position": 3, "discount_sp": rank, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed White Abishai Empower source or ownership")
        retained.pop(label, None)
        # Preserve the existing stored rank; the printed discount does not assign a game bonus type.
        grant = ["Efficient Metamagic - Empower", "Enhancement", rank]
        grants = [*grants, grant]
        ranked[label] = grant
    if revision in (685181, 710245):
        heroic = revision == 685181
        name_expected = "Glasses of the Studious Mage" if heroic else "Legendary Glasses of the Studious Mage"
        ml, rank, potency, efficiency, diversion = (13, 1, 27, 5, 11) if heroic else (33, 2, 54, 10, 23)
        label = "Efficient Metamagic - Empower " + ("I" if heroic else "II")
        if (name != name_expected or row["url"] != "/page/Item:" + name_expected.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Eye items", "Goggles", ml)
                or row["lines"] != [label, f"Insightful Potency +{potency}", f"Magical Efficiency {efficiency}%",
                                    f"Mystic Diversion +{diversion}%"]
                or grants != [["Potency", "Insight", potency], ["Mystic Diversion", "Enhancement", diversion]]
                or tail or row.get("metamagic_receipt") != {
                    "position": 0, "discount_sp": rank, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Studious Mage Empower source or ownership")
        # Keep the existing internal rank encoding; the discounts do not claim a stacking type.
        retained.pop(label, None)
        grant = ["Efficient Metamagic - Empower", "Enhancement", rank]
        grants = [grant, *grants]
        ranked[label] = grant
    if revision == 707240:
        literal = "Efficient Metamagic - Enlarge II"
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": {"Enlarge": 2}}
        before = [["Transmutation Focus", "Equipment", 13], ["Transmutation Focus", "Insight", 6]]
        if (name != "Legendary Drow Wizard's Greaves"
                or row["url"] != "/page/Item:Legendary_Drow_Wizard%27s_Greaves"
                or (row["type"], row["slot"], row["ml"]) != ("Feet items", "Boots", 35)
                or row["lines"] != ["Transmutation Focus +13", "Insightful Transmutation Focus +6", literal]
                or row.get("metamagic_receipt") != rule or grants != before or tail):
            raise ValueError(f"{name}: changed Greaves identity, rank, order, rule or ownership")
        # Retain the established engine rank representation, not an asserted Wiki bonus type.
        grant = ["Efficient Metamagic - Enlarge", "Enhancement", 2]
        grants = [*grants, grant]
        ranked[literal] = grant
    if revision == 707238:
        literal = "Efficient Metamagic - Enlarge I"
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": {"Enlarge": 1}}
        before = [["Transmutation Focus", "Equipment", 4], ["Transmutation Focus", "Insight", 2]]
        if (name != "Drow Wizard's Greaves" or row["url"] != "/page/Item:Drow_Wizard%27s_Greaves"
                or (row["type"], row["slot"], row["ml"]) != ("Feet items", "Boots", 11)
                or row["lines"] != ["Transmutation Focus +4", "Insightful Transmutation Focus +2", literal]
                or row.get("metamagic_receipt") != rule or grants != before or tail):
            raise ValueError(f"{name}: changed heroic Greaves rank, receipt, or ownership")
        grant = ["Efficient Metamagic - Enlarge", "Enhancement", 1]
        grants = [*grants, grant]
        ranked[literal] = grant
    if revision in (685090, 685294):
        amount = 1 if revision == 685090 else 3
        ranked[f"Quality Doublestrike {amount}%"] = ["Doublestrike", "Quality", amount]
    if revision == 630142:
        retained["Anger"] = ("Rage Charges", "Enhancement", "3")
        ranked["Incite +101%"] = ["Incite", "Enhancement", 101]
    if revision in (628972, 629926, 631934):
        lesser, greater = {628972: (1, 0), 629926: (3, 1), 631934: (5, 3)}[revision]
        lesser_label = {1: "Minor Lesser", 3: "Lesser", 5: "Major Lesser"}[lesser] + " Dragonmark Enhancement"
        retained[lesser_label] = ("Lesser Dragonmark Charges", "Enhancement", str(lesser))
        if greater:
            label = ("Minor Greater" if greater == 1 else "Greater") + " Dragonmark Enhancement"
            retained[label] = ("Greater Dragonmark Charges", "Enhancement", str(greater))
    if revision in (699661, 700286):
        hero = revision == 699661
        retained["Sirocco 50" if hero else "Sirocco 122"] = ("Sirocco", "Bool", 1)
        retained["Proficiency: Greatclub"] = ("Proficiency: Greatclub", "Bool", 1)
        ranked["Reverberating 3" if hero else "Reverberating 7"] = ["Reverberating", "Bool", 1]
        last = "Screeching 8" if hero else "Rupturing Echo"
        ranked[last] = ["Screeching" if hero else "Rupturing Echo", "Bool", 1]
    if revision == 693680:
        ranked["Shrieking"] = ["Shrieking", "Bool", 1]
        retained["Thunderclap"] = ("Thunderclap", "Bool", 1)
    if revision in (672977, 672978):
        retained["Voltaic"] = ("Voltaic", "Bool", 1)
    if revision == 690585:
        retained["Negative Energy Spike"] = ("Negative Energy Spike", "Bool", 1)
        retained["Void Lore IV"] = ("Negative Lore", "Equipment", "4")
        ranked["Taint of Evil"] = ["Taint of Evil", "Bool", 1]
    if revision == 691106:
        retained["Grip of Venom"] = ("Grip of Venom", "Bool", 1)
    if revision in (700642, 700643):
        epic = revision == 700642
        retained[f"Elemental Absorption +{20 if epic else 10}%"] = ("Elemental Absorption", "Enhancement", "20" if epic else "10")
        ranked["Insightful Spell Lore V" if epic else "Insightful Spell Lore II"] = ["Spell Lore", "Insight", 5 if epic else 2]
        ranked["Energy Siphon XII" if epic else "Energy Siphon IV"] = ["Energy Siphon", "Bool", 1]
    if revision == 707886:
        ranked["Energy Siphon X"] = ["Energy Siphon", "Bool", 1]
        ranked["Ghostly"] = ["Ghostly", "Bool", 1]
    if revision == 631504:
        ranked["Quality Resonance +38"] = ["Sonic Spell Power", "Quality", 38]
    if revision in (699691, 699693):
        retained["Shadow Walk — 3 Charges"] = ("Shadow Walk clicky", "Bool", 1)
    if revision == 677096:
        retained["Sneak Attack Bonus +5"] = ("Deception", "Sneak Attack", "5")
    if revision in (672709, 672748, 713487):
        prefix = {672709: "Treason", 672748: "Peals of Thunder", 713487: "Shattermantle"}[revision]
        retained[prefix] = (prefix, "Bool", 1)
    if revision in (707448, 711509, 707453):
        element, value = {707448: ("Radiance", 12), 711509: ("Repair", 24), 707453: ("Sonic", 12)}[revision]
        retained[f"{element} Intensity +{value}%"] = (element + " Intensity", "Enhancement", str(value))
    if revision == 715901:
        retained["Smoke Screen +40%"] = ("Smoke Screen", "Enhancement", "40")
    if revision == 696586:
        retained["Tet-zik, The Enlightened Change"] = ("Tet-zik, The Enlightened Change", "Bool", 1)
    if revision == 629265:
        retained["Power X"] = ("Power", "Enhancement", "10")
    if revision == 628160:
        retained["DR 5/-"] = ("DR", "-", "5")
    if revision == 713836:
        retained["Improved Bashing X"] = ("Improved Bashing", None, "10")
        ranked["Holy 6"] = ["Holy", "Bool", 1]
    if revision == 634478 and (row["ml"], row.get("printed_ml"), row["lines"]) != (1, "None", ["Spell Resistance +20"]):
        raise ValueError(f"{name}: changed printed level or Spell Resistance")
    if revision == 634184:
        ranked["Feather Falling"] = ["Feather Falling", "Bool", 1]
    if revision == 634872:
        ranked["Doublestrike 3%"] = ["Doublestrike", "Enhancement", 3]
    if revision == 700046:
        retained["Enhanced Bloodrage"] = ("Bloodrage", "Bool", 1)
        ranked["Incite +140%"] = ["Incite", "Enhancement", 140]
    if revision == 743834:
        retained["Wild Frenzy +50"] = ("Wild Frenzy", None, "50")
    if revision in (628650, 631232):
        retained["Damage Bonus +1"] = ("Deadly", "Competence", "1")
    if revision == 628819:
        retained["Water Breathing — 3 Charges"] = ("Water Breathing clicky", "Bool", 1)
    if revision in (699485, 700227):
        retained["Legendary Conditioning +20%"] = ("False Life (%)", "Legendary", "20")
        ranked["Unholy 3" if revision == 699485 else "Unholy 7"] = ["Unholy", "Bool", 1]
    if revision == 629776:
        retained["Cause Fear — 3 Charges"] = ("Cause Fear clicky", "Bool", 1)
    if revision in (665219, 742728):
        retained["Good Luck - Reflex +1"] = ("Good Luck - Reflex", "Luck", "1")
    if revision == 628698:
        retained["Insightful Power of the Frozen Storm +74"] = ("Power of the Frozen Storm", "Insight", "74")
        retained["Quality Power of the Frozen Storm +36"] = ("Power of the Frozen Storm", "Quality", "36")
    if direct_weapon:
        domain, level, *lines = direct_weapon
        if ((row["type"], row["slot"], row["ml"]) != (domain, "Weapon", level)
                or row["lines"] != lines):
            raise ValueError(f"{name}: changed individual weapon prefix")
        if revision in (627665, 627686, 683312, 683313):
            individual_first_grant(item, receipt)
        for line in lines:
            if line.endswith(" Enhancement Bonus"):
                ranked[line] = ["Enhancement Bonus (Weapon)", "Enhancement", int(line.split()[0])]
            elif line in ("Whelming Shockwave", "Legendary Whelming Shockwave", "Sovereign Disruption",
                          "Glass Shards", "Sovereign Vorpal", "Sun Burst", "Utter Disintegration"):
                retained[line] = (line, "Bool", 1)
            elif line in ("Vampirism 1", "Maiming 6"):
                retained[line] = (line.split()[0], "Bool", 1)
            elif line.startswith("Dragon's Edge "):
                retained[line] = ("Dragon's Edge", "Enhancement", line.split()[-1])
            elif line.startswith("Stunning +"):
                retained[line] = ("Stunning", "Enhancement", line.split("+")[1])
            elif line.startswith("Armor-Piercing ") or line == "Doublestrike 15%":
                ranked[line] = [line.split()[0], "Enhancement", int(line.split()[1][:-1])]
            elif line in ("Improved Deception +17", "Improved Deception +20"):
                ranked[line] = ["Improved Deception", "Enhancement", int(line.split("+")[1])]
            elif line in ("Holy VI", "Solar VI", "Heartseeker VI", "Heartseeker III"):
                ranked[line] = [line.split()[0], "Bool", 1]
            elif line == "Jerky — 3 Charges":
                retained[line] = ("Jerky clicky", "Bool", 1)
            else:
                ranked[line] = [re.sub(r" [0-9]+$", "", line), "Bool", 1]
    if revision in (677087, 677088, 677089):
        rank = 3 if revision == 677087 else 4
        retained[f"Sneak Attack Bonus +{rank}"] = ("Deception", "Sneak Attack", str(rank))
        ranked["Deception"] = ["Deception", "Bool", 1]
    if revision == 672417:
        retained["Phantasmal Killer — 3 Charges"] = ("Phantasmal Killer clicky", "Bool", 1)
        ranked["Inherent Acid Resistance - 10"] = ["Acid Resistance", "Insight", 10]
    if revision in (635245, 699724, 699723, 684826, 633265, 628559):
        ranked["Taint of Evil"] = ["Taint of Evil", "Bool", 1]
        if revision in (684826, 633265):
            charges = 5 if revision == 684826 else 3
            retained[f"Turn the Page — {charges} Charges"] = ("Turn the Page clicky", "Bool", 1)
            retained["Litany of the Dead - Ability Bonus"] = ("Litany of the Dead - Ability Bonus", None, "1")
        if revision == 628559:
            retained["Unholy Blight — 3 Charges"] = ("Unholy Blight clicky", "Bool", 1)
    if revision in (685437, 685541):
        effect = "Enhanced Bloodrage" if revision == 685437 else "Blood Rage"
        retained[effect] = ("Bloodrage" if revision == 685437 else effect, "Bool", 1)
    trapsmith = revision in (666384, 666386, 666391, 666402, 666403, 666404)
    if trapsmith:
        retained[row["lines"][0]] = ("Poison", "Bool", 1)
    preceding = {
        631378: ("Fear — 1 Charges", "Fear clicky", "Bool", 1),
        635652: ("Fear — 1 Charges", "Fear clicky", "Bool", 1),
        628556: ("DR 1/-", "DR", "-", "1"),
        633650: ("Shield — 2 Charges", "Shield clicky", "Bool", 1),
        635853: ("Bless — 3 Charges", "Bless clicky", "Bool", 1),
        634626: ("Sneak Attack Bonus +4", "Deception", "Sneak Attack", "4"),
        691087: ("Power in Pact +1", "Power in Pact", "Enhancement", "1"),
        689834: ("Power in Pact +3", "Power in Pact", "Enhancement", "3"),
        707218: ("Greater Heroism — 3 Charges", "Greater Heroism clicky", "Bool", 1),
        707284: ("Greater Heroism — 3 Charges", "Greater Heroism clicky", "Bool", 1),
        649807: ("Attack Bonus +1", "Accuracy", "Competence", "1"),
        628647: ("Fire Shield — 3 Charges", "Fire Shield (fire version) clicky", "Bool", 1),
    }.get(revision)
    if preceding:
        literal, effect, bonus, value = preceding
        retained[literal] = (effect, bonus, value)
    if revision in (677128, 677124, 677121):
        rank = {677128: 1, 677124: 2, 677121: 3}[revision]
        retained["Sneak Attack Bonus +5"] = ("Deception", "Sneak Attack", "5")
        retained[f"Insightful Sneak Attack Bonus +{rank}"] = ("Deception", "Insight", str(rank))
        ranked["Improved Deception"] = ["Improved Deception", "Enhancement", 5]
    if revision in (685041, 685274):
        value = 1 if revision == 685041 else 5
        ranked[f"Legendary Accuracy +{value}"] = ["Accuracy", "Legendary", value]
    if revision in (707218, 707284):
        magnitude = 25 if revision == 707218 else 16
        ranked[f"Chaos Absorption +{magnitude}%"] = ["Chaos Absorption", "Enhancement", magnitude]
    if revision == 630979:
        retained["True Law"] = ("True Law", "Bool", 1)
        ranked["Bloodletter IV"] = ["Bloodletter", "Bool", 1]
    if revision == 649947:
        ranked["Hit Points +50"] = ["False Life", "Enhancement", 50]
    if revision == 635129:
        ranked["Exceptional Fortification (+10%)"] = ["Fortification", "Insight", 10]
    if revision == 633814:
        if row["lines"] != ["Heightened Awareness 4", "Exceptional Resistance +2 (Reflex)", "Exceptional Fortification (+25%)"]:
            raise ValueError(f"{name}: changed printed Exceptional Fortification receipt")
        retained["Exceptional Resistance +2 (Reflex)"] = ("Resistance +2 (Reflex)", "Bool", 1)
        ranked["Exceptional Fortification (+25%)"] = ["Fortification", "Insight", 25]
    if revision == 634645:
        ranked["Crippling"] = ["Crippling", "Bool", 1]
    if revision in (664078, 664079):
        prefix = "Lesser " if revision == 664079 else ""
        for school in ("Arcane", "Divine"):
            effect = f"{prefix}{school} Augmentation"
            retained[effect + " IX"] = (effect, None if revision == 664079 and school == "Divine" else "Untyped", "9")
    if revision == 707445:
        retained["Kinetic Intensity +12%"] = ("Kinetic Intensity", "Enhancement", "12")
        ranked["Force Absorption +12%"] = ["Force Absorption", "Enhancement", 12]
    if revision == 699720:
        ranked["Power of the Firestorm +86"] = ["Power of the Firestorm", "Equipment", 86]
    if revision == 654107:
        retained["Crippling Flames"] = ("Crippling Flames", "Bool", 1)
    artblade = {
        685230: ("Helm of the Artblade", 13, 1, 87, 17, 8),
        685368: ("Legendary Helm of the Artblade", 33, 2, 156, 37, 18),
    }.get(revision)
    if artblade:
        host, level, rank, dust, mrr, prr = artblade
        label = "Efficient Metamagic - Maximize " + ("I" if rank == 1 else "II")
        dust_line = f"Power of Creeping Dust +{dust}"
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Head items", "Helm", level)
                or row["lines"] != [dust_line, f"Magical Sheltering +{mrr}", f"Insightful Physical Sheltering +{prr}", label]
                or row["coordinates"] != [[1, 0, 1], [2, 1, 2], [3, 2, 3]]
                or grants != [["Magical Sheltering", "Enhancement", mrr], ["Physical Sheltering", "Insight", prr]]
                or tail != [dict(name="Power of Creeping Dust", type="Equipment", value=str(dust))]
                or row.get("metamagic_receipt") != {
                    "position": 3, "rank": rank, "discount_sp": rank * 2,
                    "rules_revision": 741329, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Artblade Maximize source or ownership")
        # Keep Creeping Dust independent; #1192 transforms only the internal Maximize rank.
        retained.pop(label, None)
        grant = ["Efficient Metamagic - Maximize", "Enhancement", rank]
        grants = [*grants, grant]
        ranked[label] = grant
    blurfingered = {
        628649: ("Blurfingered Gloves", 10, 1, 9),
        631849: ("Legendary Blurfingered Gloves", 29, 2, 20),
    }.get(revision)
    if blurfingered:
        host, level, rank, diversion = blurfingered
        label = "Efficient Metamagic - Maximize " + ("I" if rank == 1 else "II")
        lesser = ["Lesser Displacement", "Bool", 1]
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Hand items", "Gloves", level)
                or row["lines"] != ["Quick Draw", "Lesser Displacement", label, f"Mystic Diversion +{diversion}%"]
                or row["coordinates"] != [[1, 0, 0], [2, 1, 1], [3, 2, 2]]
                or grants != [lesser, ["Mystic Diversion", "Enhancement", diversion]] or tail
                or row.get("metamagic_receipt") != {
                    "position": 2, "rank": rank, "discount_sp": rank * 2,
                    "rules_revision": 741329, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Blurfingered Maximize source or ownership")
        # Keep the internal rank and ordering. #1192 applies the Wiki discount once.
        retained.pop(label, None)
        retained.pop("Lesser Displacement", None)
        grant = ["Efficient Metamagic - Maximize", "Enhancement", rank]
        grants = [grants[0], grant, grants[1]]
        ranked.update({"Lesser Displacement": lesser, label: grant})
    if revision in (629109, 631976):
        heroic = revision == 629109
        host = "Conduit of the Arcane" if heroic else "Legendary Conduit of the Arcane"
        level, wizardry = (3, 41) if heroic else (29, 269)
        feats = ("Maximize",) if heroic else ("Maximize", "Empower", "Intensify")
        rank = 1 if heroic else 2
        numeral = "I" if heroic else "II"
        stats = ["Efficient Metamagic - " + feat for feat in feats]
        labels = [stat + " " + numeral for stat in stats]
        # These ranks preserve the historical carrier shape. The existing
        # value correction turns the Maximize rank into its SP discount.
        compatible = [[stat, "Enhancement", rank] for stat in stats]
        evidence = {
            "revision": 741329,
            "stated_bonus_type": None,
            "discount_sp": {feat: rank * (2 if feat == "Maximize" else 1) for feat in feats},
        }
        if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"]) != ("Trinket items", "Trinket", level)
                or row.get("metamagic_receipt") != evidence
                or row["lines"] != [f"Wizardry +{wizardry}", *labels]
                or grants != [["Wizardry", "Enhancement", wizardry]]
                or tail):
            raise ValueError(f"{name}: changed Conduit host, position, rank, rule or ownership")
        # Rank is in the supplemental printed-line receipt, not the general
        # Wiki template harvest. Keep those independent audit counts intact.
        grants = [*grants, *compatible]
        ranked.update(zip(labels, compatible))
    if revision == 707241:
        label, grant = _mad_brew_quicken(item, receipt, row, tail, legendary=False)
        grants = [*grants, grant]
        ranked[label] = grant
    if revision == 684801:
        retained["Arcane Casting Dexterity"] = ("Arcane Casting Dexterity", "Untyped", "10")
        retained.pop("Blurry", None)
        ranked["Blurry"] = ["Blurry", "Bool", 1]
    if revision in (629682, 632143):
        line = "Ethereal" if revision == 629682 else "Ghostly"
        ranked[line] = [line, "Bool", 1]
    if revision in (630337, 634298):
        rank, value = ("X", "10") if revision == 630337 else ("III", "3")
        retained[f"Spearblock {rank}"] = ("Spearblock", "Untyped", value)
        ranked["Feather Falling"] = ["Feather Falling", "Bool", 1]
    if revision == 708627:
        retained["Hypnotic Pattern — 5 Charges"] = ("Hypnotic Pattern clicky", "Bool", 1)
    if revision == 629887:
        retained["Dazing VII"] = ("Dazing", "Enhancement", "12")
    if revision == 633155:
        ranked["Exceptional Universal Spell Power +15"] = ["Universal Spell Power", "Exceptional", 15]
    if revision == 681159:
        retained["Deception VIII"] = ("Deception", None, "8")
        ranked["Diversion +20%"] = ["Diversion", "Enhancement", 20]
    if revision in (719252, 719248):
        retained["Legendary Conditioning +5%"] = ("False Life (%)", "Legendary", "5")
    if revision == 631680:
        for effect in ("Axeblock", "Hammerblock"):
            retained[effect + " VII"] = (effect, "Untyped", "7")
    if revision in (708624, 708677):
        effect, rank, number = ("Arcane Augmentation", "I", "1") if revision == 708624 else ("Lesser Arcane Augmentation", "IX", "9")
        retained[f"{effect} {rank}"] = (effect, "Untyped", number)
    if revision == 700356:
        retained.pop("Heroic Inspiration", None)
        ranked["Heroic Inspiration"] = ["Heroic Inspiration", "Bool", 1]
    if revision in _ITEM_SPEED:
        label, grant = _item_speed(row)
        ranked[label] = grant
    if revision in (707455, 707452, 707450):
        element, value = ("Lightning", 12) if revision == 707450 else ("Acid", 12 if revision == 707455 else 24)
        retained[f"{element} Intensity +{value}%"] = (element + " Intensity", "Enhancement", str(value))
        if element == "Acid":
            ranked["Eversight"] = ["Eversight", "Bool", 1]
    if revision == 741880:
        retained["Expeditious Retreat — 2 Charges"] = ("Expeditious Retreat clicky", "Bool", 1)
    berserker = {685187: ("Blood Rage", "Blood Rage", 22, 719036),
                 685337: ("Enhanced Bloodrage", "Bloodrage", 37, 719046)}.get(revision)
    if berserker:
        first, effect, amount, _ = berserker
        if (row["type"] != "Eye items" or row["slot"] != "Goggles"
                or row["lines"] != [first, "Relentless Fury", f"Lifesealed +{amount}", "Ghostly"]):
            raise ValueError(f"{name}: changed Berserker goggles order")
        retained[first] = (effect, "Bool", 1)
        ranked["Ghostly"] = ["Ghostly", "Bool", 1]
    forest_fortification = {
        653714: (3, 10), 653715: (3, 10), 653716: (4, 25),
        708481: (3, 10), 708482: (3, 10), 708484: (4, 25),
    }.get(revision)
    if forest_fortification:
        rough, insight = forest_fortification
        if row["lines"][1:] != [f"Rough Hide +{rough}", "Fortification +100%", f"Exceptional Fortification (+{insight}%)"]:
            raise ValueError(f"{name}: changed fortification qualifier or position")
        retained[f"Rough Hide +{rough}"] = ("Armor Class", "Primal Natural", str(rough))
        ranked[f"Exceptional Fortification (+{insight}%)"] = ["Fortification", "Insight", insight]
    if revision in (708310, 708309, 708308, 708300, 708298, 708297):
        presence = "Ethereal" if row["ml"] <= 18 else "Ghostly"
        ranked.update({label: [label, "Bool", 1] for label in ("Blurry", presence)})
    forest_epic = {
        653717: (4, 25, 2), 653719: (5, 25, 3), 653718: (6, 50, 3),
        708488: (4, 25, 2), 708489: (5, 25, 3), 708493: (6, 50, 3),
    }.get(revision)
    if forest_epic:
        rough, insight, wisdom = forest_epic
        if row["lines"][1:] != ["Fortification +100%", "Insightful Constitution +3", f"Rough Hide +{rough}",
                                f"Exceptional Fortification (+{insight}%)", f"Insightful Wisdom +{wisdom}"]:
            raise ValueError(f"{name}: changed forest armor grant or qualifier")
        retained[f"Rough Hide +{rough}"] = ("Armor Class", "Primal Natural", str(rough))
        ranked[f"Exceptional Fortification (+{insight}%)"] = ["Fortification", "Insight", insight]
    dagger_effects = {
        671177: ("Poison Blast 3", "Giant Bane 3"), 671174: ("Poison Blast 4", "Giant Bane 4"),
        671229: ("Poison Blast 6", "Giant Bane 6"), 718181: ("Reverberating 3", "Screeching 7"),
        718182: ("Reverberating 7", "Screeching 16"), 671107: ("Flaming",),
    }.get(revision, ())
    for label in dagger_effects:
        ranked[label] = [re.sub(r" [0-9]+$", "", label), "Bool", 1]
    if revision in (671177, 671174, 671229):
        retained["Giant Slayer"] = ("Giant Slayer", "Bool", 1)
    if revision in (708281, 708287):
        ranked["Masterwork"] = ["Masterwork", "Bool", 1]
    if revision == 700649:
        ranked["Improved Deception"] = ["Improved Deception", "Enhancement", 5]
    legacy_procs = {631834: "Angelic Grace", 630315: "Eternal Fire", 632733: "Dripping with Magma"}
    if revision in legacy_procs:
        label = legacy_procs[revision]
        ranked[label] = [label, "Bool", 1]
    if revision == 671152:
        ranked["Spell Lore VI"] = ["Spell Lore", "Equipment", 6]
    nightshield_armor = revision in (629576, 629571, 708313, 629779)
    if revision in (629812, 632167):
        enhancement, physical, quality = (5, 19, 4) if revision == 629812 else (13, 33, 8)
        for label, grant in (
            (f"+{enhancement} Enhancement Bonus", ["Enhancement Bonus (Armor)", "Enhancement", enhancement]),
            (f"Physical Sheltering +{physical}", ["Physical Sheltering", "Enhancement", physical]),
            (f"Quality Physical Sheltering +{quality}", ["Physical Sheltering", "Quality", quality]),
        ):
            retained.pop(label)
            ranked[label] = grant
    cove_base = {708551: 2, 744872: 2, 708561: 3, 708573: 4, 708579: 6, 708597: 6, 742544: 5, 742545: 6}.get(revision)
    if cove_base:
        domain = "Weapon" if row["type"] == "Daggers" else "Armor"
        ranked[f"+{cove_base} Enhancement Bonus"] = [f"Enhancement Bonus ({domain})", "Enhancement", cove_base]
        if domain == "Weapon":
            implement = 15 if revision == 742544 else 18
            ranked[f"Spellcasting Implement +{implement}"] = ["Universal Spell Power", "Implement", implement]
            label = "Efficient Metamagic - Maximize II"
            ml, concentration, potency = (20, 15, 48) if revision == 742544 else (24, 17, 72)
            host = f"Epic Ornamented Dagger (legacy) (level {ml})"
            lore = ["Spell Lore VII"] if ml == 24 else []
            expected_lines = ["Upgradeable - Tier 1", f"Spellcasting Implement +{implement}",
                              f"+{cove_base} Enhancement Bonus", f"Concentration +{concentration}",
                              f"Potency +{potency}", label, *lore]
            expected_coords = [[i, i-1, i-1] for i in range(1, len(expected_lines))]
            expected_grants = [["Universal Spell Power", "Implement", implement],
                               ["Enhancement Bonus (Weapon)", "Enhancement", cove_base],
                               ["Concentration", "Competence", concentration], ["Potency", "Equipment", potency]]
            if ml == 24:
                expected_grants.append(["Spell Lore", "Equipment", 7])
            if (name != host or row["url"] != "/page/Item:" + host.replace(" ", "_")
                    or (row["type"], row["slot"], row["ml"]) != ("Daggers", "Weapon", ml)
                    or row["lines"] != expected_lines or row["coordinates"] != expected_coords
                    or grants != expected_grants or tail != [dict(name="Lesser Maximize clicky", type="Bool", value=1)]
                    or row.get("metamagic_receipt") != {"position": 5, "rank": 2, "discount_sp": 4,
                                                        "rules_revision": 741329, "stated_bonus_type": None,
                                                        "separate_clicky_charges": 3}):
                raise ValueError(f"{name}: changed legacy Cove Maximize source or ownership")
            retained.pop(label, None)
            # The internal rank is separate from Lesser Maximize and does not claim a game bonus type.
            grant = ["Efficient Metamagic - Maximize", "Enhancement", 2]
            grants = [*grants[:4], grant, *grants[4:]]
            ranked[label] = grant
            if ml == 24:
                ranked["Spell Lore VII"] = ["Spell Lore", "Equipment", 7]
        else:
            nimble = "Epic Nimbleness" if revision == 708597 else "Superior Nimbleness"
            retained[nimble] = (nimble, "Bool", 1)
    if revision in (708302, 632596):
        amount = 15 if revision == 708302 else 30
        for bypass in ("Good", "Lawful"):
            retained[f"DR {amount}/{bypass}"] = ("DR", bypass, str(amount))
        ranked["Taint of Evil"] = ["Taint of Evil", "Bool", 1]
    if revision == 629841:
        retained["DR 15/Epic"] = ("DR", "Epic", "15")
    if revision == 671157:
        retained["Vicious"] = ("Vicious", "Bool", 1)
        ranked["Heartseeker III"] = ["Heartseeker", "Bool", 1]
    if revision == 634102:
        retained["Construct Fortification (10%)"] = ("Fortification", "Insight", "10")
        retained["Improved False Life"] = ("False Life", "Enhancement", "20")
        ranked["Will Save -2"] = ["Will Save", "Penalty", -2]
    if revision == 708291:
        retained["DR 3/Bludgeoning"] = ("DR", "Bludgeoning", "3")
        ranked["Reflex Save -2"] = ["Reflex Save", "Penalty", -2]
    if revision in (708410, 708416):
        enhancement = 4 if revision == 708410 else 6
        ranked[f"+{enhancement} Enhancement Bonus"] = ["Enhancement Bonus (Armor)", "Enhancement", enhancement]
    if nightshield_armor:
        ranked["+5 Enhancement Bonus"] = ["Enhancement Bonus (Armor)", "Enhancement", 5]
        retained["Construct Fortification (10%)"] = ("Fortification", "Insight", "10")
    if revision == 718818:
        retained["Legendary Conditioning +10%"] = ("False Life (%)", "Legendary", "10")
    if revision in (708466, 632722):
        ranked["Roar"] = ["Roar", "Bool", 1]
    if revision in (671155, 671208):
        rank = "IV" if revision == 671155 else "VI"
        ranked[f"Heartseeker {rank}"] = ["Heartseeker", "Bool", 1]
        if revision == 671208:
            ranked["+12 Enhancement Bonus"] = ["Enhancement Bonus (Weapon)", "Enhancement", 12]
        if revision == 671155:
            ranked["Phlebotomizing"] = ["Phlebotomizing", "Bool", 1]
    if revision == 713098:
        ranked["+5 Enhancement Bonus"] = ["Enhancement Bonus (Weapon)", "Enhancement", 5]
    bow = row["type"] == "Long Bows"
    if bow:
        revision = row["item_revision"]
        bow_labels = {
            741913: ("Flaming",), 742407: ("Masterwork", "Fire Touch"),
            629307: ("Screaming", "Construct Bane"),
            660423: ("Elasticity", "Corrosive Salt", "Fiery 4", "Animal Bane 4"),
            632248: ("Elasticity", "Concentrated Corrosive Salt", "Fiery 6", "Animal Bane 6"),
            640343: ("Shocking Blast 4",), 720054: ("Shocking Blast 6",),
            718141: ("Elasticity", "Disintegrate 7"), 635734: ("Chilling 6",),
        }
        if revision not in bow_labels:
            raise ValueError(f"{name}: missing exact bow receipt")
        for label in bow_labels[revision]:
            ranked[label] = [re.sub(r" [0-9]+$", "", label), "Bool", 1]
        if revision in (629307, 640343, 720054):
            enhancement = {629307: 1, 640343: 6, 720054: 15}[revision]
            ranked[f"+{enhancement} Enhancement Bonus"] = ["Enhancement Bonus (Weapon)", "Enhancement", enhancement]
        if revision == 629307:
            retained["Dampened"] = ("Dampened", "Bool", 1)
            ranked["Move Silently -5"] = ["Move Silently", "Penalty", -5]
        if revision == 718141:
            retained["Legendary Slime"] = ("Legendary Slime", "Bool", 1)
    sword_presence_labels = {}
    if row["type"] == "Long Swords":
        revision = row["item_revision"]
        rank_labels = {
            682900: ("Fiery 3", "Flaming 6"), 683341: ("Fiery 7", "Flaming 16"),
            683734: ("Poisonous 3", "Toxic 6"), 683735: ("Poisonous 7", "Toxic 16"),
            635150: ("Slashing 4", "Gashing 10"), 633013: ("Slashing 6", "Gashing 15"),
            719229: ("Fiery 4", "Flaming 10"), 719228: ("Fiery 6", "Flaming 15"),
            719230: ("Chilling 4", "Freezing 10"), 719227: ("Chilling 6", "Freezing 15"),
            678602: ("Coruscating 4", "Electrifying 4", "Blazing 8"),
            678636: ("Coruscating 7", "Electrifying 7", "Blazing 16"),
            678603: ("Slashing 4", "Gashing 8", "Fiery 4"), 678637: ("Slashing 7", "Gashing 16"),
            629768: ("Masterwork", "Fire Touch"), 678601: ("Eversight",), 678635: ("Eversight",),
            744104: ("Felling the Oak",),
        }
        fish_piercing = {635150: 14, 719229: 14, 719230: 14, 633013: 22, 719228: 22, 719227: 22}.get(revision)
        if fish_piercing:
            ranked[f"Armor-Piercing {fish_piercing}%"] = ["Armor-Piercing", "Enhancement", fish_piercing]
        for label in rank_labels.get(revision, ()):
            stat = re.sub(r" [0-9]+$", "", label)
            sword_presence_labels[stat] = label
            ranked[label] = [stat, "Bool", 1]
        if revision in (678601, 678635, 744104):
            amount = 5 if revision == 678601 else 15
            ranked[f"+{amount} Enhancement Bonus"] = ["Enhancement Bonus (Weapon)", "Enhancement", amount]
            if revision == 744104:
                retained["Legendary Radiance"] = ("Legendary Radiance", "Bool", 1)
            else:
                retained["Greater Arcane Casting Dexterity"] = ("Arcane Casting Dexterity", "Untyped", "15")
        if revision in (678602, 678636):
            amount = 7 if revision == 678602 else 11
            ranked[f"Exceptional Alluring Skills Bonus +{amount}"] = ["Alluring Skills Bonus", "Exceptional", amount]
        if revision in (678603, 678637):
            amount = 2 if revision == 678603 else 5
            ranked[f"Legendary Accuracy +{amount}"] = ["Accuracy", "Legendary", amount]
    category_row = category_enhancement_hosts().get(name)
    category_token = None
    shield = row["type"] in ("Small shields", "Large shields", "Tower shields", "Bucklers")
    category_weapon = category_row and row["type"] in ("Quarterstaffs", "Daggers", "Mauls", "Long Swords", "Clubs")
    spectre = _SPECTRE_BUCKLERS.get(revision)
    if spectre:
        level, armor, enhancement, rank = spectre
        prefix = "Legendary " if level >= 32 else "Epic " if level >= 20 else ""
        title = f"{prefix}Spectre Deflector (level {level})"
        protection = {32: 6, 36: 7}.get(level)
        protection_line = f"Protection from Evil +{protection}" if protection else "Protection from Evil"
        lines = [f"+{enhancement} Enhancement Bonus", protection_line, f"Ghostbane {rank}"]
        if level >= 12:
            lines.append("Ghostly")
        if (name != title or row["url"] != "/page/Item:" + title.replace(" ", "_")
                or (row["ml"], row["type"], row["slot"]) != (level, "Bucklers", "Offhand")
                or row.get("shield_bonus") != armor or row["lines"] != lines
                or any(a["name"] == "Armor Class" for a in tail)):
            raise ValueError(f"{name}: changed Spectre Deflector shield or enchantments")
        output.append(dict(name="Armor Class", type="Shield", value=str(armor)))
        ranked[lines[0]] = ["Enhancement Bonus (Armor)", "Enhancement", enhancement]
        ranked[lines[2]] = ["Ghostbane", "Bool", 1]
        if protection:
            retained[protection_line] = ("Protection from Evil", "Deflection", str(protection))
        else:
            with SHARD.with_name("fixed_armor_shield_labels.csv").open(newline="") as stream:
                owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["printed"] == protection_line]
            if (len(owners) != 1 or owners[0]["item_revision"] != str(revision)
                    or (owners[0]["effect"], owners[0]["bonus_type"], owners[0]["position"], owners[0]["copies"])
                    != (protection_line, "Bool", "2", "1") or any(a["name"] == protection_line for a in tail)):
                raise ValueError(f"{name}: changed Protection from Evil ownership")
    elif shield:
        with SHARD.with_name("shield_bonuses.csv").open(newline="") as stream:
            bonuses = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
        if revision in (675788, 675793, 649744, 649742, 649753, 649754, 649756, 649757):
            morning = name.startswith("Shield of Morning (level ")
            ml, enhancement, defense = {
                675788: (4, 3, 6), 675793: (4, 3, 6), 649744: (17, 3, 8), 649742: (18, 4, 9),
                649753: (19, 5, 10), 649754: (26, 6, 11), 649756: (27, 7, 12), 649757: (28, 8, 13),
            }[revision]
            label = f"+{enhancement} Enhancement Bonus"
            sunburst = "Shield of Lesser Sunburst" if ml < 20 else "Shield of Greater Sunburst"
            if (row["ml"] != ml or row.get("shield_bonus") != defense
                    or row["lines"] != ([sunburst, label] if morning else [label]) or category_row
                    or row["type"] != ("Small shields" if morning else "Large shields")):
                raise ValueError(f"{name}: changed fixed shield prefix")
            if morning:
                retained[sunburst] = (sunburst, "Bool", 1)
            else:
                armor = dict(name="Armor Class", type="Shield", value=str(defense))
                if tail[:1] != [armor] or tail.count(armor) != 1:
                    raise ValueError(f"{name}: changed shield AC ownership")
                output.append(armor)
                raw_index = 1
            ranked[label] = ["Enhancement Bonus (Armor)", "Enhancement", enhancement]
        elif revision == 741895:
            if (name != "Battleworn Shield" or row["url"] != "/page/Item:Battleworn_Shield" or row["ml"] != 1
                    or row.get("printed_ml") != "None" or row.get("shield_bonus") != 2
                    or row["lines"] != ["Masterwork"] or row["type"] != "Small shields"):
                raise ValueError(f"{name}: changed masterwork shield receipt")
            ranked["Masterwork"] = ["Masterwork", "Bool", 1]
        elif revision == 628620:
            if (name != "Blood's Bellows" or row["url"] != "/page/Item:Blood%27s_Bellows"
                    or row["type"] != "Large shields" or row["ml"] != 16 or row.get("shield_bonus") != 10
                    or row["lines"] != ["Greater Shout", "+5 Enhancement Bonus"] or category_row):
                raise ValueError(f"{name}: changed individual shield receipt")
            retained["Greater Shout"] = ("Greater Shout clicky", "Bool", 1)
            ranked["+5 Enhancement Bonus"] = ["Enhancement Bonus (Armor)", "Enhancement", 5]
        elif not category_row:
            raise ValueError(f"{name}: missing category shield receipt")
        if (len(bonuses) != 1 or bonuses[0]["shield_type"] != row["type"]
                or int(bonuses[0]["minimum_level"]) != row["ml"]
                or int(bonuses[0]["shield_bonus"]) != row.get("shield_bonus")):
            raise ValueError(f"{name}: changed shield infobox")
    if revision in (648860, 648863, 648865, 648867, 648895, 648892):
        dr, shelter = {648860: (5, 3), 648863: (5, 3), 648865: (10, 6),
                       648867: (10, 9), 648895: (10, 9), 648892: (15, 12)}[revision]
        if row["lines"][3:] != [f"DR {dr}/Piercing", f"Sheltering +{shelter}"]:
            raise ValueError(f"{name}: changed fixed DR or sheltering")
        retained[row["lines"][3]] = ("DR", "Piercing", str(dr))
    if shield and "Dazing IV" in row["lines"]:
        tooltip = _dazing_rank_receipt()
        if (row["lines"][1] != tooltip["label"] or tooltip["carrier"] != "Item:Buckler_of_the_Demonic_Soldier"
                or tooltip["provenance"] != "stated"
                or not tooltip["tooltip"].endswith("Stunning Blow and Stunning Fist combat feats is increased by 8.")):
            raise ValueError(f"{name}: changed Dazing IV passive bonus")
    if category_weapon and row.get("damage_bonus") != grants[0][2]:
        raise ValueError(f"{name}: changed weapon damage enhancement")
    if category_row:
        if (row["category_revision"] != int(category_row["category_revision"]) or row["lines"][0] != category_row["line"]
                or (row["url"], row["type"], row["ml"]) != (category_row["path"], category_row["category"], int(category_row["ml"]))):
            raise ValueError(f"{name}: conflicting item and category enhancement receipts")
        category_token, prior = category_first_enhancement(item, receipt, category_row)
        output.append(prior[0])
        typed = 1
    heartstone = row["item_revision"] in (629812, 632167)
    if heartstone:
        body = [15, 8, 6] if row["ml"] == 15 else [26, 15, 6]
        if row["type"] != "Docents" or row.get("body_bonuses") != body or any(a["name"] == "Armor Class" for a in tail):
            raise ValueError(f"{name}: changed docent body armor")
    if row["type"] == "Rune Arms":
        if row.get("required_trait") != "Artificer Rune Arm Use":
            raise ValueError(f"{name}: changed rune-arm trait")
        _verify_rune_fields(row, row.get("rune_fields"))
    if name in ("Tattered Scrolls of the Broken One", "Legendary Storna's Pendant", "Storna's Pendant") and row.get("effect_revision") != 682735:
        raise ValueError(f"{name}: missing Sacred source")
    cloth_bonus = row["item_revision"] in (708653, 708657, 708661, 686684)
    shadow = not cloth_bonus and row["type"] in ("Docents", "Cloth armor") and not heartstone and not category_row and not nightshield_armor and revision not in (631557, 722708)
    if shadow:
        retained.update(shadow_retained_prefix(row, grants))
        rank = {12: "I", 16: "I", 20: "II", 24: "III"}[row["ml"]]
        ranked[f"Necromancy Focus {rank}"] = ["Necromancy Focus", "Equipment", {"I": 1, "II": 2, "III": 3}[rank]]
    if revision in (700286, 699661, 693680, 690585, 672977, 672978, 691106):
        enhancement = {700286: 16, 699661: 5, 693680: 5, 690585: 5, 672977: 5, 672978: 6, 691106: 15}[revision]
        literal = f"+{enhancement} Enhancement Bonus"
        if row.get("damage_bonus") != enhancement or row["lines"][1:2] != [literal]:
            raise ValueError(f"{name}: changed weapon enhancement or damage")
        retained.pop(literal, None)
        ranked[literal] = ["Enhancement Bonus (Weapon)", "Enhancement", enhancement]
    if first_implement:
        value = first_implement[1]
        if (not implement_domain or row["lines"][:1] != [f"Spellcasting Implement +{value}"]
                or grants[:1] != [["Universal Spell Power", "Implement", value]]):
            raise ValueError(f"{name}: changed first implement")
        ranked[row["lines"][0]] = ["Universal Spell Power", "Implement", value]
    hammer_rank = {649948: ("V", 5, 5), 649254: ("VI", 6, 7)}.get(row["item_revision"])
    if hammer_rank:
        roman, rank, enhancement = hammer_rank
        retained[f"+{enhancement} Enhancement Bonus"] = ("Enhancement Bonus (Weapon)", "Enhancement", f"+{enhancement}")
        retained[f"Sonic Lore {roman}"] = ("Sonic Lore", "Equipment", str(rank))
    dream = {("Dream of the Worldshaper", 715859): (5, 1), ("Legendary Dream of the Worldshaper", 715860): (20, 5)}.get((name, row["item_revision"]))
    if dream:
        charges, recharge = dream
        retained["Heroic Inspiration"] = ("Heroic Inspiration", "Bool", 1)
        retained[f"Spell Absorption - {charges} Charges (Recharged/Day: {recharge})"] = ("Spell Absorption clicky", "Bool", 1)
    if (name, row["item_revision"]) == ("Mantle of the Deep", 690655):
        ranked["Illusion Focus II"] = ["Illusion Focus", "Equipment", 2]
    if (name, row["item_revision"]) == ("Guardian's Cloak (level 27)", 649933):
        ranked["Accuracy VI"] = ["Accuracy", "Competence", 6]
    holy_starter = (name, row["item_revision"]) == ("Club of the Holy Flame (starter)", 742180)
    if holy_starter:
        ranked["-1 Enhancement Bonus"] = ["Enhancement Bonus (Weapon)", "Penalty", -1]
    negative_staff = (name, row["item_revision"]) == ("-1 Quarterstaff of Lesser Halfling Bane", 682638)
    if negative_staff:
        ranked["-1 Enhancement Bonus"] = ["Enhancement Bonus (Weapon)", "Penalty", -1]
        ranked["Lesser Halfling Bane"] = ["Lesser Halfling Bane", "Bool", 1]
    if not direct_weapon and not series and not category_weapon and not first_implement and not holy_starter and not negative_staff and row["type"] in ("Quarterstaffs", "Clubs", "Kamas"):
        implement, enhancement = _WEAPON_PREFIX.get(row["item_revision"], _STAFF_PREFIX_GRANTS.get(row["item_revision"], (None, None)))
        literal = f"+{enhancement} Enhancement Bonus"
        if (row.get("damage_bonus") != enhancement or implement is None
                or row["lines"][:2] != [f"Spellcasting Implement +{implement}", literal]):
            raise ValueError(f"{name}: changed staff implement, damage or enhancement")
        retained[row["lines"][0]] = ("Universal Spell Power", "Implement", str(implement))
        retained[literal] = ("Enhancement Bonus (Weapon)", "Enhancement", f"+{enhancement}")
    staff = _casting_weapon_prefix(row)
    if revision == 672490:
        staff = {"Spellcasting Implement +29": ["Universal Spell Power", "Implement", 29],
                 "+15 Enhancement Bonus": ["Enhancement Bonus (Weapon)", "Enhancement", 15]}
    if staff:
        if row["lines"][:2] != list(staff):
            raise ValueError(f"{name}: changed casting implement or weapon bonus")
        for label in staff:
            retained.pop(label, None)
        ranked.update(staff)
    if row["item_revision"] in _ZERO_SHIELD_ORBS:
        if row["type"] != "Orbs" or row.get("shield_bonus") != "+0" or any(a["name"] == "Armor Class" for a in tail):
            raise ValueError(f"{name}: changed zero shield bonus")
        retained.pop("+15 Orb Bonus")
    if name in ("Crude Bauble", "Vim and Vigor", "Epic Vim and Vigor", "Sustaining Symbiont") and len(row["lines"]) > 1:
        label = {"Crude Bauble": "Lesser False Life", "Epic Vim and Vigor": "Superior False Life"}.get(name, "Greater False Life")
        if row.get("effect_revision") != 718160 or label not in row["lines"]:
            raise ValueError(f"{name}: changed False Life source")
        retained[label] = ("False Life", "Enhancement", str(_FALSE_LIFE_RANKS[label]))
    if name in _ORB_SHIELDS:
        revision, ml, shield = _ORB_SHIELDS[name]
        armor = dict(name="Armor Class", type="Shield", value=str(shield))
        if ((row["item_revision"], row["ml"], row.get("shield_bonus")) != (revision, ml, f"+{shield}")
                or tail[:1] != [armor] or tail.count(armor) != 1):
            raise ValueError(f"{name}: changed infobox Shield Bonus")
        output.append(armor)
        raw_index = 1
        if name.endswith("Handiwork"):
            ranked[f"Spellcasting Implement +{ml}"] = ["Universal Spell Power", "Implement", ml]
            retained.pop(f"Spellcasting Implement +{ml}", None)
        else:
            epic = ml == 28
            rank = "II" if epic else "I"
            focus = "Spell Focus Mastery" if epic else "Spell Focus"
            ranked = {
                "Wizardry XI" if epic else "Wizardry V": ["Wizardry", "Enhancement", 11 if epic else 5],
                f"Insightful Spell Penetration {rank}": ["Spell Penetration", "Insight", 2 if epic else 1],
                f"Quality {focus} {rank}": [focus, "Quality", 2 if epic else 1],
            }
    elif name == f"Nether Grasps (level {row['ml']})":
        lesser = row["ml"] in (16, 17, 18, 23)
        label = "Lesser Arcane Casting Dexterity" if lesser else "Arcane Casting Dexterity"
        if (_NETHER_LEVELS.get(row["ml"]) != row["item_revision"] or row.get("effect_revision") != 270270
                or row["lines"][:2] != ["Diversion 20% (Insight)", label]):
            raise ValueError(f"{name}: changed casting dexterity membership")
        retained["Diversion 20% (Insight)"] = ("Diversion 20% (Insight)", "Bool", 1)
        retained[label] = ("Arcane Casting Dexterity", "Untyped", "5" if lesser else "10")
    elif (name, row["item_revision"]) == ("Boots of Blessed Travels", 628666):
        if row.get("effect_revision") != 682815:
            raise ValueError(f"{name}: missing Speed rank receipt")
        ranked["Speed XV"] = ["Speed", "Enhancement", 15]
        retained.pop("Freedom of Movement")
        ranked["Freedom of Movement"] = ["Freedom of Movement", "Bool", 1]
    elif (name, row["item_revision"]) == ("Ring of Thelis", 634268):
        label = "Efficient Metamagic - Empower II"
        if (row["url"] != "/page/Item:Ring_of_Thelis" or (row["type"], row["slot"], row["ml"]) != ("Finger items", "Ring", 13)
                or tail or row["lines"] != [label, "Wizardry VII", "Spell Resistance +22"]
                or grants != [["Wizardry", "Enhancement", 7], ["Spell Resistance", "Enhancement", 22]]
                or row.get("metamagic_receipt") != {"position": 0, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{name}: changed Heroic Thelis Empower source or ownership")
        # Keep the existing Wizardry output for byte parity; the magnitude fix is tracked separately in #1363.
        retained.pop(label, None)
        grant = ["Efficient Metamagic - Empower", "Enhancement", 2]
        grants = [grant, *grants]
        ranked[label] = grant
        ranked["Wizardry VII"] = ["Wizardry", "Enhancement", 7]
    elif name == "Seraphim":
        if (row["item_revision"] != 693998 or row.get("effect_revision") != 682735
                or row["lines"][:2] != ["Sacred", "Hallowed +2"]):
            raise ValueError(f"{name}: changed unranked Sacred or Hallowed occurrence")
        retained["Sacred"] = ("Sacred", "Bool", 1)
    elif name == "Hallowed Gauntlets":
        if row.get("effect_revision") != 682735 or row["lines"][:2] != ["Hallowed +10", "Sacred +10"]:
            raise ValueError(f"{name}: changed Sacred occurrence")
        retained["Sacred +10"] = ("Turn Undead", "Enhancement", "10")
    if (name, row["item_revision"]) == ("Alarphon's Staff", 741975):
        ranked["Spell Lore VI"] = ["Spell Lore", "Equipment", 6]
    if (name, row["item_revision"]) == ("Legendary Echo of Wave", 722378):
        ranked["Freedom of Movement"] = ["Freedom of Movement", "Bool", 1]
    if (name, row["item_revision"]) == ("Legendary Muck's Ascension", 701999):
        ranked["Lingering Acidic Burn"] = ["Lingering Acidic Burn", "Bool", 1]
    if (name, row["item_revision"]) == ("Marro, the Bone of Demons", 633431):
        retained.update({
            "Efficient Metamagic - Embolden II": ("Efficient Metamagic - Embolden", "Enhancement", "2"),
            "Efficient Metamagic - Intensify II": ("Efficient Metamagic - Intensify", "Enhancement", "2"),
            "Greater Elemental Spell Power": ("Greater Elemental Spell Power", "Bool", 1),
        })
        ranked["Planar Searing"] = ["Planar Searing", "Bool", 1]
    staff_presence = {
        742052: ("Ooze Bane 5", "Bludgeoning 5", "Smashing 12"),
        681353: ("Animal Bane 6", "Aberration Bane 6"), 714120: ("Disintegrate 7",),
        640376: ("Feeding 20", "Negativity 4"), 632963: ("Feeding 30", "Negativity 6"),
    }.get(row["item_revision"], ())
    for label in staff_presence:
        ranked[label] = [label.rsplit(" ", 1)[0], "Bool", 1]
    staff_anchors = {
        681353: ("Choked by Mother Night", "Choked by Mother Night"),
        640376: ("Epic Trap the Soul", "Epic Trap the Soul"),
        679864: ("Percussive Maintenance 2", "Percussive Maintenance"),
        679865: ("Percussive Maintenance 3", "Percussive Maintenance"),
    }.get(row["item_revision"])
    if staff_anchors:
        label, effect = staff_anchors
        retained[label] = (effect, "Bool", 1)
    bug_killer = _BUG_KILLER_RANKS.get(revision)
    if bug_killer:
        ml, rank = bug_killer
        sourced_enhancement = {667648: 2, 667654: 4, 667663: 5, 667669: 6, 667675: 7, 667687: 14}.get(revision)
        bane = dict(name="Vermin Bane", type="Bool", value=1)
        if (name != f"Lynnabel's Bug Killer (level {ml})" or row["ml"] != ml or not category_row
                or row["type"] != "Throwing Daggers" or grants[1:] != [["Vermin Bane", "Bool", 1], ["Returning", "Bool", 1]]
                or row["lines"][1:] != [f"Vermin Bane {rank}"] * 4 + ["Returning"]
                or (sourced_enhancement is None and (tail[:4] != [bane] * 4 or tail.count(bane) != 4))):
            raise ValueError(f"{name}: changed repeated bane or returning occurrence")
        if sourced_enhancement is not None and (tail or row["lines"][0] != f"+{sourced_enhancement} Enhancement Bonus"
                or row["url"] != f"/page/Item:Lynnabel%27s_Bug_Killer_(level_{ml})"
                or row.get("bane_occurrences") != {"printed_positions": [1, 2, 3, 4],
                    "damage_per_occurrence": f"{rank}d10", "target": "Vermin", "socket": [6, "Red Augment Slot"]}):
            raise ValueError(f"{name}: changed repeated bane or returning occurrence")
        ranked["Returning"] = ["Returning", "Bool", 1]
    for printed, line in enumerate(row["lines"]):
        if bug_killer and 1 <= printed <= 4:
            if sourced_enhancement is not None:
                output.append(bane.copy())
            else:
                output.append(tail[raw_index])
                raw_index += 1
            typed += int(printed == 4)
            continue
        if row["lines"].count(line) != 1:
            raise ValueError(f"{name}: duplicate passive item line")
        if spectre and printed == 1 and not protection:
            continue
        if revision == 677096 and printed == 0:
            with SHARD.with_name("fixed_category_memberships.csv").open(newline="") as stream:
                owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["membership"] == line]
            if (line != "Tharne's Wrath" or len(owners) != 1 or
                    [owners[0][k] for k in ("ml", "category", "slot", "source_revision", "copies")] !=
                    ["13", "Eye items", "Goggles", "512574", "1"]):
                raise ValueError(f"{name}: changed set membership")
            continue
        if revision == 634771 and printed == 0:
            with SHARD.with_name("back_finishing_rows.csv").open(newline="") as stream:
                owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            if (line != "Nearly Finished" or len(owners) != 1 or owners[0]["ml"] != "29"
                    or owners[0]["printed_choices"] != "Insightful Strength +6|Insightful Dexterity +6|Insightful Intelligence +6"):
                raise ValueError(f"{name}: changed selectable menu")
            continue
        if category_row and printed == 0:
            continue
        if revision in (649978, 649983, 649979) and printed == 0:
            with SHARD.with_name("fixed_weapon_effects.csv").open(newline="") as stream:
                anchors = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["effect"] == "Silver"]
            if (len(anchors) != 1 or anchors[0]["category"] != "Great_Swords" or anchors[0]["catalog_name"] != name
                    or anchors[0]["ml"] != str(row["ml"]) or anchors[0]["position"] != "0"
                    or anchors[0]["copies"] != "1" or any(a["name"] == "Silver" for a in tail)):
                raise ValueError(f"{name}: changed silver material occurrence")
            continue
        if revision == 741880 and printed == 1:
            with SHARD.with_name("fixed_category_memberships.csv").open(newline="") as stream:
                owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            if (row["ml"] != 1 or row["name"] != "Anger's Step" or row["type"] != "Feet items"
                    or row["lines"] != ["Expeditious Retreat — 2 Charges", "Anger's Wrath", "Jump +3"]
                    or len(owners) != 1 or owners[0]["membership"] != line or owners[0]["ml"] != "1"
                    or owners[0]["source_revision"] != "389200" or owners[0]["copies"] != "1"
                    or any(a["name"] == line for a in tail)):
                raise ValueError(f"{name}: changed set membership")
            continue
        if revision == 628396 and printed == 3:
            with SHARD.with_name("fixed_weapon_effects.csv").open(newline="") as stream:
                owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["effect"] == line]
            if (line != "Weakening" or len(owners) != 1 or owners[0]["category"] != "Dwarven_War_Axes"
                    or owners[0]["position"] != "3" or owners[0]["copies"] != "1" or any(a["name"] == line for a in tail)):
                raise ValueError(f"{name}: changed Weakening occurrence")
            continue
        if nightshield_armor and printed == 0:
            with SHARD.with_name("fixed_activated_effects.csv").open(newline="") as stream:
                anchors = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            fields = ("catalog_name", "ml", "category", "slot", "item_revision", "effect", "printed", "uses_per_day", "position", "copies")
            expected = [name, "16", row["type"], "Armor", str(revision), "Nightshield clicky", "Nightshield", "1", "0", "1"]
            if (line != "Nightshield — 1 Charges" or len(anchors) != 1
                    or [anchors[0][k] for k in fields] != expected or any(a["name"] == expected[5] for a in tail)):
                raise ValueError(f"{name}: changed Nightshield activation")
            continue
        if shadow and printed == 0:
            if any(a["name"] == "Nightshield clicky" for a in tail):
                raise ValueError(f"{name}: duplicate activation owner")
            continue
        if cloth_bonus and line.startswith("Armor Bonus "):
            with SHARD.with_name("cloth_armor_ac.csv").open(newline="") as stream:
                anchors = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            if (row["type"] != "Cloth armor" or len(anchors) != 1
                    or anchors[0]["minimum_level"] != str(row["ml"])
                    or anchors[0]["named_index"] != str(printed + 1) or anchors[0]["named_bonus"] != line
                    or line != "Armor Bonus +" + anchors[0]["armor_class"]):
                raise ValueError(f"{name}: changed separately sourced cloth armor bonus")
            continue
        if row["item_revision"] in (640376, 632963) and printed == 4:
            rank = 2 if row["item_revision"] == 640376 else 3
            with SHARD.with_name("weapon_proc_rosters.csv").open(newline="") as stream:
                anchors = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["effect"] == "Vampirism"]
            fields = ("catalog_name", "category", "ml", "item_revision", "source_revision", "position", "printed_rank", "copies")
            expected = [name, "Quarterstaffs", str(row["ml"]), str(row["item_revision"]), "682785", "4", str(rank), "1"]
            if (len(anchors) != 1 or [anchors[0][k] for k in fields] != expected or line != f"Vampirism {rank}"
                    or any(a["name"] == "Vampirism" for a in tail)):
                raise ValueError(f"{name}: changed independent Vampirism occurrence")
            continue
        fixed = _PASSIVE_FIXED.get(line)
        fixed_position = printed
        if revision == 700642 and printed == 2 and line == "Insightful Spell Lore V":
            with SHARD.with_name("fixed_wards_lore.csv").open(newline="") as stream:
                if any(r["item_path"] == row["url"] and r["effect"] == "Spell Lore" for r in csv.DictReader(stream)):
                    raise ValueError(f"{name}: duplicate Spell Lore owner")
            fixed = None
        if revision == 677096 and printed == 2 and line == "True Seeing":
            fixed_position = 1
            fixed = ("fixed_sensory_defense", 353099, line, "1", "Bool")
        if revision in (628650, 631232) and printed == 0:
            tier = "2" if revision == 628650 else "3"
            if line != f"Upgradeable - Tier {tier}":
                raise ValueError(f"{name}: changed upgrade tier")
            fixed = ("cove_tier_labels", revision, "Upgradeable - Tier", tier, "Untyped")
        if revision == 628819 and printed == 1 and line == "Underwater Action":
            fixed = ("fixed_sensory_defense", 527974, line, "1", "Bool")
        if revision == 700227 and printed == 1 and line == "Revel in Blood (Piercing)":
            fixed = ("fixed_armor_shield_labels", 326878, line, line, "Bool")
        if revision in (672977, 672978) and printed == 3 and line == "Lightning Strike":
            fixed = ("fixed_category_procs", 670592, line, line, "Bool")
        if revision == 690585 and printed == 3 and line == "Lesser Vampirism":
            fixed = ("fixed_weapon_effect_labels", 670592, line, line, "Bool")
        if revision == 691106 and printed == 3 and line == "Void Lore +24%":
            fixed = ("fixed_equipment_lore", revision, "Void Lore", "24", "Equipment")
        if revision in (699661, 700286) and printed == 5 and line == ("Sonic Lore +13%" if revision == 699661 else "Sonic Lore +25%"):
            fixed = ("fixed_equipment_lore", revision, "Sonic Lore", "13" if revision == 699661 else "25", "Equipment")
        if revision == 631504 and printed == 2 and line == "Sounding":
            fixed = ("fixed_named_effect_families", 383631, line, line, "Bool")
        if revision == 631504 and printed == 3 and line == "Good Luck +5":
            fixed = ("defensive_effects", 592302, "Good Luck", "5", None)
        if revision in (699661, 700286, 693680) and line == "Metalline":
            fixed = ("fear_metalline", 535847, line, str(row["ml"]), None)
        if revision in (699691, 699693):
            if printed == 1 and line == "Immunity to Fear":
                fixed = ("fear_metalline", 695061, line, str(row["ml"]), None)
            if printed == 3 and line == ("Lifesealed +22" if revision == 699691 else "Lifesealed +40"):
                fixed_position = 2
                fixed = ("fixed_ranked_equipment", 719036 if revision == 699691 else 719048, "Lifesealed", "22" if revision == 699691 else "40", "Enhancement")
        if revision in (629173, 696586) and line == ("Armor Bonus +5" if revision == 629173 else "Armor Bonus +4"):
            fixed = ("fixed_ac_and_tier_labels", revision, "Armor Class", "5" if revision == 629173 else "4", "Armor")
        if revision in (707448, 711509, 707453) and printed == 1 and line == f"{element} Lore +{value}%":
            fixed = ("fixed_equipment_lore", revision, element + " Lore", str(value), "Equipment")
        if revision == 715901 and printed == 0 and line == "Shielded by Moonlight":
            fixed = ("fixed_named_effect_families", 353097, line, line, "Bool")
        if revision == 672709 and printed == 1 and line == "Turbulent Burst":
            fixed = ("fixed_category_procs", 670919, line, line, "Bool")
        if revision == 672709 and printed == 3 and line == "Metalline":
            fixed = ("fear_metalline", 535847, line, "14", None)
        if revision == 628698 and printed == 0 and line == "Quenched":
            fixed = ("fixed_named_effect_families", 353097, line, line, "Bool")
        if revision == 672353 and printed == 1 and line == "Flaming Burst":
            fixed = ("fixed_category_procs", 670930, line, line, "Bool")
        if revision in (666220, 666232) and printed == 3:
            with SHARD.with_name("fixed_weapon_effects.csv").open(newline="") as stream:
                matches = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"] and r["effect"] == line]
            if (len(matches) != 1 or matches[0]["catalog_name"] != name or matches[0]["ml"] != str(row["ml"])
                    or matches[0]["category"] != "Great_Crossbows" or matches[0]["position"] != "3"
                    or matches[0]["copies"] != "1" or any(a["name"] == line for a in tail)):
                raise ValueError(f"{name}: changed independent Vorpal occurrence")
            continue
        if berserker and printed in (1, 2):
            # Ranked equipment restores Lifesealed at 1 before the guard table
            # inserts Fury at 1, shifting Lifesealed to printed position 2.
            fixed_position = 1
            fixed = (("fixed_guard_procs", 352994, line, line, "Bool") if printed == 1 else
                     ("fixed_ranked_equipment", berserker[3], "Lifesealed", str(berserker[2]), "Enhancement"))
        if revision in (629682, 632143) and printed == 0:
            amount = "4" if revision == 629682 else "15"
            if line != "Vertigo +" + amount:
                raise ValueError(f"{name}: changed Vertigo occurrence")
            fixed = ("fixed_sensory_defense", 396078, "Vertigo", amount, "Enhancement")
        if revision in (707455, 707452, 707450) and printed == 1:
            value = "24" if revision == 707452 else "12"
            effect = "Lightning Lore" if revision == 707450 else "Acid Lore"
            if line != f"{effect} +{value}%":
                raise ValueError(f"{name}: changed Lore literal")
            fixed = ("fixed_equipment_lore" if revision == 707450 else "fixed_wards_lore", revision, effect, value, "Equipment")
        if (row["item_revision"], line) in ((679864, "Paralyzing"), (679865, "Improved Paralyzing")):
            fixed = ("fixed_category_procs", 671052, line, line, "Bool")
        if (row["item_revision"], line) == (640376, "Demonic Might"):
            fixed = ("fixed_weapon_effect_labels", 671052, line, line, "Bool")
        if bow:
            bow_fixed = {
                (640343, "Lightning Strike"): "fixed_category_procs",
                (720054, "Sovereign Lightning Strike"): "fixed_weapon_effect_labels",
                (718141, "Revel in Blood (Piercing)"): "fixed_named_effect_families",
                (635734, "Frozen Aether"): "fixed_named_effect_families",
            }.get((row["item_revision"], line))
            if bow_fixed:
                fixed = (bow_fixed, 671066, line, line, "Bool")
        if revision in (668179, 668225) and printed == 2:
            fixed = ("fixed_named_effect_families", 671069, line, line, "Bool")
        if revision == 640436 and line == "Anarchic Burst 4":
            fixed = ("fixed_category_procs", 670925, "Anarchic Burst", "Anarchic Burst 4", "Bool")
        if printed == {668219: 1, 632580: 1, 635690: 1, 699485: 1, 743834: 2}.get(revision):
            with SHARD.with_name("ranked_bleeding.csv").open(newline="") as stream:
                owners = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            if (len(owners) != 1 or owners[0]["item_revision"] != str(revision)
                    or owners[0]["position"] != str(printed) or owners[0]["effect"] != "Bleeding"
                    or owners[0]["revision"] != "723746" or owners[0]["copies"] != "1"
                    or line != "Bleeding " + owners[0]["printed"] or any(a["name"] == "Bleeding" for a in tail)):
                raise ValueError(f"{name}: changed Bleeding occurrence")
            continue
        if (dream or row["item_revision"] in (678601, 678635)) and line == "Nullmagic Guard":
            fixed = ("fixed_guard_immunities", row["item_revision"], line, line, "Bool")
        if (name, row["item_revision"], line) == ("Lightning Coil", 722368, "Lightning Lore +21%"):
            fixed = ("fixed_equipment_lore", 722368, "Lightning Lore", "21", "Equipment")
        if (name, row["item_revision"], line) == ("Mori's Focus", 633536, "Acid Vulnerability"):
            fixed = ("fixed_named_effect_families", 670591, line, line, "Bool")
        if (name, row["item_revision"], line) == ("Deathwarden", 629365, "Deathblock"):
            fixed = ("defensive_effects", 695513, line, "10", None)
        if (name, row["item_revision"], line) == ("Clouded Dreams", 690597, "Exceptional Universal Spell Lore +5%"):
            fixed = ("fixed_wards_lore", 495960, "Universal Spell Lore", "5", "Exceptional")
        if (name, row["item_revision"]) in (("Legendary Thorn Boots", 633078), ("Thorn Boots", 635466)) and line == "Bloody Thorns":
            fixed = ("fixed_named_effect_families", 206368, line, line, "Bool")
        if (name, row["item_revision"], line) == ("Pendant of Bottled Moonlight", 744751, "Overwhelming Despair"):
            fixed = ("fixed_named_effect_families", 206376, line, line, "Bool")
        if name == f"Cloak of the Mimic (level {row['ml']})":
            individual_revision = {4: 648994, 8: 648981}.get(row["ml"])
            source_matches = (row["item_revision"] == individual_revision and "category_revision" not in row
                              if individual_revision else row.get("category_revision") == 206371)
            if (row["type"] != "Back items" or not source_matches
                    or row["lines"][:2] != ["Sticky Goo Guard", "Deathblock"]):
                raise ValueError(f"{name}: changed cloak category or guard order")
            if line == "Sticky Goo Guard":
                fixed = ("fixed_reactive_guards", 697833, line, line, "Bool")
            elif line == "Deathblock":
                fixed = ("defensive_effects", 695513, line, str(row["ml"]), None)
        if name == "Boots of the Woodsman" and line == "Striding +30%":
            fixed = ("fixed_speed_riposte", 628684, "Speed", "30", "Enhancement")
        if name in ("Epic Jidz-Tet'ka", "Legendary Jidz-Tet'ka", "Perfected Jidz-Tet'ka") and printed == 0:
            armor = re.fullmatch(r"Armor Bonus \+(\d+)", line)
            if not armor:
                raise ValueError(f"{name}: changed armor bonus label")
            fixed = ("fixed_ac_and_tier_labels", row["item_revision"], "Armor Class", armor[1], "Armor")
        if shield and line.startswith("Shield Bashing "):
            with SHARD.with_name("shield_bashing.csv").open(newline="") as stream:
                bash = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            if (len(bash) != 1 or any(bash[0][k] != v for k, v in {
                    "ml": str(row["ml"]), "category": row["type"], "catalog_name": name,
                    "position": str(printed), "printed_label": line, "tooltip_type": "Enhancement",
                    "revision": str(row["category_revision"])}.items())
                    or any(a["name"] == "Shield Bashing" for a in tail)):
                raise ValueError(f"{name}: changed shield bashing occurrence")
            continue
        if shield and line == "Superior Stability":
            fixed = ("fixed_armor_shield_labels", row["category_revision"], line, line, "Bool")
        if (revision == 671208 and printed == 3) or (revision in (640346, 640319) and printed == 2):
            with SHARD.with_name("fixed_destruction.csv").open(newline="") as stream:
                anchors = [r for r in csv.DictReader(stream) if r["item_path"] == row["url"]]
            fields = ("category", "ml", "effect", "catalog_name", "position", "copies")
            if (line != ("Destruction" if revision == 640346 else "Improved Destruction") or len(anchors) != 1
                    or [anchors[0][k] for k in fields] != [row["type"].replace(" ", "_"), str(row["ml"]), line, name, str(printed), "1"]
                    or any(a["name"] == line for a in tail)):
                raise ValueError(f"{name}: changed Improved Destruction position")
            continue
        if revision == 671208 and line == "Greater Bleeding":
            fixed = ("fixed_weapon_effect_labels", 671053, line, line, "Bool")
        if (cove_base or revision in (634126, 634127, 630305, 630306)) and printed == 0:
            if line != "Upgradeable - Tier 1":
                raise ValueError(f"{name}: changed Crystal Cove base tier")
            fixed = ("cove_tier_labels", revision, "Upgradeable - Tier", "1", "Untyped")
        if category_weapon and line in ("Disruption", "Greater Disruption Guard"):
            fixed = ("fixed_weapon_effect_labels", row["category_revision"], line, line, "Bool")
        if category_weapon and line in ("Rockslide", "Shockwave"):
            table = "fixed_named_effect_families" if line == "Rockslide" else "fixed_category_procs"
            fixed = (table, row["category_revision"], line, line, "Bool")
        if revision == 672417 and line in ("Acid Burst", "Thaarak Corrosion", "Nightmares"):
            table, fixed_position = {
                "Acid Burst": ("fixed_category_procs", 2),
                "Thaarak Corrosion": ("fixed_named_effect_families", 3),
                "Nightmares": ("fixed_weapon_effect_labels", 4),
            }[line]
            fixed = (table, 670930, line, line, "Bool")
        if trapsmith and printed == 1:
            fixed = ("fixed_doubleshot", 666003, "Doubleshot", line.split()[1][:-1], "Enhancement")
        if revision in (648860, 648863, 648865, 648867, 648895, 648892) and printed == 1 and line == "Improved Bashing":
            fixed = ("fixed_armor_shield_labels", 326878, line, line, "Bool")
        if revision == 629305 and printed == 0 and line == "Dampened":
            if row.get("damage_bonus") != 2:
                raise ValueError(f"{name}: changed damage row")
            fixed = ("fixed_weapon_effect_labels", 670925, line, line, "Bool")
        if revision == 633814 and printed == 0 and line == "Heightened Awareness 4":
            fixed = ("fixed_ranked_equipment", 527601, "Heightened Awareness", "4", "Insight")
        if revision in (664078, 664079) and printed == 2 and line == "Alchemical Conservation":
            fixed = ("fixed_named_effect_families", 650636, line, line, "Bool")
        if revision == 707445 and printed == 1 and line == "Kinetic Lore +12%":
            fixed = ("fixed_equipment_lore", revision, "Kinetic Lore", "12", "Equipment")
        if revision in (628649, 631849) and printed == 0 and line == "Quick Draw":
            fixed = ("fixed_item_feats", revision, "Feat: Quick Draw", "Feat: Quick Draw", "Bool")
        if (revision, printed, line) == (632583, 1, "Overwhelming Shockwave"):
            fixed = ("fixed_weapon_effect_labels", 670920, line, line, "Bool")
        if (revision, printed, line) == (654107, 1, "Fetters of Unreality"):
            fixed = ("fixed_category_procs", 670929, line, line, "Bool")
        if category_row and line in ("Legendary Disease Guard", "Greater Disease Guard", "Disease Guard"):
            fixed = ("fixed_armor_shield_labels", row["category_revision"], line, line, "Bool")
        if category_row and line == "Life Shield":
            fixed = ("fixed_category_procs", 629841 if revision == 629841 else row["category_revision"], line, line, "Bool")
        if category_row and line == "Mithral":
            fixed = ("fixed_material_labels", row["category_revision"], line, line, "Bool")
        if category_row and line == "Improved Demonic Shield":
            fixed = ("fixed_wards_lore", 479912, line, "1", "Bool")
        if category_row and name.endswith("Marilith Chain") and re.fullmatch(r"Shatter \+\d+", line):
            fixed = ("fixed_sensory_defense", 431555, "Shatter", line.split("+")[1], "Enhancement")
        if category_row and name.endswith("Tourney Armor") and re.fullmatch(r"Protection \+\d+", line):
            fixed = ("fixed_ac_and_tier_labels", row["item_revision"], "Armor Class", line.split("+")[1], "Deflection")
        if fixed:
            table, rev, effect, value, bonus = fixed
            with SHARD.with_name(table + ".csv").open(newline="") as stream:
                anchors = [r for r in csv.DictReader(stream) if r["catalog_name"] == name and r["effect"] == effect]
            fields = ("item_path", "ml", "category", "slot", "item_revision", "position", "revision", "printed", "bonus_type", "copies")
            expected = [row["url"], str(row["ml"]), row["type"], row["slot"], str(row["item_revision"]),
                        str(fixed_position), str(rev), value, bonus, "2" if bow else "1"]
            if table == "fixed_item_feats":
                # Individual feat receipts use revision for the item page itself.
                fields = tuple("revision" if key == "item_revision" else key for key in fields)
            if (len(anchors) != 1 or [anchors[0].get(key) for key in fields] != expected
                    or any(a["name"] == effect for a in tail
                           if not (name == "Legendary Corroded Iron Figurine" and line == "Stunning +15"
                                   and a == dict(name="Stunning", type="Insight", value="6")))):
                raise ValueError(f"{name}: changed separate owner at {printed}")
            continue
        if line in retained:
            stat, bonus, value = retained[line]
            raw = dict(name=stat, type=bonus, value=value)
            if bonus is None:
                del raw["type"]
            if tail[raw_index:raw_index+1] != [raw] or tail.count(raw) != 1:
                raise ValueError(f"{name}: changed retained occurrence at {printed}")
            output.append(raw)
            raw_index += 1
            if revision == 690585 and line == "Void Lore IV":
                if grants[typed:typed+1] != [["Negative Lore", "Equipment", 14]]:
                    raise ValueError(f"{name}: changed Void Lore IV percentage")
                typed += 1
            if hammer_rank and stat == "Sonic Lore":
                if grants[typed:typed+1] != [[stat, bonus, rank + 10]]:
                    raise ValueError(f"{name}: changed elemental Lore percentage")
                typed += 1
            if ((dream and line == "Heroic Inspiration")
                    or (name == "The Unbreakable Divinity" and line == "Temperance of Spirit")
                    or (name in ("Cape of the Roc", "Legendary Cape of the Roc") and line == "Feather Falling")
                    or (name == "Epic Locus of Vol" and line in ("Fearsome", "Taint of Evil", "Manslayer"))
                    or (name == "Boots of Blessed Travels" and line == "Freedom of Movement")
                    or (name in ("Bugkickers", "Legendary Bugkickers") and line == "Crippling")):
                if grants[typed:typed+1] != [[stat, bonus, value]]:
                    raise ValueError(f"{name}: changed typed presence")
                typed += 1
            if shadow and printed == 2:
                typed += 1
            if line in ("Eternal Fire", "Dripping with Magma", "Angelic Grace") and category_row:
                if grants[typed:typed+1] != [[stat, bonus, value]]:
                    raise ValueError(f"{name}: changed typed fire effect")
                typed += 1
            if line == "Keen" and name == "The Inferno's Demands":
                if grants[typed:typed+1] != [[stat, bonus, value]]:
                    raise ValueError(f"{name}: changed typed presence")
                typed += 1
            if (bonus in ("Orb", "Implement") or stat == "Enhancement Bonus (Weapon)"
                    or (heartstone and stat in ("Enhancement Bonus (Armor)", "Physical Sheltering"))):
                if grants[typed:typed+1] != [[stat, bonus, int(value)]]:
                    raise ValueError(f"{name}: changed typed orb bonus")
                typed += 1
            continue
        if typed >= len(grants):
            raise ValueError(f"{name}: missing typed grant")
        stat, bonus, value = grants[typed]
        if name.endswith(" Abishai") and "Ring of the " in name:
            expected_types = ("Insight", "Quality", "Equipment")
            if revision in white_abishai_empower_sources or revision in red_abishai_maximize_sources:
                expected_types += ("Enhancement",)  # Exact reviewed separate Empower occurrence.
            if printed >= len(expected_types) or bonus != expected_types[printed]:
                raise ValueError(f"{name}: changed ring bonus type at {printed}")
        if any(label.rsplit(" ", 1)[0] == stat and label != line for label in staff_presence):
            raise ValueError(f"{name}: changed quarterstaff effect rank at {printed}")
        if stat in sword_presence_labels and line != sword_presence_labels[stat]:
            raise ValueError(f"{name}: changed printed sword effect rank at {printed}")
        special_literal = {
            ("Armor-Piercing", "Legendary"): f"Legendary Armor-Piercing {value}%",
            ("Armor-Piercing", "Insight"): f"Insightful Armor-Piercing {value}%",
            ("Combat Mastery", "Profane"): f"Profane Combat Mastery +{value}",
            ("Creeping Dust Lore", "Equipment"): f"Creeping Dust Lore +{value}%",
            ("Frozen Storm Lore", "Equipment"): f"Frozen Storm Lore +{value}%",
            ("Frozen Thunderstorm Lore", "Equipment"): f"Frozen Thunderstorm Lore +{value}%",
            ("Spell Focus Mastery", "Sacred"): f"Sacred Spell Focus Mastery +{value}",
            ("Spell Focus Mastery", "Profane"): f"Profane Spell Focus Mastery +{value}",
            ("Mystic Diversion", "Enhancement"): f"Mystic Diversion +{value}%",
            ("Deadly", "Legendary"): f"Legendary Deadly +{value}",
            ("Dodge", "Enhancement"): f"Dodge +{value}%",
            ("Doublestrike", "Enhancement"): f"Doublestrike {value}%",
            ("Mystic Diversion", "Quality"): f"Quality Mystic Diversion +{value}%",
            ("Fortification", "Insight"): f"Insightful Fortification +{value}%",
            ("False Life", "Profane"): f"Profane Lifeforce +{value}",
            ("False Life", "Vitality"): f"Vitality +{value}",
            ("Will Save", "Penalty"): f"Will Save {value}",
            ("Balance", "Penalty"): f"Balance {value}",
            ("Negative Amplification", "Profane"): f"Profane Negative Amplification +{value}",
            ("Well Rounded", "Profane"): f"Profane Well Rounded +{value}",
        }.get((stat, bonus))
        if name == "Wolfinson's Monocular Enhancer" and (stat, bonus) == ("Search", "Enhancement"):
            special_literal = f"Enhanced Search +{value}"
        if name == "Manual of Stealthy Pilfering" and bonus == "Exceptional" and stat in ("Dexterity Skills", "Intelligence Skills"):
            special_literal = f"{stat} - Exceptional Bonus +{value}"
        pack = row["item_revision"] in (685489, 685411)
        literal_presence = ((shield or category_weapon or pack) and bonus == "Bool" and value == 1 and line == stat)
        if shield and (stat, bonus) == ("Diversion", "Insight"):
            special_literal = f"Insightful Diversion +{value}%"
        if shield and (stat, bonus) == ("Incite", "Insight"):
            special_literal = f"Insightful Incite +{value}"
        # Shield receipts can print the same stat twice with distinct explicit bonus types.
        if pack and (stat, bonus) == ("Dodge", "Insight"):
            special_literal = f"Insightful Dodge +{value}%"
        if heartstone or forest_epic or forest_fortification or shield or name == "Perfected Jidz-Tet'ka" or row["item_revision"] in _TYPED_ACCESSORY_REVISIONS:
            ambiguous = sum(g[:2] == [stat, bonus] for g in grants) != 1
            collision = any((a["name"], a.get("type")) == (stat, bonus) for a in tail)
        else:
            ambiguous = sum(g[0] == stat for g in grants) != 1
            collision = any(a["name"] == stat for a in tail)
        if (type(value) is not int or ambiguous or collision
                or not (literal_presence or printed_numeric_matches(line, grants[typed])
                        or line == special_literal or ranked.get(line) == grants[typed])):
            raise ValueError(f"{name}: changed passive grant at {printed}")
        coords.append([printed, typed, len(output)])
        output.append(dict(name=stat, type=bonus, value=fmt(stat, value, bonus)))
        typed += 1
    if not coords or coords != row["coordinates"]:
        raise ValueError(f"{name}: changed passive grant coordinates")
    payload = [row, signature(name, receipt), len(tail)]
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if category_token:
        digest = hashlib.sha256((category_token + digest).encode()).hexdigest()
        return "partial:category:item:passive:" + digest, output + tail[raw_index:]
    return "partial:item:passive:" + digest, output + tail[raw_index:]


@lru_cache(maxsize=1)
def item_occurrence_hosts():
    path = SHARD.with_name("item_occurrence_prefixes.json")
    return json.loads(path.read_text())["records"]


@lru_cache(maxsize=1)
def _cooking_category_receipts():
    return json.loads(SHARD.with_name("cooking_category_receipts.json").read_text())


def heroic_mane_health(row, receipt):
    """#1365, rendered item r633261, #911 receipt 8177923954. Only ordinal zero."""
    if (row["name"] != "Lion's Mane" or row["url"] != "/page/Item:Lion%27s_Mane"
            or (row["revision"], row["ml"], row["slot"], row["type"]) != (633261, 14, "Necklace", "Neck items")
            or row["prefix"] != ["Insightful False Life", "Insightful Constitution +2",
                                 "Insightful Natural Armor Bonus +2", "Insightful Fortitude Save +1"]
            or row["positions"] != [[i, i, i] for i in range(4)]
            or row.get("fixed_health_tooltip") != {
                "position": 0, "text": "Insightful False Life: Passive +10 Insight bonus to Hit Points."}
            or receipt != {"revid": 633261, "affixes": [
                ["Constitution", "Insight", 2], ["Armor Class", "Insight Natural", 2],
                ["Fortitude Save", "Insight", 1]]}):
        raise ValueError("Recheck heroic Lion's Mane Insightful False Life receipt")
    return {"name": "False Life", "type": "Insight", "value": "10"}


def restore_item_occurrences(item, receipt, row):
    """Reinsert independently sourced top-level effects before resolving earlier owners."""
    name = item["name"]
    fields = ("name", "url", "ml", "slot", "type")
    if (not row or any(k in item and row[k] != item[k] for k in fields)
            or row["revision"] != receipt.get("revid") or receipt.get("unread")):
        raise ValueError(f"{name}: changed item occurrence receipt")
    tail = list(item["affixes"])
    digest = hashlib.sha256(json.dumps(
        [row, signature(name, receipt), tail, item["affix_carrier_source"]],
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if digest != item.get("occurrence_source"):
        raise ValueError(f"{name}: changed occurrence source, residual order or ownership")
    if "cooking_membership" in row:
        membership = row["cooking_membership"]
        label = membership.get("label")
        category = _cooking_category_receipts().get(label)
        # This carrier owns only presence of the printed category membership.
        # It neither infers nor changes the set definition or activation rules.
        # Coordinate zero is the already published raw-tail position.
        if (not category or membership != {"label": label, "path": category["path"],
                                          "revision": category["revision"]}
                or name not in category["names"] or row["prefix"] != [label]
                or row["positions"] != [[0, 0, 0]] or tail
                or item.get("affix_carrier_source") == "partial:item:occurrences"):
            raise ValueError(f"{name}: changed Cooking membership evidence or ownership")
        return [dict(name=label,type="Bool",value=1)]
    grants = receipt["affixes"]
    if name.startswith("Whisperchain (level ") or "qualifying_attack" in row:
        from src.qualifying_damage import WHISPERCHAIN
        ml = row["ml"]
        if ml not in WHISPERCHAIN:
            raise ValueError(f"{name}: unknown qualifying attack host")
        index, revision, enhancement, third, hp, hit, damage, comment = WHISPERCHAIN[ml]
        # Only the fourth typed grant is new. False Life stays in the raw tail
        # and its historical bucket is checked for drift, never sourced here.
        life = {20: "Improved", 30: "Greater", 40: "Superior"}[hp] + " False Life"
        scope = dict(raw_index=index, comment=comment, bonus="Insight", hit=hit, damage=damage,
                     condition="qualifying sneak attack", requires_rogue=False)
        if (name != f"Whisperchain (level {ml})" or row["revision"] != revision
                or row["url"] != f"/page/Item:Whisperchain_(level_{ml})"
                or (row["slot"], row["type"]) != ("Armor", "Light armor")
                or row["prefix"] != [f"+{enhancement} Enhancement Bonus", "Blurry", third,
                                     life, f"Insightful Sneak Attack Bonus +{hit}"]
                or row.get("qualifying_attack") != scope or row["positions"] != [[4, 3, 1]]
                or not item["affix_carrier_source"].startswith("partial:category:item:passive:")
                or tail != [dict(name="False Life", type="Enhancement", value=str(hp))]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enhancement],
                              ["Blurry", "Bool", 1], [third, "Bool", 1]]):
            raise ValueError(f"{name}: changed qualifying attack receipt, neighbors or ownership")
        grants = [*grants, ["Deception", "Insight", hit]]
    if name == "Greater Cunning Trinket":
        path = "/page/Item:Greater_Cunning_Trinket"
        marker, found_path = item.get("url_source"), item.get("url")
        bound = ((marker == "wiki_item_revision" and found_path is None)
                 or (marker in (None, "wiki_item_revision") and found_path == path))
        rule = dict(url="https://ddowiki.com/page/Efficient_Metamagic", revision=741329,
                    position=4, rank=1, discount_sp=2, stated_bonus_type=None,
                    scope="additional cost of Maximize",
                    stacking="highest like item effect; stacks with corresponding caster enhancement")
        if (not bound or (row["url"], row["slot"], row["type"], row["ml"], row["revision"]) !=
                (path, "Trinket", "Trinket items", 4, 690606)
                or row["prefix"] != ["Upgradeable - Tier 3", "Pirate Cleverness", "Enchantment Focus I",
                                     "Necromancy Focus I", "Efficient Metamagic - Maximize I"]
                or row["positions"] != [[1, 0, 0], [2, 1, 1], [3, 2, 2], [4, 3, 3]]
                or row.get("maximize_rule") != rule or tail
                or item["affix_carrier_source"] != "partial:item:occurrences"
                or grants != [["Pirate Cleverness", "Bool", 1], ["Enchantment Focus", "Equipment", 1],
                              ["Necromancy Focus", "Equipment", 1]]):
            raise ValueError(f"{name}: changed fixed Maximize rank, source or ownership")
        # This internal carrier remains rank 1; the existing value correction applies 2 SP.
        grants = [*grants, ["Efficient Metamagic - Maximize", "Enhancement", 1]]
    vulkoorim = {
        "Vulkoorim Dervish Robe": (10, 686684, 1, "partial:item:passive:",
            ["Armor Bonus +6", "Fortification +77%", "Exceptional Universal Spell Power +15"], 77),
        "Epic Vulkoorim Dervish Robe": (20, 686654, 2, "partial:lines:",
            ["Fortification +111%", "Exceptional Universal Spell Power +15"], 111),
    }.get(name)
    if vulkoorim:
        ml, rev, rank, prior_owner, before, fortification = vulkoorim
        label = "Efficient Metamagic - Maximize " + ("I" if rank == 1 else "II")
        proof = dict(position=len(before), feat="Maximize", rank=rank, discount_sp=rank * 2,
                     rules_path="/page/Efficient_Metamagic", rules_revision=741329, stated_bonus_type=None,
                     stacking="highest like item effect; stacks with similarly named enhancements")
        if ((row["url"], row["ml"], row["slot"], row["type"], row["revision"]) !=
                ("/page/Item:" + name.replace(" ", "_"), ml, "Armor", "Cloth armor", rev)
                or row["prefix"] != before + [label, "Disintegration Guard"]
                or row["positions"] != [[len(before), 2, 0]]
                or row.get("maximize_receipt") != proof
                or grants != [["Fortification", "Enhancement", fortification],
                             ["Universal Spell Power", "Exceptional", 15]]
                or not item["affix_carrier_source"].startswith(prior_owner) or tail):
            raise ValueError(f"{name}: changed Maximize source or ownership")
        # Preserve the rank given to the established earlier carrier. The optimizer
        # converts that rank once; the rule states no typed gameplay bonus.
        grants = [*grants, ["Efficient Metamagic - Maximize", "Enhancement", rank]]
    if name == "Epic Shaman's Beads":
        # Keep Shield owned by its existing source and preserve the prior ordered
        # carrier; this receipt takes only the fixed rank-II Maximize occurrence.
        proof = dict(position=3, feat="Maximize", rank=2, discount_sp=4,
                     rules_path="/page/Efficient_Metamagic", rules_revision=741329, stated_bonus_type=None,
                     stacking="highest like item effect; stacks with similarly named enhancements")
        if ((row["url"], row["ml"], row["slot"], row["type"], row["revision"]) !=
                ("/page/Item:Epic_Shaman%27s_Beads", 20, "Necklace", "Neck items", 689830)
                or row["prefix"] != ["Charisma +9", "Evocation Focus +6", "Shield +9",
                                     "Efficient Metamagic - Maximize II", "Yellow Augment Slot",
                                     "Colorless Augment Slot"]
                or row["positions"] != [[3, 2, 0]] or row.get("maximize_receipt") != proof
                or grants != [["Charisma", "Enhancement", 9], ["Evocation Focus", "Equipment", 6]]
                or not item["affix_carrier_source"].startswith("partial:lines:") or tail):
            raise ValueError(f"{name}: changed Maximize source or ownership")
        grants = [*grants, ["Efficient Metamagic - Maximize", "Enhancement", 2]]
    visor = {
        "Dream Visor (level 12)": (12, 649061, 10, "Colorless", 1,
            "The Prison of the Planes", "Dal Quor room's chest (Heroic Normal)",
            "8f800b31724e155d10213b88b03d17e29f2f2ec2cfebd1b2697176f7b435bb58"),
        "Dream Visor (level 13)": (13, 649052, 13, "Yellow", 1,
            "The Prison of the Planes", "Dal Quor room's chest (Heroic Hard)",
            "bbbb00b9081b05560a6417a03dbdce51077470e2f41d9203a6c9db1a43adae6e"),
        "Dream Visor (level 14)": (14, 649045, 15, "Yellow", 2,
            "The Prison of the Planes", "Dal Quor room's chest (Heroic Elite)",
            "9f7b1da77f8452cde1bf59116aae39f5d28b542ac51b5937101bb02aeff358ca"),
        "Dream Visor (level 23)": (23, 649066, 17, "Colorless", 3,
            "Return to Prison of the Planes", "Dal Quor room's chest (Epic Normal)",
            "a27499719b5fa6e33d55a10cb277d4a2980697c3cb05aad5aedcd142e23208a1"),
        "Dream Visor (level 24)": (24, 649050, 20, "Colorless", 4,
            "Return to Prison of the Planes", "Dal Quor room's chest (Epic Hard)",
            "5e7194c51dc45feb3b69d098025c4aac6c831e1a72a9f1e125d92b57f5cadc22"),
        "Dream Visor (level 25)": (25, 649069, 20, "Yellow", 5,
            "Return to Prison of the Planes", "Dal Quor room's chest (Epic Elite)",
            "d73af4aa55dbf56e71fffc5f91b5159879ceb9332ed32277adf61c5796a9b35f"),
    }.get(name)
    if visor:
        ml, rev, value, color, vision, quest, location, socket_sig = visor
        evidence = {"scope": "Passive", "bonus_type": "Competence", "skill": "Spot",
                    "position": 1, "value": value, "wiki_type": "Jewelry / Goggles",
                    "wiki_slot": "Eye", "quest": quest, "location": location, "color": color}
        # The roster resolver validates the socket-path signature before replacing
        # it with the canonical URL. Direct raw callers retain the signature.
        proof = "wiki_socket_path:" + socket_sig
        address_bound = ((item.get("url_source") == proof and "url" not in item)
                         or ("url_source" not in item and item.get("url") == row["url"]))
        # Spot only; the independent Dream Vision tuple remains in the raw tail.
        if ((row["url"], row["type"], row["slot"], row["ml"], row["revision"]) !=
                (f"/page/Item:Dream_Visor_(level_{ml})", "Eye items", "Goggles", ml, rev)
                or row["positions"] != [[1, 0, 1]]
                or row["prefix"] != [f"Dream Vision +{vision}", f"Spot +{value}", f"{color} Augment Slot"]
                or row.get("spot_receipt") != evidence
                or not address_bound or row.get("socket_path_signature") != proof
                or item["affix_carrier_source"] != "partial:item:occurrences"
                or grants != [["Spot", "Competence", value]]
                or tail != [dict(name="Dream Vision", type="Competence", value=str(vision))]):
            raise ValueError(f"{name}: changed Dream Visor Spot source or ownership")
    buckles = {
        "Buckle of Secrets": (8, 685051, 1),
        "Legendary Buckle of Secrets": (34, 685282, 2),
    }
    if name in buckles:
        level, revision, rank = buckles[name]
        label = "Efficient Metamagic - Empower " + ("I" if rank == 1 else "II")
        if (row["url"] != "/page/Item:" + name.replace(" ", "_")
                or (row["type"], row["slot"], row["ml"], row["revision"]) !=
                    ("Waist items", "Belt", level, revision)
                or row["prefix"] != [label, "Lamordia: Melancholic Slot (Accessory)",
                                     "Lamordia: Dolorous Slot (Accessory)", "Lamordia: Miserable Slot (Accessory)"]
                or row["positions"] != [[0, 0, 0]] or tail or grants
                or row.get("metamagic_receipt") != {"position": 0, "discount_sp": rank, "stated_bonus_type": None}
                or item["affix_carrier_source"] != "partial:item:occurrences"):
            raise ValueError(f"{name}: changed Buckle Empower source or ownership")
        # Keep the existing internal rank bucket; the Wiki does not label it.
        grants = [["Efficient Metamagic - Empower", "Enhancement", rank]]
    if name == "Bracers of the Spider Queen":
        if (row["url"] != "/page/Item:Bracers_of_the_Spider_Queen"
                or (row["type"], row["slot"], row["ml"], row["revision"]) !=
                    ("Wrist items", "Bracers", 11, 707256)
                or row["prefix"] != ["Necromancy Focus +4", "Insightful Necromancy Focus +2",
                                     "Efficient Metamagic - Empower I"]
                or row["positions"] != [[0, 0, 0], [1, 1, 1], [2, 2, 2]] or tail
                or grants != [["Necromancy Focus", "Equipment", 4], ["Necromancy Focus", "Insight", 2]]
                or row.get("metamagic_receipt") != {"position": 2, "discount_sp": 1, "stated_bonus_type": None}
                or item["affix_carrier_source"] != "partial:item:occurrences"):
            raise ValueError(f"{name}: changed heroic Spider Queen Empower source or ownership")
        # Existing internal encoding only; the tooltip gives no bonus type.
        grants = [*grants, ["Efficient Metamagic - Empower", "Enhancement", 1]]
    if name == "Belashyrra's Cleansed Scepter":
        # This item keeps its separate fixed +5 first-line owner and crafted choices.
        single = dict(name="Single-Mindedness", type="Bool", value=1)
        if (row["url"] != "/page/Item:Belashyrra%27s_Cleansed_Scepter"
                or (row["ml"], row["slot"], row["type"], row["revision"]) != (16, "Weapon", "Light Hammers", 690948)
                or row["prefix"] != ['+5 Enhancement Bonus', 'One of the following combinations:', 'Single-Mindedness', 'Efficient Metamagic - Empower II']
                or row["positions"] != [[3, 1, 1]]
                or row.get("metamagic_receipt") != {"position": 3, "discount_sp": 2, "stated_bonus_type": None}
                or row.get("crafting_scope") != "fixed outside choices"
                or item["crafting"] != ["One of the following combinations"]
                or tail != [single] or grants != [["Enhancement Bonus (Weapon)", "Enhancement", 5]]
                or not item["affix_carrier_source"].startswith("partial:item:first:")):
            raise ValueError(f"{name}: changed Scepter Empower source or ownership")
        # Keep the prior internal score bucket; the tooltip states no bonus type.
        grants = [*grants, ["Efficient Metamagic - Empower", "Enhancement", 2]]
    if name == "Legendary Mad Brew Bottle":
        _, grant = _mad_brew_quicken(item, receipt, row, tail, legendary=True)
        grants = [*grants, grant]
    if name == "Dawnbringer (level 28)":
        path = "/page/Item:Dawnbringer_(level_28)"
        marker, found_path = item.get("url_source"), item.get("url")
        proof = "wiki_socket_path:3e2b380b4dbe6dfb78781990ff804cf0814612efe23611356f6ce8bb217e4e2e"
        bound = ((marker == proof and found_path is None)
                 or (marker in (None, proof) and found_path == path))
        original_grants = [["Enhancement Bonus (Weapon)", "Enhancement", 12], ["Returning", "Bool", 1],
                           ["Deadly", "Competence", 11], ["Bloodletter", "Bool", 1]]
        evidence = dict(position=5, stat="Ranged Power", bonus_type="Enhancement", value=6,
                        preceding="Bloodletter VII", following="Flametouched Iron", sockets=["Orange"],
                        tooltip="This item provides a +6 Enhancement bonus to Ranged Power.")
        if (not bound or tail or grants != original_grants
                or item["affix_carrier_source"] != "partial:item:passive:66f56b6a788f1606e1aa4fe2bf61522be23d2303feafc940fa99a52f773edb8e"
                or (row["url"], row["ml"], row["slot"], row["type"], row["revision"])
                    != (path, 28, "Weapon", "Shurikens", 668737)
                or row["prefix"] != ["+12 Enhancement Bonus", "Returning", "Sovereign Vorpal", "Deadly XI",
                                     "Bloodletter VII", "Ranged Power +6", "Flametouched Iron", "Orange Augment Slot"]
                or row["positions"] != [[3, 2, 0], [4, 3, 1], [5, 4, 2]]
                or row.get("ranged_power_receipt") != evidence):
            raise ValueError(f"{name}: changed fixed Ranged Power evidence or ownership")
        grants = [*grants, ["Ranged Power", "Enhancement", 6]]
    drow_poison = {
        "Drow Outrunner Armor": (708474, 15, 5, 5, 7, 1, 2),
        "Legendary Drow Outrunner Armor": (647809, 28, 14, 10, 10, 2, 3),
    }.get(name)
    if drow_poison:
        revision, ml, armor, sr, resist, value, dc = drow_poison
        path = "/page/Item:" + name.replace(" ", "_")
        fixed = [["Enhancement Bonus (Armor)", "Enhancement", armor],
                 ["Spell Resistance", "Quality", sr], ["Resistance", "Resistance", resist],
                 ["Spell Save", "Quality", value]]
        prefix = [f"+{armor} Enhancement Bonus", f"Quality Spell Resistance +{sr}", f"Resistance +{resist}",
                  f"Quality Proof Against Poison +{value}", f"Quality Spell Save +{value}"]
        proof = dict(position=3, recipient="wearer", stat="magical poison saving throws", bonus_type="Quality",
                     value=value, natural_poison_immunity=True, magical_poison_natural_one_auto_failure=False,
                     magical_poison_dc_less_than_fortitude_plus=dc)
        if (tail or (row["url"], row["revision"], row["ml"], row["type"], row["slot"]) !=
                (path, revision, ml, "Light armor", "Armor")
                or not item["affix_carrier_source"].startswith("partial:category:item:passive:")
                or row["positions"] != [[3, 4, 0]] or row["prefix"] != prefix or grants != fixed
                or row.get("poison_proof_receipt") != proof):
            raise ValueError(f"{name}: changed Quality Proof Against Poison source or ownership")
        # Only the existing save-bonus row changes source. Record the tooltip's
        # other effects as evidence, not as additional modeled bonuses.
        grants = [*grants, ["Proof Against Poison", "Quality", value]]
    crownblade = {
        "Cloak of the Crownblade": (685088, 13, 69, 23, 7,
            "partial:lines:2b973de6b807ddd9c66bfbe146b7e189fd0600c619b7ee59c043a3fb8b6ac062"),
        "Legendary Cloak of the Crownblade": (685292, 33, 133, 44, 14,
            "partial:lines:77946d7d5014176d0ab91c2e6585ec8b2fafaf1fbaee3695bc2c0c3de34c2569"),
    }.get(name)
    if crownblade:
        rev, ml, incite, reduced, armor, owner = crownblade
        proof = dict(position=4, bonus_type="Legendary", value_percent=15, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Cloak", "Back items")
                or item["affix_carrier_source"] != owner or item.get("rare") is not True
                or row["prefix"] != [f"Incite +{incite}", f"Distant Incite +{reduced}",
                    f"Mystic Incite +{reduced}", f"Natural Armor +{armor}", "Legendary Conditioning +15%"]
                or grants != [["Incite", "Enhancement", incite], ["Distant Incite", "Enhancement", reduced],
                              ["Mystic Incite", "Enhancement", reduced], ["Armor Class", "Natural", armor]]
                or tail != [dict(name="Distant Incite", value=str(reduced))]
                or row["positions"] != [[4, 4, 1]] or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed Crownblade Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 15]]
    if name == "Duergarcraft Buckler":
        proof = dict(position=2, bonus_type="Legendary", value_percent=5,
                     target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:Duergarcraft_Buckler", 719252, 11, "Offhand", "Bucklers")
                or item["affix_carrier_source"] != "partial:category:item:passive:5f2b34ad18f13c8c8c53d1b2d91d9cd6a4eae1050a01dcababd9e43501e89ee3"
                or tail != [dict(name="Diversion", type="Insight", value="4")]
                or row["shield_bonus"] != 13 or row["positions"] != [[2, 2, 0]]
                or row["prefix"] != ["+5 Enhancement Bonus", "Shield Bashing +9%",
                                     "Legendary Conditioning +5%", "Guardbreaking"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", 5],
                              ["Guardbreaking", "Bool", 1]]
                or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed Duergarcraft Buckler Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 5]]
    duergar_large = {
        "Duergarcraft Large Shield": (719253, 11, 15, 5, 9, 11,
            "partial:category:item:passive:61fbade29dc19493ed11c58b12384fb609332e3b3a76fa2e446b98b36350a3ba"),
        "Legendary Duergarcraft Large Shield": (719247, 35, 38, 16, 24, 31,
            "partial:category:item:passive:9dea4b2a1dd0f312b0987fab9d08b15a489e160882933f226e0b6537150bb8e2"),
    }.get(name)
    if duergar_large:
        rev, ml, shield, enh, bashing, incite, owner = duergar_large
        proof = dict(position=2, bonus_type="Legendary", value_percent=15, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Large shields")
                or item["affix_carrier_source"] != owner or tail
                or row["shield_bonus"] != shield or row["positions"] != [[2, 3, 0]]
                or row["prefix"] != [f"+{enh} Enhancement Bonus", f"Shield Bashing +{bashing}%",
                                     "Legendary Conditioning +15%", "Guardbreaking", f"Quality Incite +{incite}"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enh], ["Guardbreaking", "Bool", 1],
                              ["Incite", "Quality", incite]]
                or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed large-shield Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 15]]
    duergar = {
        "Duergarcraft Small Shield": (719254, 11, 13, 5, 9, 4,
            "partial:category:item:passive:88d99f94c2f735d7087f39ecc5eb168ccc58fc9195e2c2cdfed71e676199553d"),
        "Legendary Duergarcraft Small Shield": (719249, 35, 35, 16, 24, 11,
            "partial:category:item:passive:449f05796d08d420dd858024904c28f0a5df0957dac0984b021870bd3e0f20a4"),
    }.get(name)
    if duergar:
        rev, ml, shield, enh, bashing, diversion, owner = duergar
        proof = dict(position=2, bonus_type="Legendary", value_percent=10, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Small shields")
                or item["affix_carrier_source"] != owner or tail
                or row["shield_bonus"] != shield or row["positions"] != [[2, 3, 0]]
                or row["prefix"] != [f"+{enh} Enhancement Bonus", f"Shield Bashing +{bashing}%",
                                     "Legendary Conditioning +10%", "Guardbreaking", f"Insightful Diversion +{diversion}%"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enh], ["Guardbreaking", "Bool", 1],
                              ["Diversion", "Insight", diversion]]
                or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed small-shield Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 10]]
    duergar_tower = {
        "Duergarcraft Tower Shield": (719251, 11, 17, 5, 23, 11,
            "partial:category:item:passive:2cd70806f0aa8f6e9a07b838d2e065916c6cbc36a1f69b4a26ad54fda770d7c8"),
        "Legendary Duergarcraft Tower Shield": (719250, 35, 41, 16, 62, 31,
            "partial:category:item:passive:4b559d706e42333d30d798bd93ecc9e93647da512f26f394bb653bc22d3830a8"),
    }.get(name)
    if duergar_tower:
        rev, ml, shield, enh, insight, quality, owner = duergar_tower
        proof = dict(position=2, bonus_type="Legendary", value_percent=20, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Tower shields")
                or item["affix_carrier_source"] != owner or tail
                or row["shield_bonus"] != shield or row["positions"] != [[2, 4, 0]]
                or row["prefix"] != [f"+{enh} Enhancement Bonus", f"Insightful Incite +{insight}",
                                     "Legendary Conditioning +20%", "Guardbreaking", f"Quality Incite +{quality}"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enh], ["Incite", "Insight", insight],
                              ["Guardbreaking", "Bool", 1], ["Incite", "Quality", quality]]
                or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed tower-shield Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 20]]
    fallen_age_buckler = {
        "Buckler of the Fallen Age": (628824, 13, 13, 5, 11, 7,
            "partial:category:item:passive:bc5ce108ceea8979658d5b10917b7f8d9d5ac24c8a944f13b8573c5322502dd9"),
        "Legendary Buckler of the Fallen Age": (631900, 33, 34, 15, 23, 14,
            "partial:category:item:passive:99d97413c7b2408c1afecc88dc58a848e4869a1f63ade086085f2618a08f5fc6"),
    }.get(name)
    if fallen_age_buckler:
        rev, ml, shield, enhancement, bashing, armor, owner = fallen_age_buckler
        proof = dict(position=4, bonus_type="Legendary", value_percent=5,
                     target="Maximum Hit Points")
        rough_hide = dict(position=3, bonus_type="Primal", value=armor, target="natural armor")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Bucklers")
                or item["affix_carrier_source"] != owner or row["shield_bonus"] != shield
                or tail or row["positions"] != [[3, 2, 0], [4, 3, 1]]
                or row.get("conditioning_receipt") != proof or row.get("rough_hide_receipt") != rough_hide
                or row["prefix"] != [f"+{enhancement} Enhancement Bonus", f"Shield Bashing +{bashing}%",
                                     "Shield Spikes", f"Rough Hide +{armor}", "Legendary Conditioning +5%"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enhancement],
                              ["Shield Spikes", "Bool", 1]]):
            raise ValueError(f"{name}: changed Fallen Age Buckler Rough Hide or Conditioning scope or occurrence ownership")
        grants = [*grants, ["Armor Class", "Primal Natural", armor], ["False Life (%)", "Legendary", 5]]
    fallen_age_large_shield = {
        "Large Shield of the Fallen Age": (631716, 13, 15, 5, 11, 27, 23,
            "partial:category:item:passive:62ac5bbf54921d37c161b3576056d585f31d3d22878a9a45955611095797f3f2"),
        "Legendary Large Shield of the Fallen Age": (700338, 33, 37, 15, 23, 59, 49,
            "partial:category:item:passive:d49cc1921b2f9c5bedfecac5552d81d47f6535f6889429114b398717b0c966cf"),
    }.get(name)
    if fallen_age_large_shield:
        rev, ml, shield, enhancement, bashing, incite, flat_hp, owner = fallen_age_large_shield
        proof = dict(position=4, bonus_type="Legendary", value_percent=15,
                     target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Large shields")
                or item["affix_carrier_source"] != owner or tail or row["shield_bonus"] != shield
                or row["positions"] != [[4, 3, 0]] or row.get("conditioning_receipt") != proof
                or row["prefix"] != [f"+{enhancement} Enhancement Bonus", f"Shield Bashing +{bashing}%",
                                     f"Insightful Incite +{incite}", f"Profane Lifeforce +{flat_hp}",
                                     "Legendary Conditioning +15%"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enhancement],
                              ["Incite", "Insight", incite], ["False Life", "Profane", flat_hp]]):
            raise ValueError(f"{name}: changed Fallen Age Large Shield Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 15]]
    fiendish = {
        "Fiendish Requisition": (699485, 11, 17, 5, "Bleeding 3", 10, 3,
            "partial:category:item:passive:b665abdbf26fd29087453a7b54e8010ddd0624676966e9daae71b37b0a929985"),
        "Legendary Fiendish Requisition": (700227, 35, 41, 16, "Revel in Blood (Piercing)", 25, 7,
            "partial:category:item:passive:780fcd4b052fd8d9400c7a0535f04adc764f7069834eb8bf9fd4839c743d6efa"),
    }.get(name)
    if fiendish:
        rev, ml, shield, enh, intermediate, bashing, unholy, owner = fiendish
        proof = dict(position=2, bonus_type="Legendary", value_percent=20, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Tower shields")
                or item["affix_carrier_source"] != owner or item.get("rare") is not True or tail
                or row["shield_bonus"] != shield or row["positions"] != [[2, 2, 0]]
                or row["prefix"] != [f"+{enh} Enhancement Bonus", intermediate,
                                     "Legendary Conditioning +20%", f"Shield Bashing +{bashing}%", f"Unholy {unholy}"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enh], ["Unholy", "Bool", 1]]
                or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed shield Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 20]]
    golden_buckler = {
        "Buckler of the Golden Age": (678597, 13, 14, 5, 11,
            "partial:category:item:passive:ab35348b208f50e99678a9ae47c7f94ca21256d9cb92d47a7b60ea76c35e3961"),
        "Legendary Buckler of the Golden Age": (678632, 33, 35, 15, 23,
            "partial:category:item:passive:2f7cb5336778b3b0b8d1013d250434f37a90a15a1b778ca1ca514b5c3611fed1"),
    }.get(name)
    if golden_buckler:
        rev, ml, shield, enh, bashing, owner = golden_buckler
        proof = dict(position=2, bonus_type="Legendary", value_percent=5, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Bucklers")
                or item["affix_carrier_source"] != owner or item.get("rare") is not True or tail
                or row["shield_bonus"] != shield or row["positions"] != [[2, 3, 0]]
                or row["prefix"] != [f"+{enh} Enhancement Bonus", f"Shield Bashing +{bashing}%",
                                     "Legendary Conditioning +5%", "Shield Spikes", "Guardbreaking"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enh], ["Shield Spikes", "Bool", 1],
                              ["Guardbreaking", "Bool", 1]]
                or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed Golden Age buckler Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 5]]
    golden_large = {
        "Large Shield of the Golden Age": (678599, 13, 18, 5, 11,
            "partial:category:item:passive:340f36f514cf3edd692aed93e60af2b6e691995138bf83027f530b20647ce5e3"),
        "Legendary Large Shield of the Golden Age": (678633, 33, 38, 15, 23,
            "partial:category:item:passive:48b1508c409ee6ece473f67b5230488b02a0562374c2c5a872ee661ec322da10"),
    }.get(name)
    if golden_large:
        rev, ml, shield, enh, bashing, owner = golden_large
        proof = dict(position=2, bonus_type="Legendary", value_percent=15, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Offhand", "Large shields")
                or item["affix_carrier_source"] != owner or item.get("rare") is not True or tail
                or row["shield_bonus"] != shield or row["positions"] != [[2, 3, 0]]
                or row["prefix"] != [f"+{enh} Enhancement Bonus", f"Shield Bashing +{bashing}%",
                                     "Legendary Conditioning +15%", "Shield Spikes", "Guardbreaking"]
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", enh], ["Shield Spikes", "Bool", 1],
                              ["Guardbreaking", "Bool", 1]]
                or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed Golden Age large shield Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", 15]]
    golden_legendary_shield = {
        "Legendary Small Shield of the Golden Age": (678634, 35, 10, 2, "Small shields",
            "partial:category:item:passive:51a5b16657fa4f2b3af07d3c4c61c3f3f71a491f2e7b156f933ee17c582d1bd0"),
        "Legendary Tower Shield of the Golden Age": (678622, 41, 20, 1, "Tower shields",
            "partial:category:item:passive:eb10d93a4e6d871fe1ad53f5efb7b319e3ce57a20c50567f96979ad4e1d075cb"),
    }.get(name)
    if golden_legendary_shield:
        rev, shield, percent, pos, kind, owner = golden_legendary_shield
        proof = dict(position=pos, bonus_type="Legendary", value_percent=percent, target="Maximum Hit Points")
        expected = [["Enhancement Bonus (Armor)", "Enhancement", 15]]
        if kind == "Small shields":
            expected += [["Shield Spikes", "Bool", 1], ["Guardbreaking", "Bool", 1]]
            prefix = ["+15 Enhancement Bonus", "Shield Bashing +23%", "Legendary Conditioning +10%",
                      "Shield Spikes", "Guardbreaking"]
        else:
            expected += [["Incite", "Insight", 59], ["False Life", "Profane", 49], ["Intimidate", "Insight", 10]]
            prefix = ["+15 Enhancement Bonus", "Legendary Conditioning +20%", "Insightful Incite +59",
                      "Profane Lifeforce +49", "Insightful Intimidate +10"]
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, 33, "Offhand", kind)
                or item["affix_carrier_source"] != owner or item.get("rare") is not True or tail
                or row["shield_bonus"] != shield or row["positions"] != [[pos, len(expected), 0]]
                or row["prefix"] != prefix or grants != expected or row.get("conditioning_receipt") != proof):
            raise ValueError(f"{name}: changed Golden Age Legendary shield Conditioning scope or occurrence ownership")
        grants = [*grants, ["False Life (%)", "Legendary", percent]]
    if name in ("Baphomet's Reign", "Legendary Heartshard"):
        ring = name == "Baphomet's Reign"
        expected = dict(position=0, bonus_type="Legendary", value_percent=15, target="Maximum Hit Points")
        label = "Legendary Conditioning +15%"
        if ring:
            ident = ("/page/Item:Baphomet%27s_Reign", 700300, 35, "Ring", "Finger items")
            prefix = [label, "Legendary Deadly +3", "Unstoppable Staggering Blow",
                      "Quality Sheltering +11", "Mind Drain"]
            residual = [dict(name="Mind Drain", type="Bool", value=1)]
            owner = "partial:item:passive:f4f367b3c9bc3c2d843eaafc4d98807f200ce8a69ead6dc525119f63f46b0e23"
            typed = [["Deadly", "Legendary", 3], ["Sheltering", "Quality", 11]]
            prior = item.get("artifact_source") == "wiki"
        else:
            ident = ("/page/Item:Legendary_Heartshard", 685361, 34, "Trinket", "Trinket items")
            prefix = [label, "Lamordia: Melancholic Slot (Accessory)", "Lamordia: Dolorous Slot (Accessory)",
                      "Lamordia: Miserable Slot (Accessory)", "Green Augment Slot", "Colorless Augment Slot",
                      "Sun Augment Slot"]
            residual, owner, typed = [], "partial:item:occurrences", []
            prior = (item.get("rare") is True and item.get("socket_source") == "wiki_tail"
                     and item.get("trinket_prefix_source") == "40f3f2ec534d24cea5c03572d73cfee79cbbb20227d519d87f4ef61dad608ae4")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) != ident
                or not prior or item["affix_carrier_source"] != owner or tail != residual or grants != typed
                or row["positions"] != [[0, 0, 0]] or row["prefix"] != prefix
                or row.get("conditioning_receipt") != expected):
            raise ValueError(f"{name}: changed first-line Conditioning scope or occurrence ownership")
        grants = [["False Life (%)", "Legendary", 15], *grants]
    chains = {
        "Chains of Yeenoghu": (699244, 11, 2, 62, "Blood Rage", "Blood Rage",
            "partial:item:passive:48511394a2bcf0b1e0cce625dea425eefa65722e4dcdc6803f0a1fc817da239c"),
        "Legendary Chains of Yeenoghu": (700046, 35, 5, 140, "Enhanced Bloodrage", "Bloodrage",
            "partial:item:passive:aeb9d353d82ff303cdc73263e8cfe0defc8630f2acb249af9335a4ba11f69b54"),
    }.get(name)
    if chains:
        rev, ml, accuracy, incite, printed_proc, residual_proc, owner = chains
        prefix = [f"Quality Accuracy +{accuracy}", printed_proc,
                  f"Incite +{incite}", "Legendary Conditioning +10%"]
        if ml == 11:
            prefix.append("Blue Augment Slot")
        expected = dict(position=3, bonus_type="Legendary", value_percent=10, target="Maximum Hit Points")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Necklace", "Neck items")
                or item["affix_carrier_source"] != owner
                or grants != [["Accuracy", "Quality", accuracy], ["Incite", "Enhancement", incite]]
                or tail != [dict(name=residual_proc, type="Bool", value=1)]
                or row["positions"] != [[3, 2, 1]] or row["prefix"] != prefix
                or row.get("conditioning_receipt") != expected):
            raise ValueError(f"{name}: changed Conditioning scope or occurrence ownership")
        # Carry the exact legacy storage literal to the unchanged Conditioning normalization.
        grants = [*grants, ["False Life (%)", "Legendary", 10]]
    reflection = {
        "Robe of the Warblade's Reflection": (685527, "Cloth armor",
            "e27855d434e4f02078f88eb062246f63073cda7822276755f5320fcad6cc3cc5"),
        "Docent of the Warblade's Reflection": (685123, "Docents",
            "e5baa54e8ec6b0359b2cadb126f5e14fb9d1817f4a3d8ba86c37e56dcb13c6de"),
        "Heavy Armor of the Warblade's Reflection": (685226, "Heavy armor",
            "19cd3c231f5ebcf5c50f00a080d517abe7e8e3c7c963b7525fd6b2d3c9e02b85"),
        "Light Armor of the Warblade's Reflection": (685449, "Light armor",
            "89f59cd09cd1823b8bfd51030df1aab81e5127ba28e1b8f3d6f21bdda365a0e5"),
        "Medium Armor of the Warblade's Reflection": (685466, "Medium armor",
            "6571ee97f360b26933a9ad328d1bcc92d43be390579cb4aec98f1507604fe280"),
        "Outfit of the Warblade's Reflection": (685488, "Cloth armor",
            "8d11116a6155afae7735ced3cf7b4591445b7dd895da6800d84ae57a0c9f6f64"),
    }.get(name)
    if reflection:
        revision, armor_type, owner = reflection
        url = "/page/Item:" + name.replace(" ", "_").replace("'", "%27")
        prefix = ["+15 Enhancement Bonus", "Accuracy +24", "Deadly +12",
                  "Shadow Striker", "Legendary Armor-Piercing 5%"]
        proof = dict(position=3, activation="Passive", components=[
            ["Doublestrike", "Profane", 3], ["Doubleshot", "Profane", 3],
            ["Melee Attack Speed", "Enhancement", 15], ["Ranged Attack Speed", "Enhancement", 20],
        ])
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                (url, revision, 33, "Armor", armor_type)
                or item["affix_carrier_source"] != "partial:category:item:passive:" + owner
                or tail or row["positions"] != [[3, 4, 0]] or row["prefix"] != prefix
                or row.get("shadow_striker_receipt") != proof
                or grants != [["Enhancement Bonus (Armor)", "Enhancement", 15], ["Accuracy", "Competence", 24],
                              ["Deadly", "Competence", 12], ["Armor-Piercing", "Legendary", 5]]):
            raise ValueError(f"{name}: changed Shadow Striker scope or occurrence ownership")
        # Preserve the existing presence flag and its downstream component expansion.
        grants = [*grants, ["Shadow Striker", "Bool", 1]]
    if name in ("Direbear Belt", "Legendary Direbear Belt"):
        legendary = name.startswith("Legendary ")
        rev, ml, value, natural, shelter = ((632114, 29, 5, 13, 17) if legendary else
                                              (629534, 5, 3, 4, 5))
        evidence = dict(position=1, target="wearer's natural armor", wiki_bonus_type="Primal", value=value)
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Belt", "Waist items")
                or item["affix_carrier_source"] != "partial:item:occurrences"
                or row["prefix"] != [f"Insightful Sheltering +{shelter}", f"Rough Hide +{value}",
                                     f"Natural Armor +{natural}", "Roar"]
                or row["positions"] != [[0, 0, 0], [1, 1, 1], [2, 2, 2]]
                or row.get("rough_hide_receipt") != evidence
                or grants != [["Sheltering", "Insight", shelter], ["Armor Class", "Natural", natural], ["Roar", "Bool", 1]]
                or tail != [{"name": "Roar", "type": "Bool", "value": 1}]):
            raise ValueError(f"{name}: changed Rough Hide source or occurrence order")
        # The rendered Rough Hide tooltip explicitly says Primal to natural armor.
        # Primal Natural is the existing AC bucket; the separate Natural grant remains.
        grants = [grants[0], ["Armor Class", "Primal Natural", value], *grants[1:]]
    single_rough_hide = {
        "Legendary Thorn Boots": (633078, 29, "Boots", "Feet items", 2, 5,
            "partial:item:passive:b7c53a30e854c354204e8ee7c8ae73ff4590c307b52ac8544e0b3a7580c91202",
            ["Bloody Thorns", "Wisdom +13", "Rough Hide +5", "Natural Armor +13"],
            [["Wisdom", "Enhancement", 13], ["Armor Class", "Natural", 13]]),
        # The live enchantment list excludes the separately displayed Rune Arm Imbue;
        # the existing ordered-numeric carrier still uses its own signed coordinate axis.
        "Corruption of Nature (level 15)": (664489, 15, "Offhand", "Rune Arms", 4, 3,
            "partial:lines:32414ba3f0e18469117df94acbbd2468f24007e8d36b2986414dd504ddf01820",
            ["Maximum Charge Tier: IV", "Acid Shot", "Corrosion +78", "Potency +52", "Rough Hide +3"],
            [["Acid Spell Power", "Equipment", 78], ["Potency", "Equipment", 52]]),
        "Corruption of Nature (level 16)": (664490, 16, "Offhand", "Rune Arms", 4, 3,
            "partial:lines:b7db6288789e53720569c90dc2aee5a3da39c474ba9a4b447b195d9101e370c7",
            ["Maximum Charge Tier: IV", "Acid Shot", "Corrosion +84", "Potency +56", "Rough Hide +3"],
            [["Acid Spell Power", "Equipment", 84], ["Potency", "Equipment", 56]]),
        "Corruption of Nature (level 17)": (664491, 17, "Offhand", "Rune Arms", 4, 4,
            "partial:lines:7c032f4d450412a79bd6a5ca87274f9086f6dc2e1382b85324aff55d640394de",
            ["Maximum Charge Tier: IV", "Acid Shot", "Corrosion +84", "Potency +56", "Rough Hide +4"],
            [["Acid Spell Power", "Equipment", 84], ["Potency", "Equipment", 56]]),
        "Corruption of Nature (level 22)": (664488, 22, "Offhand", "Rune Arms", 4, 4,
            "partial:lines:bae0d851e00f5b1c9c0d63482b8916063b75f2d0afe238fb51827bc646c9a1e8",
            ["Maximum Charge Tier: V", "Acid Shot", "Corrosion +102", "Potency +68", "Rough Hide +4", "Insightful Intelligence +3"],
            [["Acid Spell Power", "Equipment", 102], ["Potency", "Equipment", 68], ["Intelligence", "Insight", 3]]),
        "Corruption of Nature (level 23)": (664492, 23, "Offhand", "Rune Arms", 4, 5,
            "partial:lines:21d37b7e6f4859fc2f7e3587c4ce5cede3d100772fb4ff91d3a521399d4b6d78",
            ["Maximum Charge Tier: V", "Acid Shot", "Corrosion +108", "Potency +72", "Rough Hide +5", "Insightful Intelligence +3"],
            [["Acid Spell Power", "Equipment", 108], ["Potency", "Equipment", 72], ["Intelligence", "Insight", 3]]),
        "Corruption of Nature (level 24)": (629170, 24, "Offhand", "Rune Arms", 4, 6,
            "partial:lines:2d4bc5a77fe5f2d8f79573ab8fb6fbbb899e3c0396b3d8ba594b827585c5cfbd",
            ["Maximum Charge Tier: V", "Acid Shot", "Corrosion +114", "Potency +76", "Rough Hide +6", "Insightful Intelligence +3"],
            [["Acid Spell Power", "Equipment", 114], ["Potency", "Equipment", 76], ["Intelligence", "Insight", 3]]),
    }.get(name)
    if single_rough_hide:
        rev, ml, slot, kind, pos, armor, owner, prefix, prior_grants = single_rough_hide
        proof = dict(position=pos, bonus_type="Primal", value=armor, target="natural armor")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, slot, kind)
                or item["affix_carrier_source"] != owner or tail or grants != prior_grants
                or row["prefix"] != prefix or row["positions"] != [[pos, len(prior_grants), 0]]
                or row.get("rough_hide_receipt") != proof):
            raise ValueError(f"{name}: changed Rough Hide scope or occurrence ownership")
        grants = [*grants, ["Armor Class", "Primal Natural", armor]]
    manacles = {
        "Manacles of Ceaseless Toil (level 12)": (649530, 12, 4, 4,
            "partial:item:activated:cabad0612e5d90dd9e4a3cb1a1d112fdb014a777abad8337ae4bee25644731c6"),
        "Manacles of Ceaseless Toil (level 13)": (649537, 13, 5, 4,
            "partial:item:activated:67aa3477da74e938209f0e5492e5ae4b63a05336c9f4fdccb98af142f2051197"),
        "Manacles of Ceaseless Toil (level 14)": (649540, 14, 5, 5,
            "partial:item:activated:1d6c19a66b0fcafe3c9f84322f40e70e14f78084d1241a0500e3315aba97beae"),
        "Manacles of Ceaseless Toil (level 23)": (649544, 23, 7, 7,
            "partial:item:activated:2a42fc4392661639ccddbf712c3cd8c27d4eb8c6006c3bb7d44f62a6cd57c667"),
        "Manacles of Ceaseless Toil (level 24)": (649539, 24, 8, 8,
            "partial:item:activated:65c80405af4217427e4cc77ed0864b74502b340d839deeaa820dffc7f22ba7ff"),
        'Manacles of Ceaseless Toil (level 25)': (649547, 25, 8, 8,
            'partial:item:activated:bf3bdff5c5fb49ea7ad2a972f9a607d0ec009307ec774ded2595b21c1f97aeec'),
    }.get(name)
    if manacles:
        rev, ml, strength, constitution, owner = manacles
        proof = dict(position=0, spell="Remove Exhaustion", charges=3, caster_level=3, charges_per_day=3)
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), rev, ml, "Bracers", "Wrist items")
                or item["affix_carrier_source"] != owner or tail or row["positions"] != [[0, 2, 0]]
                or row.get("clicky_receipt") != proof
                or row["prefix"] != ["Remove Exhaustion — 3 Charges", f"Strength +{strength}", f"Constitution +{constitution}"]
                or grants != [["Strength", "Enhancement", strength], ["Constitution", "Enhancement", constitution]]):
            raise ValueError(f"{name}: changed Remove Exhaustion scope or occurrence ownership")
        grants = [*grants, ["Remove Exhaustion clicky", "Bool", 1]]
    blooming = {
        "Blooming Gauntlets": (689433, 5, 3, 2, 50, 12,
            "partial:lines:a705f7ec6b75063055cd96163a3b05da54301b1c405c9339846d534dc206e3b5"),
        "Epic Blooming Gauntlets": (689444, 27, 7, 4, 195, 41,
            "partial:lines:79ac1caa4c59457d631565d211661ef12e0b169af92519f95c0183738a41fc31"),
    }.get(name)
    if blooming:
        revision, ml, conj, pen, amount, hp, owner = blooming
        proof = dict(position=2, target="Incapacitation range", bonus_type="Enhancement", value=amount)
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), revision, ml, "Gloves", "Hand items")
                or item["affix_carrier_source"] != owner or tail or row["positions"] != [[2, 3, 0]]
                or row["prefix"] != [f"Conjuration Focus +{conj}", f"Insightful Spell Penetration +{pen}",
                                     f"Undying +{amount}", f"Profane Lifeforce +{hp}"]
                or grants != [["Conjuration Focus", "Equipment", conj], ["Spell Penetration", "Insight", pen],
                              ["False Life", "Profane", hp]]
                or row.get("undying_receipt") != proof):
            raise ValueError(f"{name}: changed Undying scope or occurrence ownership")
        # Keep the established display alias and distinct Profane HP.
        grants = [*grants, ["Undying", "Enhancement", amount]]
    bodysnatcher = {
        "Bodysnatcher's Bracers": (685041, 8, 1, 65,
            "partial:item:passive:50f54ef80ea79a7c50c432710b11e5c59a25043a6026d0ca7319795d9b667fc6",
            "fb8b98a0c596147fe692320a69c4a68d0d630fa89a64b6c0a36d7c6bb33bb7e8"),
        "Legendary Bodysnatcher's Bracers": (685274, 34, 5, 285,
            "partial:item:passive:1fe78fa5344902b5ad717f05f8192af775ed19c801c57da242435d0b6e7802fb",
            "387475143462999ab521913d0e3b9f7b2fd9f4f5faead5442508e18565ef74b9"),
    }.get(name)
    if bodysnatcher:
        revision, ml, accuracy, amount, owner, wrist = bodysnatcher
        url = "/page/Item:" + name.replace(" ", "_").replace("'", "%27")
        proof = dict(position=1, target="Incapacitation range", bonus_type="Enhancement", value=amount)
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                (url, revision, ml, "Bracers", "Wrist items")
                or item["affix_carrier_source"] != owner or item.get("wrist_prefix_source") != wrist
                or tail or row["positions"] != [[1, 1, 0]]
                or row["prefix"] != [f"Legendary Accuracy +{accuracy}", f"Undying +{amount}",
                                     "Lamordia: Melancholic Slot (Accessory)", "Lamordia: Dolorous Slot (Accessory)"]
                or grants != [["Accuracy", "Legendary", accuracy]]
                or row.get("undying_receipt") != proof):
            raise ValueError(f"{name}: changed Undying scope or occurrence ownership")
        grants = [*grants, ["Undying", "Enhancement", amount]]
    additional_undying = {
        "Death's Deferral": (
            "/page/Item:Death%27s_Deferral", 685114, 33, "Boots", "Feet items", 2, 285,
            "partial:lines:c80d983bd9feaa79a2f8a6015e7833aec59964cac7a6becfcc6786e8f27b7a43",
            ["Insightful Accuracy +11", "Quality Deadly +3", "Undying +285", "Sealed in Undeath"],
            [["Accuracy", "Insight", 11], ["Deadly", "Quality", 3]],
            {"seal_source": 601291},
        ),
        "Drow Priestess' Mantle": (
            "/page/Item:Drow_Priestess%27_Mantle", 708335, 11, "Armor", "Cloth armor", 3, 80,
            "partial:category:lines:64dfa8f3d86b6798ec89bf1b80ffcbc59c52604edb67fd4084a765b47af0543c",
            ["+5 Enhancement Bonus", "Power of the Dark Restoration +80", "Potency +49",
             "Undying +80", "Insightful Void Lore +8%"],
            [["Enhancement Bonus (Armor)", "Enhancement", 5], ["Power of the Dark Restoration", "Equipment", 80],
             ["Potency", "Equipment", 49]],
            {"rare": True, "cloth_prefix_source": "a1af6053bca78e203abe571b8e6ed9e5e6cf9c4869c743c1523016c1b9fcca73"},
        ),
        "Legendary Drow Priestess' Mantle": (
            "/page/Item:Legendary_Drow_Priestess%27_Mantle", 718243, 35, "Armor", "Cloth armor", 3, 300,
            "partial:category:lines:3d18ceb8173e661113f44f403c67b7b81a5243af7174dfa38d67f06d3e0ca039",
            ["+16 Enhancement Bonus", "Power of the Dark Restoration +163", "Potency +114",
             "Undying +300", "Insightful Void Lore +14%"],
            [["Enhancement Bonus (Armor)", "Enhancement", 16], ["Power of the Dark Restoration", "Equipment", 163],
             ["Potency", "Equipment", 114]],
            {"rare": True, "cloth_prefix_source": "5af001f1b96551b20624e76126b61d34265232fe832e47141c1b508f20bbe25d"},
        ),
        "Helm of Eternal Day": (
            "/page/Item:Helm_of_Eternal_Day", 685227, 13, "Helm", "Head items", 0, 90,
            "partial:item:passive:6e51d0e7d5a3da0b003765e4e4a46c1ef7c83da2dce796b4309fa25b365ad529",
            ["Undying +90", "Insightful Physical Sheltering +8", "Quality Fortification +21%", "Profane Lifeforce +23"],
            [["Physical Sheltering", "Insight", 8], ["Fortification", "Quality", 21], ["False Life", "Profane", 23]],
            {},
        ),
        "Legendary Helm of Eternal Day": (
            "/page/Item:Legendary_Helm_of_Eternal_Day", 685365, 33, "Helm", "Head items", 0, 270,
            "partial:item:passive:f278e09fbcccd681326df651f9003bec532d99feb27e83babaaceb581d69f2ad",
            ["Undying +270", "Insightful Physical Sheltering +18", "Quality Fortification +38%", "Profane Lifeforce +49"],
            [["Physical Sheltering", "Insight", 18], ["Fortification", "Quality", 38], ["False Life", "Profane", 49]],
            {},
        ),
    }.get(name)
    if additional_undying:
        url, revision, ml, slot, kind, pos, amount, owner, prefix, original_grants, peers = additional_undying
        proof = dict(position=pos, target="Incapacitation range", bonus_type="Enhancement", value=amount)
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                (url, revision, ml, slot, kind)
                or item["affix_carrier_source"] != owner or tail
                or any(item.get(key) != value for key, value in peers.items())
                or row["positions"] != [[pos, len(original_grants), 0]]
                or row["prefix"] != prefix or grants != original_grants
                or row.get("undying_receipt") != proof):
            raise ValueError(f"{name}: changed Undying scope or occurrence ownership")
        grants = [*grants, ["Undying", "Enhancement", amount]]
    coins = {
        "Souvenir Coin": (685534, 8, 3, 5, "4614e69ec429c932c84588b29eb26f563708fa131e7e9ce708d29f2c65dca694"),
        "Legendary Souvenir Coin": (685432, 34, 5, 10, "932d220c86c228961d70d44d07e075306738156dbf9e79bc9a90018804805303"),
    }.get(name)
    if coins:
        revision, ml, seeker, skills, trinket_owner = coins
        label = f"Exceptional Seeker +{seeker}"
        proof = dict(position=0, printed=label, stated_bonus_type="Insight", confirmation=seeker,
                     critical_damage_before_multipliers=seeker)
        # The item-local tooltip explicitly states Insight, although the list says Exceptional.
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), revision, ml, "Trinket", "Trinket items")
                or item["affix_carrier_source"] != "partial:item:occurrences"
                or item.get("trinket_prefix_source") != trinket_owner or tail
                or row["prefix"] != [label, f"Exceptional Alluring Skills +{skills}"]
                or row["positions"] != [[0, 0, 0], [1, 1, 1]]
                or grants != [["Seeker", "Insight", seeker], ["Alluring Skills Bonus", "Exceptional", skills]]
                or row.get("seeker_tooltip_receipt") != proof):
            raise ValueError(f"{name}: changed Seeker tooltip or trinket occurrence ownership")
        # Reconstruct the reviewed structural representation, not the applied bonus type.
        # The independent Wiki harvest overlays the verified Insight grant in place.
        grants = [["Seeker", "Exceptional", seeker], grants[1]]
    golden_coins = {
        "Golden Souvenir Coin": (685190, 8, 3, "ee8db83402a03bacdec777e84210b612552edc1aebcfbb6764948ff5a9195855"),
        "Legendary Golden Souvenir Coin": (685340, 34, 5, "15db003dc88d99cf8c1445b56dcdcc6ad31ade3c7975ef7445907a555735ebdb"),
    }.get(name)
    if golden_coins:
        revision, ml, seeker, trinket_owner = golden_coins
        label = f"Exceptional Seeker +{seeker}"
        proof = dict(position=0, printed=label, stated_bonus_type="Insight", confirmation=seeker,
                     critical_damage_before_multipliers=seeker)
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + name.replace(" ", "_"), revision, ml, "Trinket", "Trinket items")
                or item["affix_carrier_source"] != "partial:item:occurrences"
                or item.get("trinket_prefix_source") != trinket_owner or item.get("rare") is not True
                or tail or row["prefix"] != [label] or row["positions"] != [[0, 0, 0]]
                or grants != [["Seeker", "Insight", seeker]] or row.get("seeker_tooltip_receipt") != proof):
            raise ValueError(f"{name}: changed Golden Coin tooltip or rare trinket occurrence ownership")
        # Reproduce the reviewed structural engraving; the Wiki overlay applies Insight once.
        grants = [["Seeker", "Exceptional", seeker]]
    charge_rate = {
        "Echoes of Night": (691101, 4, 5, "II", 56, 8, 2),
        "Legendary Echoes of Night": (690528, 33, 30, "V", 156, 23, 11),
        "Rune Arm of Nature's Wrath": (690561, 13, 20, "IV", 43, 13, 4),
        "Legendary Rune Arm of Nature's Wrath": (690542, 33, 30, "V", 78, 23, 11),
        "Rune Arm of the Great Decay": (690562, 13, 20, "IV", 43, 13, 4),
        "Legendary Rune Arm of the Great Decay": (690543, 33, 30, "V", 78, 23, 11),
    }.get(name)
    if charge_rate:
        rev, ml, rate, tier, power, lore, focus = charge_rate
        nature = rev in (690561, 690542)
        decay = rev in (690562, 690543)
        if nature:
            shot, printed_power, stat, power_type, lore_stat = (
                "Bee Shot", "Insightful Impulse", "Force Spell Power", "Insight", "Kinetic Lore")
        elif decay:
            shot, printed_power, stat, power_type, lore_stat = (
                "Acid Shot", "Insightful Corrosion", "Acid Spell Power", "Insight", "Acid Lore")
        else:
            shot, printed_power, stat, power_type, lore_stat = (
                "Sonic Blast", "Resonance", "Sonic Spell Power", "Equipment", "Sonic Lore")
        evidence = dict(position=5, value_percent=rate, bonus_type="Enhancement",
                        affected_rune_arm="this rune arm", stat="charge rate")
        url = "/page/Item:" + name.replace(" ", "_").replace("'", "%27")
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                (url, rev, ml, "Offhand", "Rune Arms")
                or not item["affix_carrier_source"].startswith("partial:lines:")
                or (nature and item.get("rare") is not True)
                or (decay and "rare" in item)
                or tail or row["prefix"] != [
                    f"Maximum Charge Tier: {tier}", shot, f"{printed_power} +{power}",
                    f"{lore_stat} +{lore}%", f"Rune Arm Focus +{focus}", f"Rune Arm Charge Rate: {rate}%"]
                or row["positions"] != [[5, 3, 0]] or row.get("charge_rate_receipt") != evidence
                or grants != [[stat, power_type, power], [lore_stat, "Equipment", lore],
                              ["Rune Arm Focus", "Equipment", focus]]):
            raise ValueError(f"{name}: changed item-local Charge Rate source or occurrence order")
        # Rebuild the signed residual before the independent numeric lines are restored.
        grants = [*grants, ["Rune Arm Charge Rate", "Enhancement", rate]]
    locket = {
        "Death's Locket (level 23)": (23, 649049, '/page/Item:Death%27s_Locket_(level_23)', 1, ['Deathblock', 'Resistance +7', 'Negative Energy Absorption - 10 Charges (Recharged/Day: 10)'], {'wiki_type': 'Jewelry / Necklace', 'wiki_slot': 'Neck', 'quest': 'Return to Prison of the Planes', 'location': "Dolurrh room's chest (Epic Normal); Return to Gianthold, quest chain end reward", 'colors': [], 'value': 7, 'scope': 'Passive', 'bonus_type': 'Resistance', 'stats': ['Fortitude', 'Reflex', 'Will']}),
        "Death's Locket (level 24)": (24, 649059, '/page/Item:Death%27s_Locket_(level_24)', 1, ['Deathblock', 'Resistance +7', 'Negative Energy Absorption - 10 Charges (Recharged/Day: 10)', 'Colorless Augment Slot'], {'wiki_type': 'Jewelry / Necklace', 'wiki_slot': 'Neck', 'quest': 'Return to Prison of the Planes', 'location': "Dolurrh room's chest (Epic Hard)", 'colors': ['Colorless'], 'value': 7, 'scope': 'Passive', 'bonus_type': 'Resistance', 'stats': ['Fortitude', 'Reflex', 'Will']}),
        "Death's Locket (level 25)": (25, 649041, "/page/Item:Death%27s_Locket_(level_25)", 1, ['Deathblock', 'Resistance +7', 'Negative Energy Absorption - 10 Charges (Recharged/Day: 10)', 'Yellow Augment Slot'], {'wiki_type': 'Jewelry / Necklace', 'wiki_slot': 'Neck', 'quest': 'Return to Prison of the Planes', 'location': "Dolurrh room's chest (Epic Elite)", 'colors': ['Yellow'], 'value': 7, 'scope': 'Passive', 'bonus_type': 'Resistance', 'stats': ['Fortitude', 'Reflex', 'Will']}),
    }.get(name)
    if locket:
        ml, rev, path, position, prefix, evidence = locket
        # The structural loader validates and resolves wiki_item_revision first.
        address_bound = ((item.get("url_source") == "wiki_item_revision" and "url" not in item)
                         or ("url_source" not in item and item.get("url") == path))
        if ((row["url"], row["type"], row["slot"], row["ml"], row["revision"]) !=
                (path, "Neck items", "Necklace", ml, rev)
                or row["positions"] != [[position, 0, 0]] or row["prefix"] != prefix
                or row.get("resistance_receipt") != evidence or not address_bound
                or item["affix_carrier_source"] != "partial:item:occurrences"
                or grants != [["Resistance", "Resistance", 7]]
                or tail != [dict(name="Negative Energy Absorption clicky", type="Bool", value=1)]):
            raise ValueError(f"{name}: changed Death's Locket Resistance source or ownership")
    if name in ("Epic Buckler of the Demonic Soldier", "Epic Shield of the Demonic Soldier"):
        buckler = name.startswith("Epic Buckler")
        rev, item_type = (629887, "Bucklers") if buckler else (630410, "Small shields")
        path = "/page/Item:" + name.replace(" ", "_")
        typed = [["Enhancement Bonus (Armor)", "Enhancement", 12], ["Impact", "Bool", 1],
                 ["Magical Sheltering", "Quality", 2]]
        prefix = ["+12 Enhancement Bonus", "Dazing VII", "Impact", "Quality Magical Sheltering +2", "Melee Power +6"]
        positions = [[4, 3, 1]] if buckler else [[2, 1, 1], [3, 2, 2], [4, 3, 3]]
        power = dict(position=4, stat="Melee Power", bonus_type="Enhancement", value=6, provider="item",
                     stated_trigger=None, preceding="Quality Magical Sheltering +2", following="Purple Augment Slot",
                     quest="Demon Assault", chest="End chest", sockets=["Purple"])
        # Preserve the separate raw Dazing fallback; its stacking type is not
        # independently established by the Melee Power tooltip.
        expected_tail = [dict(name="Dazing", type="Enhancement", value="12")]
        expected_owner = "partial:category:item:passive:" if buckler else "partial:category:0:0:"
        if (tail != expected_tail or (row["url"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                (path, rev, 28, "Offhand", item_type)
                or not item["affix_carrier_source"].startswith(expected_owner)
                or row.get("shield_bonus") != 17 or row["positions"] != positions or row["prefix"] != prefix
                or grants != typed or row.get("melee_power_receipt") != power):
            raise ValueError(f"{name}: changed scoped Melee Power source or ownership")
        grants = [*grants, ["Melee Power", "Enhancement", 6]]
    if name == "Lion's Mane":
        health = heroic_mane_health(row, receipt)
        if tail or item["affix_carrier_source"] != "partial:item:occurrences":
            raise ValueError("Changed heroic Lion's Mane occurrence owner")
        # Reconstruct historical intake. The direct tooltip corrects the type at harvest.
        grants = [[health["name"], "Enhancement", int(health["value"])], *grants]
    if name == "Epic Lion's Mane":
        printed = "Improved Insightful False Life"
        tooltip = {"position": 0, "text": f"{printed}: Passive +20 Insight bonus to Hit Points."}
        if ((row["url"], row["revision"], row["ml"], row["slot"], row["type"])
                != ("/page/Item:Epic_Lion%27s_Mane", 630208, 28, "Necklace", "Neck items")
                or row["prefix"] != [printed, "Insightful Constitution +4",
                                     "Insightful Natural Armor Bonus +5", "Insightful Fortitude Save +3"]
                or row["positions"] != [[0, 0, 0], [1, 1, 1], [2, 2, 2], [3, 3, 3]]
                or row.get("fixed_health_tooltip") != tooltip or tail
                or item["affix_carrier_source"] != "partial:item:occurrences"
                or grants != [["Constitution", "Insight", 4], ["Armor Class", "Insight Natural", 5],
                              ["Fortitude Save", "Insight", 3]]):
            raise ValueError(f"{name}: changed explicit Insightful False Life source or owner")
        grants = [["False Life", "Insight", 20], *grants]
    previous = (-1, -1, -1)
    for printed, typed, residual in row["positions"]:
        if (not all(a < b for a, b in zip(previous, (printed, typed, residual)))
                or printed >= len(row["prefix"]) or typed >= len(grants) or residual > len(tail)):
            raise ValueError(f"{name}: invalid occurrence coordinates")
        previous = (printed, typed, residual)
        stat, bonus, value = grants[typed]
        affix = {"name": stat, "type": bonus, "value": fmt(stat, value, bonus)}
        if grants.count(grants[typed]) != 1 or affix in tail:
            raise ValueError(f"{name}: duplicate occurrence")
        tail.insert(residual, affix)
    return tail


def armor_effect_affixes(item):
    name = item["name"]
    from src import harvest_meta, wiki_armor_effects
    meta_path = Path(harvest_meta.SHARD_PATH)
    metadata = _records(meta_path, meta_path.stat().st_mtime_ns).get(name, {})
    row = wiki_armor_effects.armor_effect_hosts().get(name)
    restored = wiki_armor_effects.restore(item, row, metadata)
    return row["revision"], restored


# #911 receipts 8142390759 and 8204316275. Restore the historical rank
# before its signed literal neighbor, never a second time at the carrier.
_LITERAL_VOID = {
    "Death's Touch": (742294, "d6ed9df356178079305b000b032aac82ac5be1a0c4bf22cefeefb363bc394e20"),
}


def restore_literal_void(item, literal):
    name = item["name"]
    if name not in _LITERAL_VOID:
        return item
    def record(filename):
        path = SHARD.with_name(filename)
        return _records(path, path.stat().st_mtime_ns).get(name)
    return dict(item, affixes=_roman_void_tail(
        item, record(SHARD.name), literal, record("void_lore_effect_receipts.json"),
        record("passive_item_prefix_rows.json")))


def _roman_void_tail(item, receipt, literal=None, proof=None, prefix=None):
    """Recover the signed historical rank before the ordinary typed overlay supplies the percentage."""
    name = item["name"]
    identity, revision, position, numeral, percent = ROMAN_VOID_LORE[name]
    path = SHARD.with_name("roman_element_lore.json")
    members = _lore_members(path, path.stat().st_mtime_ns).get(name)
    if name in _LITERAL_VOID:
        from src.wiki_literal_grants import digest
        current, seal = _LITERAL_VOID[name]
        if (digest([proof, literal, receipt, prefix, item.get("affix_carrier_source")]) != seal
                or item.get("literal_wiki_source") != digest(literal)
                or proof["revision"] != current or proof["retained_revision"] != revision
                or proof["printed_index"] != position
                or proof["ordered_labels"][:len(prefix["lines"])] != prefix["lines"]
                or prefix["lines"][position] != f"Void Lore {numeral}"):
            raise ValueError(f"{name}: changed Void Lore effect or neighboring ownership")
        position = proof["typed_index"]
    rank = {"VI": "6", "III": "3", "IV": "4"}[numeral]
    expected = {"stat": "Void Lore", "numeral": numeral, "from": rank, "to": str(percent),
                "category": f"Category:Void Lore {numeral} items"}
    grants = receipt.get("affixes", [])
    typed = ["Negative Lore", "Equipment", percent]
    if (item.get("affixes") != [] or members != [expected]
            or any(item.get(k, v) != v for k, v in zip(("url", "ml", "type", "name", "slot"), identity))
            or receipt.get("revid") != revision or receipt.get("unread")
            or grants[position:position + 1] != [typed] or grants.count(typed) != 1):
        raise ValueError(f"{name}: changed Roman Void Lore receipt")
    return [{"name": "Negative Lore", "type": "Equipment", "value": rank}]


# Direct Wiki observations on #911 (2026-12-27 UTC), rule receipt 8107689976:
# https://ddowiki.com/index.php?title=Arcane_Casting_Dexterity&oldid=270270
# https://ddowiki.com/index.php?title=Arcane_spell_failure&oldid=723385
# Reduces total arcane spell failure, highest global item reduction only.
# "Untyped" is solely the existing #1429 catalog key. No formal type stated.
_ACD = "Arcane Casting Dexterity"
_ACD_RANKS = {"Lesser " + _ACD: "5", _ACD: "10", "Greater " + _ACD: "15"}
# Host: revision, ML, slot, printed ordinal, exact rank, first signed owner.
_ACD_HOSTS = {
    # 8107394754, 8107971788, 8108534251. Restore before independent Diversion.
    "Nether Grasps (level 16)": (649299, 16, "Gloves", 1, "Lesser " + _ACD, "armor"),
    "Nether Grasps (level 17)": (649309, 17, "Gloves", 1, "Lesser " + _ACD, "literal"),
    "Nether Grasps (level 18)": (649290, 18, "Gloves", 1, "Lesser " + _ACD, "literal"),
    "Nether Grasps (level 23)": (649253, 23, "Gloves", 1, "Lesser " + _ACD, "literal"),
    "Nether Grasps (level 24)": (649313, 24, "Gloves", 1, _ACD, "literal"),
    "Nether Grasps (level 25)": (649311, 25, "Gloves", 1, _ACD, "literal"),
    # 8111054679, 8111732956
    "Echo of the Artblade": (678601, 13, "Weapon", 4, "Greater " + _ACD, "passive"),
    "Legendary Echo of the Artblade": (678635, 33, "Weapon", 4, "Greater " + _ACD, "passive"),
    "Epic Fanged Gloves": (684801, 27, "Gloves", 0, _ACD, "passive"),
    # 8110475961, 8110769685, 8112041631
    "Arcane Armor": (708260, 18, "Armor", 4, _ACD, "numeric"),
    "Epic Arcane Armor": (665901, 26, "Armor", 4, _ACD, "numeric"),
    "Seven Fingered Gloves": (634554, 9, "Gloves", 3, _ACD, "numeric"),
    "Mythic Arcane Armor": (708601, 26, "Armor", 4, "Greater " + _ACD, "numeric"),
    "Seeker Tap of Spellsight": (634547, 16, "Quiver", 1, _ACD, "armor_prefix"),
}


def _acd_tail(item, row, typed):
    name = item["name"]
    revision, ml, slot, pos, label, owner = _ACD_HOSTS[name]
    url = "/page/Item:" + name.replace(" ", "_")
    lines = row["lines"]
    if (item["affixes"] != [] or row["item_revision"] != revision or typed["revid"] != revision
            or row["name"] != name or row["ml"] != ml or row["slot"] != slot or row["url"] != url
            or any(item.get(k, v) != v for k, v in (("ml", ml), ("slot", slot), ("url", url)))
            or lines[pos:pos+1] != [label] or sum(line in _ACD_RANKS for line in lines) != 1
            or (owner in ("armor", "literal") and row.get("effect_revision") != 270270)
            or typed.get("unread") or any(a[0] in _ACD_RANKS for a in typed["affixes"])):
        raise ValueError(f"{name}: changed casting dexterity receipt or duplicate ownership")
    return [dict(name=_ACD, type="Untyped", value=_ACD_RANKS[lines[pos]])]


# Only ACD is sourced at the newer revision. Bind its rendered text to the
# original ordered row, typed neighbors and their independently signed owners.
_ACD_EFFECTS = {
    "Mythic Arcane Armor": (745188, "7b9d988824fa3943c38a84f6bd5ca660a1de9f75e7c260d3fb8115320096136d"),
    "Seeker Tap of Spellsight": (744178, "cdb4b594a35f26e9ad549e96a72ff02020c89d724237c9ad72f924c64503ca57"),
}


def _separate_acd_tail(item, proof, row, typed):
    name = item["name"]
    revision, digest = _ACD_EFFECTS[name]
    payload = [proof, row, typed, item.get("affix_carrier_source"), item.get("armor_effect_source")]
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    if hashlib.sha256(encoded).hexdigest() != digest:
        raise ValueError(f"{name}: changed direct ACD receipt or neighboring owner")
    # Adapt the armor prefix to the retained line format for the same rank,
    # identity, empty-tail and single-owner checks as the numeric carriers.
    if "prefix" in row:
        row = dict(row, lines=row["prefix"], item_revision=row["revision"])
    pos = proof["printed_index"]
    label = row["lines"][pos]
    tail = _acd_tail(item, row, typed)
    text = f"{label}{label}: This ability reduces the arcane spell failure chance by -{tail[0]['value']}%."
    if (proof["name"] != name or proof["revision"] != revision
            or proof["retained_revision"] != row["item_revision"]
            or proof["ordered_labels"] != row["lines"] or proof["rendered_text"] != text
            or any(item.get(k, row[k]) != row[k] for k in ("ml", "slot", "type", "url"))):
        raise ValueError(f"{name}: changed ACD host, order or reduction")
    return tail


def restore_acd(item, stage, *, armor_row=None):
    name = item["name"]
    if name not in _ACD_HOSTS:
        return item
    owner = _ACD_HOSTS[name][-1]
    if owner == "armor_prefix":
        if stage != "armor":
            return item
        row = armor_row
    elif stage != ("carrier" if owner in ("passive", "numeric") else owner):
        return item
    else:
        path = SHARD.with_name("ordered_numeric_category_rows.json" if owner == "numeric"
                               else "passive_item_prefix_rows.json")
        row = _records(path, path.stat().st_mtime_ns)[name]
    typed = _records(SHARD, SHARD.stat().st_mtime_ns)[name]
    if name in _ACD_EFFECTS:
        path = SHARD.with_name("acd_effect_receipts.json")
        proof = _records(path, path.stat().st_mtime_ns).get(name)
        return dict(item, affixes=_separate_acd_tail(item, proof, row, typed))
    return dict(item, affixes=_acd_tail(item, row, typed))


def carrier_affixes(item):
    item = restore_acd(item, "carrier")
    name = item["name"]
    receipt = _records(SHARD, SHARD.stat().st_mtime_ns).get(name, {})
    values = receipt.get("affixes")
    token = item["affix_carrier_source"]
    if not isinstance(token, str):
        raise ValueError(f"{name}: invalid affix carrier signature")
    if name in charged_absorption.CARRIER_FILES:
        path = SHARD.with_name(charged_absorption.CARRIER_FILES[name])
        item = charged_absorption.restore_carrier(item, _records(path, path.stat().st_mtime_ns)[name], receipt)
    if name in ROMAN_VOID_LORE and name not in _LITERAL_VOID:
        item = dict(item, affixes=_roman_void_tail(item, receipt))
    if "armor_effect_source" in item:
        revision, restored = armor_effect_affixes(item)
        item = dict(item, affixes=restored)
        if token == "partial:item:armor":
            return revision, restored
    row = item_occurrence_hosts().get(name)
    if row is not None or "occurrence_source" in item:
        item = dict(item, affixes=restore_item_occurrences(item, receipt, row))
        if token == "partial:item:occurrences":
            return receipt["revid"], item["affixes"]
    if token.startswith("partial:"):
        if token.startswith(("partial:lines:", "partial:category:lines:")):
            expected, result = ordered_numeric_carrier(item, receipt, ordered_numeric_hosts().get(name))
        elif token.startswith(("partial:item:passive:", "partial:category:item:passive:")):
            path = SHARD.with_name("passive_item_prefix_rows.json")
            row = _records(path, path.stat().st_mtime_ns).get(name)
            expected, result = passive_item_carrier(item, receipt, row)
        elif token.startswith("partial:item:activated:"):
            path = SHARD.with_name("activated_prefix_rows.json")
            row = _records(path, path.stat().st_mtime_ns).get(name)
            expected, result = activated_prefix_carrier(item, receipt, row)
        elif token.startswith("partial:item:first:"):
            expected, result = individual_first_grant(item, receipt)
        elif token.startswith("partial:category:"):
            expected, result = category_first_enhancement(item, receipt, category_enhancement_hosts().get(name))
        else:
            expected, result = first_weapon_enhancement(item, receipt)
        if token != expected:
            raise ValueError(f"{name}: changed partial enhancement positions or receipt")
        return receipt["revid"], result
    if token.startswith("lore:"):
        host_path = SHARD.with_name("rank_lore_hosts.csv")
        host = _printed_effects(host_path, host_path.stat().st_mtime_ns).get(name)
        member_path = SHARD.with_name("roman_element_lore.json")
        members = _lore_members(member_path, member_path.stat().st_mtime_ns).get(name)
        if not host or item.get("affixes") != []:
            raise ValueError(f"{name}: missing or duplicate Lore owner")
        identity = [host["path"], int(host["ml"]), host["type"], host["slot"], int(host["revision"])]
        for key, expected in zip(("url", "ml", "type", "slot"), identity):
            if key in item and item[key] != expected:
                raise ValueError(f"{name}: incorrect Lore host {key}")
        expected, result = lore_rank_carrier(name, receipt, members, identity)
        if expected != token:
            raise ValueError(f"{name}: changed Lore identity or receipt")
        return receipt["revid"], result
    if token.startswith("printed:"):
        expected, result = printed_carrier(name, receipt)
        if item.get("affixes") != [] or expected != token:
            raise ValueError(f"{name}: changed or duplicate printed affix carrier")
        return receipt["revid"], result
    if token.startswith("viktranium:"):
        from src.viktranium_weapon_hosts import UNIQUE_WEAPON_PAGES
        suffix = "The_Shattering_Death"
        revision, _, effect, damage = UNIQUE_WEAPON_PAGES[suffix]
        if (name != suffix.replace("_", " ") or receipt.get("revid") != revision or receipt.get("unread")
                or values != [["Enhancement Bonus (Weapon)", "Enhancement", 15]] or item.get("affixes") != []):
            raise ValueError(f"{name}: invalid complete weapon affix carrier")
        result = [dict(name=values[0][0], type="Enhancement", value=fmt(values[0][0], 15, "Enhancement")),
                  dict(name=effect, type="Bool", value=1),
                  dict(name=f"Revel in Blood ({damage})", type="Bool", value=1)]
        payload = json.dumps((name, revision, result), separators=(",", ":"))
        if token != "viktranium:" + hashlib.sha256(payload.encode()).hexdigest():
            raise ValueError(f"{name}: changed complete weapon affix carrier")
        return revision, result
    if token.startswith("offhand:"):
        if (name not in _OFFHAND_RECEIPTS or item.get("affixes") != [] or receipt.get("unread")
                or not receipt.get("revid") or not values):
            raise ValueError(f"{name}: missing or duplicate offhand receipt")
        result = offhand_affixes(name, receipt)
        if token != offhand_signature(name, receipt, result):
            raise ValueError(f"{name}: changed offhand receipt")
        return receipt["revid"], result
    numeric = token.startswith("numeric:")
    expected = token.removeprefix("numeric:")
    if (item.get("affixes") != [] or not receipt.get("revid") or receipt.get("unread")
            or not values or signature(name, receipt) != expected):
        raise ValueError(f"{name}: missing, changed or duplicate affix carrier")
    output = []
    for stat, bonus, value in values:
        if bonus == "Bool":
            if type(value) is not int or value != 1:
                raise ValueError(f"{name}: invalid presence value")
        elif not numeric or type(value) not in (int, float):
            raise ValueError(f"{name}: unsupported affix value")
        output.append(dict(name=stat, type=bonus, value=fmt(stat, value, bonus)))
    return receipt["revid"], output
