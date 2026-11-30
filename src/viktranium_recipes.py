"""Ludendorf accessory recipes, DDO Wiki revision 720728 (2026-11-29)."""

RECIPE = "https://ddowiki.com/index.php?title=Viktranium_Experiment_crafting&oldid=720728"
QUALITY_DAMAGE = "https://ddowiki.com/index.php?title=Item:Dolorous_Quality_Damage_(legendary)&oldid=737186"
CHANNELS = {
    "Acid": "Acid", "Cold": "Ice", "Electric": "Lightning", "Fire": "Fire",
    "Force": "Kinetic", "Light": "Radiance", "Negative": "Void",
    "Positive": "Healing", "Repair": "Repair", "Sonic": "Sonic",
}
ABILITIES = ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom")


def insert_source(revision):
    """MediaWiki revision IDs identify the exact insert without a title alias."""
    return f"https://ddowiki.com/index.php?oldid={revision}"


def accessory_recipes(family):
    """Return the supported recipes, preserving the established alphabetical option IDs."""
    if family == "Melancholic":
        rows = [(stat, stat, "Enhancement", 5, 15, "flat") for stat in ABILITIES]
        rows.extend([
            ("False Life", "False Life", "Enhancement", 18, 57, "flat"),
            ("Doublestrike", "Doublestrike", "Enhancement", 6, 17, "pct"),
            ("Doubleshot", "Doubleshot", "Enhancement", 3, 9, "pct"),
        ])
        intensity = ("Enhancement", 10, 23)
    elif family == "Dolorous":
        rows = [("Quality " + stat, stat, "Quality", 1, 3, "flat") for stat in ABILITIES]
        rows.extend([
            ("Healing Amplification", "Healing Amplification", "Competence", 19, 61, "flat"),
            ("Negative Amplification", "Negative Amplification", "Profane", 19, 61, "flat"),
            ("Repair Amplification", "Repair Amplification", "Enhancement", 19, 61, "flat"),
            ("Accuracy", "Accuracy", "Competence", 8, 23, "flat"),
            ("Damage", "Deadly", "Competence", 4, 12, "flat"),
            ("Seeker", "Seeker", "Enhancement", 5, 15, "flat"),
            ("Quality Accuracy", "Accuracy", "Quality", 1, 5, "flat"),
            ("Quality Damage", "Deadly", "Quality", 1, 4, "flat"),
            ("Quality Combat Mastery", None, "Quality", 1, 3, "flat"),
        ])
        intensity = ("Insight", 5, 12)
    else:
        return []
    rows.extend((element + " Spell Crit Damage", stat + " Intensity", *intensity, "pct")
                for element, stat in CHANNELS.items())
    records = []
    for name, stat, bonus, heroic, legendary, unit in sorted(rows):
        for tier, value in (("heroic", heroic), ("legendary", legendary)):
            grant = {"bonus_type": bonus, "value": value, "unit": unit}
            affixes = ([dict(stat=stat, **grant)] if stat else
                       [dict(stat=dc, **grant, via="Quality Combat Mastery")
                        for dc in ("Stunning", "Vertigo", "Shatter")])
            source = QUALITY_DAMAGE if name == "Quality Damage" and tier == "legendary" else RECIPE
            records.append(dict(slot_type=family, category="Accessory",
                                name=f"{family} {name} ({tier})", tier=tier,
                                affixes=affixes, wiki_url=source))
    if family == "Dolorous":
        for tier, hit, damage in (("heroic", 3, 5), ("legendary", 12, 18)):
            affixes = [dict(stat=stat, bonus_type="Enhancement", value=value, unit="flat")
                       for stat, value in (("Deception", hit), ("Sneak Attack Damage", damage))]
            records.append(dict(slot_type=family, category="Accessory", name=f"Dolorous Deception ({tier})",
                                tier=tier, affixes=affixes, wiki_url=RECIPE))
    return records


def miserable_recipes(category):
    """Supported ordinary and Wicked choices from the Ludendorf and Wax Museum tables."""
    records = []

    def add(name, stat, bonus, value, tier, unit="flat", source=RECIPE):
        records.append(dict(slot_type="Miserable", category=category, name=name, tier=tier,
                            affixes=[dict(stat=stat, bonus_type=bonus, value=value, unit=unit)],
                            wiki_url=source))

    def pair(name, stat, bonus, heroic, legendary, unit="flat"):
        for tier, value in (("heroic", heroic), ("legendary", legendary)):
            add(f"Miserable {name} ({tier})", stat, bonus, value, tier, unit)

    if category == "Accessory":
        for name, stat in (("Physical Resistance Rating", "Physical Sheltering"),
                           ("Magical Resistance Rating", "Magical Sheltering")):
            pair(name, stat, "Enhancement", 12, 38)
        for name, stat in (("Stunning", "Stunning"), ("Trip", "Vertigo"), ("Sunder", "Shatter")):
            pair(name, stat, "Enhancement", 6, 17)
        add("Miserable Assassinate (heroic)", "Assassinate", "Enhancement", 6, "heroic")
        pair("Spell Penetration", "Spell Penetration", "Equipment", 3, 10)
        for element, channel in CHANNELS.items():
            pair(element + " Spell Crit Damage", channel + " Intensity", "Quality", 2, 6, "pct")
        add("Miserable: Legendary Armor Piercing", "Armor-Piercing", "Legendary", 5, "legendary", "pct", insert_source(737792))
        add("Miserable: Force Absorption", "Force Absorption", "Enhancement", 17, "legendary", "pct")
    elif category == "Weapon":
        for name, stat in (("Flames", "Strength"), ("Chill", "Wisdom"), ("Sparks", "Charisma"),
                           ("Acid", "Constitution"), ("Dimlight", "Intelligence"), ("Shadows", "Dexterity")):
            pair(name, stat, "Exceptional", 1, 2)
        for element, stat in (("Acid", "Corrosion"), ("Cold", "Glaciation"), ("Electric", "Magnetism"),
                              ("Fire", "Combustion"), ("Force", "Impulse"), ("Light", "Radiance"),
                              ("Negative", "Nullification"), ("Positive", "Devotion"),
                              ("Repair", "Reconstruction"), ("Sonic", "Resonance")):
            pair("Arcana: " + element, stat, "Equipment", 70, 159)
        pair("Armor-Piercing", "Armor-Piercing", "Enhancement", 8, 23, "pct")
        for name in ("Humanoid Bane", "Monstrous Humanoid Bane", "Undead Bane", "Vermin Bane", "Maiming"):
            pair(name, name, "Bool", 1, 1)
        for name, stat, tier in (("Destruction", "Destruction", "heroic"),
                                 ("Improved Destruction", "Improved Destruction", "legendary"),
                                 ("Metalline", "Metalline", "legendary"), ("Planar", "Aligned", "legendary")):
            add("Miserable " + name, stat, "Bool", 1, tier)
        for element, channel in CHANNELS.items():
            add("Miserable: " + element + " Spell Crit Chance", channel + " Lore",
                "Equipment", 23, "legendary", "pct", insert_source(737791) if element == "Force" else RECIPE)
    return records
