"""Wiki-owned Dinosaur Bone menus for accessory, armor and weapon hosts."""

SOURCE = "https://ddowiki.com/?oldid=704041"
KEYS = {"Scale (Accessory)", "Claw (Accessory)", "Scale (Armor)", "Fang (Armor)", "Claw (Weapon)", "Fang (Accessory)"}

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
    revisions = {"Brightclaw": 736836, "Flameclaw": 737252, "Iceclaw": 737530,
                 "Meltclaw": 737700, "Shadowclaw": 738159, "Sparkclaw": 738314}
    for index, element in enumerate(powers):
        revisions["Iridiscent Claw: " + element] = 737535 + index
    for option in options:
        option["wiki_url"] = f"https://ddowiki.com/?oldid={revisions[option['name']]}"
    return sorted(options, key=lambda row: row["name"])


def _sourced(name, revision, *grants, artifact_values=None):
    option = _option(name, *grants)
    option["wiki_url"] = f"https://ddowiki.com/?oldid={revision}"
    if artifact_values:
        option["artifact_values"] = artifact_values
    return option


def _fangs():
    rows = [
        ("Accuracy", "Accuracy", "Competence", 21, 23, 737234),
        ("Damage", "Deadly", "Competence", 11, 12, 737237),
        ("Healing Amplification", "Healing Amplification", "Competence", 56, 61, 737242),
        ("Negative Amplification", "Negative Amplification", "Profane", 56, 61, 737244),
        ("Repair Amplification", "Repair Amplification", "Enhancement", 56, 61, 737247),
        ("Seeker", "Seeker", "Enhancement", 14, 15, 737249),
    ]
    options = [_sourced("Fang: " + name, rev, (stat, kind, ordinary),
                        artifact_values={stat: artifact})
               for name, stat, kind, ordinary, artifact, rev in rows]
    options.append(_sourced("Fang: Deception", 737238, ("Deception", "Enhancement", 11),
                            ("Sneak Attack Damage", "Enhancement", 17),
                            artifact_values={"Deception": 12, "Sneak Attack Damage": 18}))
    revisions = (737235, 737236, 737239, 737240, 737241, 737243, 737245, 737246, 737248, 737250)
    for (element, channel), rev in zip(INTENSITIES.items(), revisions):
        options.append(_sourced(f"Fang: {element} Spell Crit Damage", rev,
                                (channel + " Intensity", "Insight", "10%")))
    return sorted(options, key=lambda row: row["name"])


def _horns():
    return [
        _sourced("Dimensional Horn", 737118, ("Dodge bypass", "Enhancement", "5%")),
        _sourced("Horn: Armor Piercing", 737521, ("Armor-Piercing", "Enhancement", "22%"),
                 artifact_values={"Armor-Piercing": 24}),
        _sourced("Horn: Enhanced Ghostly", 737522, ("Enhanced Ghostly", "Bool", 1),
                 ("Hide", "Enhancement", 5), ("Move Silently", "Enhancement", 5)),
        _sourced("Horn: Profane DCs", 737523, ("Spell Focus Mastery", "Profane", 2)),
        _sourced("Horn: Relentless Fury", 737524, ("Relentless Fury", "Bool", 1)),
        _sourced("Horn: Resistance", 737525, ("Resistance", "Resistance", 11)),
        _sourced("Horn: Sacred DCs", 737526, ("Spell Focus Mastery", "Sacred", 2)),
        _sourced("Horn: Wizardry", 737527, ("Wizardry", "Enhancement", 286)),
    ]


def menus():
    return {
        "Claw (Weapon)": _weapon_claws(),
        "Fang (Accessory)": _fangs(),
        "Horn (Accessory)": _horns(),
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
