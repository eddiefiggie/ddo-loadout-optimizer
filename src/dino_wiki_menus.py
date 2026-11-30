"""Wiki-owned Dinosaur Bone menus for accessory, armor and weapon hosts."""

SOURCE = "https://ddowiki.com/?oldid=704041"
WEAPON_MENUS = {"Scale (Weapon)", "Scale (Weapon) (quarterstaff)",
                "Fang (Weapon)", "Fang (Weapon) (quarterstaff)", "Horn (Weapon)"}


def _weapon_scales(staff=False):
    def caster(name, revision, implement, grant):
        staff_grants = [("Spell Focus Mastery", "Exceptional", 2),
                       ("Universal Spell Power", "Implement", implement)] if staff else []
        return _sourced(name, revision, *staff_grants, grant)

    return [
        caster("Brightscale", 736839, 15, ("Spell Penetration", "Equipment", 9)),
        _presence("Flamescale", 737255, "Adamantine", "Fiery"),
        _presence("Icescale", 737533, "Cold Iron", "Chilling"),
        caster("Iridiscent Scale", 737546, 15, ("Potency", "Equipment", 102)),
        _presence("Meltscale", 737703, "Byeshk", "Crystal", "Acidic"),
        caster("Shadowscale", 738162, 31, ("Magical Efficiency", "Enhancement", "10%")),
        _presence("Sparkscale", 738317, "Silver", "Jolting"),
    ]


def _presence(name, revision, *effects):
    return _sourced(name, revision, *((effect, "Bool", 1) for effect in effects))


def _weapon_fangs(staff=False):
    staff_grants = [("Universal Spell Lore", "Exceptional", "5%"),
                   ("Universal Spell Power", "Implement", 15)] if staff else []
    return [
        _presence("Brightfang", 736837, "Legendary Steam"),
        _presence("Flamefang", 737253, "Good Aligned", "Alchemical Fire Attunement"),
        _presence("Icefang", 737531, "Chaotic Aligned", "Alchemical Water Attunement"),
        _sourced("Iridiscent Fang", 737545, *staff_grants, ("Spell Focus Mastery", "Equipment", 7)),
        _presence("Meltfang", 737701, "Evil Aligned", "Alchemical Earth Attunement"),
        _presence("Shadowfang", 738160, "Your attacks and offensive spells have a chance to apply a Curse that deals significant Untyped damage over time."),
        _presence("Sparkfang", 738315, "Lawful Aligned", "Alchemical Air Attunement"),
    ]


def _weapon_horns():
    return [
        _presence("Aspect of Tar", 736833, "Legendary Ooze"),
        _presence("Black Sands' Desire", 736835, "Legendary Salt"),
        _presence("Brighthorn", 736838, "Legendary Affirmation"),
        _presence("Flamehorn", 737254, "Legendary Ash"),
        _presence("Icehorn", 737532, "Legendary Ice"),
        _presence("Melthorn", 737702, "Legendary Dust"),
        _presence("Shadowhorn", 738161, "Your attacks and offensive spells have a chance to reduce enemy Physical and Magical Resistance Rating."),
        _presence("Sparkhorn", 738316, "Legendary Vacuum"),
    ]


KEYS = WEAPON_MENUS | {"Scale (Accessory)", "Claw (Accessory)", "Scale (Armor)", "Fang (Armor)", "Claw (Weapon)", "Fang (Accessory)"}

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
        "Scale (Weapon)": _weapon_scales(),
        "Scale (Weapon) (quarterstaff)": _weapon_scales(staff=True),
        "Fang (Weapon)": _weapon_fangs(),
        "Fang (Weapon) (quarterstaff)": _weapon_fangs(staff=True),
        "Horn (Weapon)": _weapon_horns(),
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
