"""Wiki-owned Dinosaur Bone menus for accessory, armor and weapon hosts."""

WEAPON_CLAW_SOURCE = "https://ddowiki.com/page/Dinosaur_Bone_crafting"
SOURCE = "https://ddowiki.com/?oldid=704041"
KEYS = {"Scale (Accessory)", "Claw (Accessory)", "Scale (Armor)", "Fang (Armor)", "Claw (Weapon)"}

# Display name and scoring channel for the ten independent spell damage families.
INTENSITIES = {
    "Acid": "Acid", "Cold": "Ice", "Electric": "Lightning", "Fire": "Fire",
    "Force": "Kinetic", "Light": "Radiance", "Negative": "Void", "Positive": "Healing",
    "Repair": "Repair", "Sonic": "Sonic",
}


def _option(name, *grants):
    return {"name": name, "affixes": [{"name": stat, "type": kind, "value": value}
                                      for stat, kind, value in grants]}


# Only explicitly documented differences on minor-artifact accessories (704041).
ARTIFACT_VALUES = {
    "Strength": 15, "Dexterity": 15, "Constitution": 15, "Intelligence": 15,
    "Wisdom": 15, "Charisma": 15, "False Life": 58, "Physical Sheltering": 38,
    "Magical Sheltering": 38, "Assassinate": 17, "Spell Penetration": 10,
}


def _accessory(slot):
    if slot == "Scale":
        rows = [(ability, ability, "Enhancement", 14) for ability in
                ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma")]
        rows.append(("False Life", "False Life", "Enhancement", 53))
        kind, intensity = "Enhancement", 20
    else:
        rows = [
            ("Physical Resistance Rating", "Physical Sheltering", "Enhancement", 35),
            ("Magical Resistance Rating", "Magical Sheltering", "Enhancement", 35),
            ("Stunning", "Stunning", "Enhancement", 15), ("Trip", "Vertigo", "Enhancement", 15),
            ("Sunder", "Shatter", "Enhancement", 15), ("Assassinate", "Assassinate", "Enhancement", 15),
            ("Spell Penetration", "Spell Penetration", "Equipment", 9),
        ]
        kind, intensity = "Quality", 5
    rows.extend((element + " Spell Crit Damage", channel + " Intensity", kind, intensity)
                for element, channel in INTENSITIES.items())
    return [_option(f"{slot}: {label}", (stat, bonus, value))
            for label, stat, bonus, value in sorted(rows)]


def _weapon_claws():
    # Retained Chrome recipe table: Force/Physical, Light/Alignment and
    # Negative/Poison each map to one of the existing spell-power channels.
    abilities = {"Brightclaw": "Intelligence", "Flameclaw": "Strength",
                 "Iceclaw": "Wisdom", "Meltclaw": "Constitution",
                 "Shadowclaw": "Dexterity", "Sparkclaw": "Charisma"}
    powers = {"Acid": "Corrosion", "Cold": "Glaciation", "Electric": "Magnetism",
              "Fire": "Combustion", "Force": "Impulse", "Light": "Radiance",
              "Negative": "Nullification", "Positive": "Devotion",
              "Repair": "Reconstruction", "Sonic": "Resonance"}
    options = [_option(name, (stat, "Exceptional", 2)) for name, stat in abilities.items()]
    options.extend(_option("Iridiscent Claw: " + element, (stat, "Equipment", 149))
                   for element, stat in powers.items())
    for option in options:
        option["wiki_url"] = WEAPON_CLAW_SOURCE
    return sorted(options, key=lambda row: row["name"])


def menus():
    return {
        "Claw (Weapon)": _weapon_claws(),
        "Scale (Accessory)": _accessory("Scale"),
        "Claw (Accessory)": _accessory("Claw"),
        "Scale (Armor)": [
            _option("Bronzescale", ("Deathblock", "Bool", 1), ("Ghostly", "Bool", 1)),
            _option("Fragment of Extraplanar Alignment",
                    *((alignment + " Absorption", "Enhancement", 23)
                      for alignment in ("Chaos", "Evil", "Good", "Law"))),
            _option("Fragment of Extraplanar Shadow", ("Doublestrike", "Profane", 3),
                    ("Doubleshot", "Profane", 3), ("Melee Alacrity", "Enhancement", 15),
                    ("Ranged Alacrity", "Enhancement", 20)),
            _option("Goldscale", ("Fortification", "Enhancement", 150)),
            _option("Silverscale", ("Healing Amplification", "Competence", 56),
                    ("Repair Amplification", "Enhancement", 56), ("Negative Amplification", "Profane", 56)),
            _option("Voidscale", ("Universal Spell Lore", "Exceptional", 5)),
        ],
        "Fang (Armor)": [
            _option("Goldfang", ("Sneak Attack Dice", "Profane", 2)),
            _option("Silverfang", ("Spell Focus Mastery", "Profane", 2), ("Combat Mastery", "Profane", 2),
                    ("Assassinate", "Profane", 2)),
            _option("Voidfang", ("Potency", "Exceptional", 15)),
        ],
    }
