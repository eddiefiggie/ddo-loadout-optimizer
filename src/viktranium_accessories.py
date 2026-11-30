"""Ludendorf accessory recipes, DDO Wiki revision 720728 (2026-11-29)."""

RECIPE = "https://ddowiki.com/index.php?title=Viktranium_Experiment_crafting&oldid=720728"
QUALITY_DAMAGE = "https://ddowiki.com/index.php?title=Item:Dolorous_Quality_Damage_(legendary)&oldid=737186"
CHANNELS = {
    "Acid": "Acid", "Cold": "Ice", "Electric": "Lightning", "Fire": "Fire",
    "Force": "Kinetic", "Light": "Radiance", "Negative": "Void",
    "Positive": "Healing", "Repair": "Repair", "Sonic": "Sonic",
}
ABILITIES = ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom")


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
    return records
