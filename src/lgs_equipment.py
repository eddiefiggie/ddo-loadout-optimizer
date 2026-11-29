"""Wiki-owned Material Dominion equipment Guards, one per focus and altar."""

from src.lgs_weapon import ALTARS

# Individual equipment augment tooltips, grouped by guard and altar tier.
GUARDS = {
    "Lightning Guard": ("electric", (737265, 737301, 737337)),
    "Acid Guard": ("acid", (737271, 737307, 737343)),
    "Fire Guard": ("fire", (737277, 737313, 737349)),
    "Ice Guard": ("cold", (737295, 737331, 737367)),
    "Evil Guard": ("evil", (737283, 737319, 737355)),
    "Good Guard": ("good", (737289, 737325, 737361)),
}


# Picker positions in .36, before the builder canonicalizes resistance labels.
# These offsets preserve application order and do not encode game mechanics.
PICKER_POSITIONS = {1: (0, 6, 10, 14, 16, 18), 2: (0, 2, 6, 9, 11, 18),
                    3: (0, 3, 7, 10, 12, 18)}


def guard_records(tier):
    index = tier - 1
    dice = (10, 14, 15)[index]
    return [{
        "name": name,
        "item_class": "accessory",
        "tier": tier,
        "tier_key": f"T{tier} (Equipment)",
        "ml": None,
        "affixes": [{"stat": name, "bonus_type": "Bool", "value": 1, "unit": "flat"}],
        "source_stations": ["Legendary Altar of " + (
            "Subjugation" if tier == 3 and name == "Good Guard" else ALTARS[tier])],
        "effect_detail": f"{name}: chance to deal {dice}d6 {damage} damage when hit",
        "wiki_url": f"https://ddowiki.com/?oldid={revisions[index]}",
    } for name, (damage, revisions) in GUARDS.items()]


# Positions within the equipment menu before the six Guard rows are inserted.
# The source table groups recipes by focus; the application retains its picker order.
_OPPOSITION_ORDER = {
    2: (5, 9, 10, 11, 12, 14, 17),
    3: (6, 9, 10, 11, 12, 14, 17),
}


def opposition_records(tier):
    """T2/T3 Ethereal saves and the four single-element Material resistances."""
    if tier not in _OPPOSITION_ORDER:
        return []
    save_type, save_value, resist_type, resist_value = {
        2: ("Insight", 7, "Insight", 25),
        3: ("Quality", 2, "Competence", 17),
    }[tier]
    records = []
    for name in ("Fortitude Save", "Acid Resistance", "Cold Resistance", "Electric Resistance",
                 "Fire Resistance", "Reflex Save", "Will Save"):
        bonus, value = (save_type, save_value) if name.endswith(" Save") else (resist_type, resist_value)
        records.append({
            "name": name, "item_class": "accessory", "tier": tier,
            "tier_key": f"T{tier} (Equipment)", "ml": None,
            "affixes": [{"stat": name, "bonus_type": bonus, "value": value, "unit": "flat"}],
            "source_stations": ["Legendary Altar of " + ALTARS[tier]],
        })
    return list(zip(_OPPOSITION_ORDER[tier], records))


def bundled_records(tier):
    """Material/Ethereal Escalation and the verified Negative Opposition pairs."""
    i = tier - 1
    base_type = ("Profane", "Insight", "Quality")[i]
    skill_type = ("Competence", "Insight", "Quality")[i]
    skill = (22, 11, 6)[i]

    def affix(stat, bonus, value):
        return {"stat": stat, "bonus_type": bonus, "value": value, "unit": "flat"}

    def row(position, affixes):
        return position, {"name": affixes[0]["stat"], "item_class": "accessory",
                          "tier": tier, "tier_key": f"T{tier} (Equipment)", "ml": None,
                          "affixes": affixes, "source_stations": ["Legendary Altar of " + ALTARS[tier]]}

    records = []
    for offset, skill_name in enumerate(("Nimble Skills Bonus", "Concentration", "Mighty Skills Bonus")):
        records.append(row((5, 1, 2)[i] + offset, [
            affix("False Life", base_type, (28, 28, 14)[i]), affix(skill_name, skill_type, skill)]))
    for offset, skill_name in enumerate(("Alluring Skills Bonus", "Prudent Skills Bonus", "Astute Skills Bonus")):
        affixes = [affix("Wizardry", base_type, (151, 151, 75)[i]), affix(skill_name, skill_type, skill)]
        if skill_name == "Alluring Skills Bonus":
            affixes.append(affix("Use Magic Device", skill_type, (6, 3, 1)[i]))
        if skill_name == "Astute Skills Bonus":
            affixes.append(affix("Spellcraft", skill_type, skill))
        records.append(row(18 + offset, affixes))
    if tier == 1:
        records.append(row(2, [affix("Blindness Immunity", "Bool", 1), affix("Proof Against Disease", "Insight", 4)]))
    if tier == 2:
        records.append(row(8, [affix("Immunity to Fear", "Bool", 1), affix("Proof Against Poison", "Insight", 4)]))
    return records


# Each column follows the existing picker, before insertion of the six Guards.
_INTENSITY = (
    ("Acid Intensity", (0, 0, 0), (737270, 737306, 737342)),
    ("Fire Intensity", (8, 4, 5), (737276, 737312, 737348)),
    ("Healing Intensity", (11, 6, 7), (737288, 737324, 737360)),
    ("Ice Intensity", (12, 7, 8), (737294, 737330, 737366)),
    ("Lightning Intensity", (13, 13, 13), (737264, 737300, 737336)),
    ("Void Intensity", (16, 16, 16), (737282, 737318, 737354)),
)


def remaining_verified_rows(tier):
    index = tier - 1

    def single(name, bonus, amount, unit="flat"):
        return {"name": name, "item_class": "accessory", "tier": tier,
                "tier_key": f"T{tier} (Equipment)", "ml": None,
                "affixes": [{"stat": name, "bonus_type": bonus, "value": amount, "unit": unit}],
                "source_stations": ["Legendary Altar of " + ALTARS[tier]]}

    rows = []
    for name, positions, revisions in _INTENSITY:
        recipe = single(name, ("Enhancement", "Insight", "Quality")[index], (20, 10, 5)[index], "pct")
        recipe["wiki_url"] = f"https://ddowiki.com/?oldid={revisions[index]}"
        rows.append((positions[index], recipe))
    if tier == 1:
        for position, element in ((1, "Acid"), (3, "Cold"), (4, "Electric"), (9, "Fire")):
            rows.append((position, single(element + " Resistance", "Enhancement", 50)))
        for position, save in ((10, "Fortitude"), (14, "Reflex"), (17, "Will")):
            rows.append((position, single(save + " Save", "Resistance", 13)))
        heal = single("Unconsciousness Range", "Enhancement", 128)
        heal["affixes"].append({"stat": "Positive Autoheal", "bonus_type": "Enhancement",
                                "value": 16, "unit": "flat"})
        rows.append((15, heal))
    return rows


def verified_equipment_rows(tier):
    return sorted(opposition_records(tier) + bundled_records(tier) + remaining_verified_rows(tier), key=lambda entry: entry[0])
