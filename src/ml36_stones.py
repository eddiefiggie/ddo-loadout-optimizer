"""ML36 native augments directly checked against Wiki category revision 703932."""

# The entry order is immaterial to the source. The catalog retains lexical menu order.
DIAMONDS = {
    "Balance": 736866, "Bluff": 736875, "Charisma": 736881,
    "Concentration": 736894, "Constitution": 736900, "Dexterity": 736910,
    "Diplomacy": 736923, "Disable Device": 736932, "Haggle": 736953,
    "Heal": 736962, "Hide": 736971, "Intelligence": 736983,
    "Intimidate": 736996, "Jump": 737005, "Listen": 737014,
    "Move Silently": 737023, "Open Lock": 737032, "Perform": 737041,
    "Repair": 737050, "Search": 737059, "Spellcraft": 737068,
    "Spot": 737077, "Strength": 737083, "Swim": 737096,
    "Tumble": 737106, "Wisdom": 737112,
}
ABILITIES = {"Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom"}

# Emit the established input vocabulary for the normal alias/compound pipeline.
SPELL_RUBIES = [
    ("Combustion", 737820, "Fire Spell Power"), ("Corrosion", 737830, "Acid Spell Power"),
    ("Devotion", 737840, "Positive Spell Power"), ("Glaciation", 737875, "Cold Spell Power"),
    ("Impulse", 737887, "Force Spell Power"), ("Magnetism", 737898, "Electric Spell Power"),
    ("Nullification", 737909, "Negative Spell Power"), ("Radiance", 737921, "Radiance"),
    ("Reconstruction", 737931, "Reconstruction"), ("Resonance", 737941, "Sonic Spell Power"),
]
DAMAGE_RUBIES = [
    ("Acid", 737802, "Acidic"), ("Flame", 737849, "Flaming"),
    ("Frost", 737860, "Frost"), ("Shock", 737947, "Electrifying"),
]
SAPPHIRES = [
    ("Accuracy +24", 737977, "Accuracy", "Competence", "24"),
    ("Defense +40", 737990, "Sheltering", "Enhancement", "40"),
    ("Dodge +16%", 737996, "Dodge", "Enhancement", "16%"),
    ("False Life +60", 738011, "False Life", "Enhancement", "60"),
    ("Healing Amplification +63", 738025, "Healing Amplification", "Competence", "63"),
    ("Natural Armor +15", 738034, "Armor Class", "Natural", "15"),
    ("Negative Amplification +63", 738049, "Negative Amplification", "Profane", "63"),
    ("Repair Amplification +63", 738069, "Repair Amplification", "Enhancement", "63"),
    ("Resistance +12", 738073, "Resistance", "Resistance", "12"),
    ("Shatter +18", 738085, "Shatter", "Enhancement", "18"),
    ("Stunning +18", 738099, "Stunning", "Enhancement", "18"),
    ("Vertigo +18", 738109, "Vertigo", "Enhancement", "18"),
]
TOPAZES = [
    ("Damage +12", 738366, "Deadly", "Competence", "12"),
    ("Melee Power +14", 738412, "Melee Power", "Enhancement", "14"),
    ("Ranged Power +14", 738434, "Ranged Power", "Enhancement", "14"),
    ("Spell Penetration +10", 738450, "Spell Penetration", "Equipment", "10"),
    ("Wizardry +327", 738474, "Wizardry", "Enhancement", "327"),
]

# Only these item pages name Randall Lyric (48 Astral Shards or 6,000 remnants).
RANDALL = {
    "Ruby of Acid (10d6)", "Ruby of Corrosion 166", "Ruby of Radiance 166",
    "Sapphire of False Life +60", "Sapphire of Natural Armor +15",
    "Sapphire of Negative Amplification +63", "Topaz of Ranged Power +14",
}  # Fire/Sonic Resistance also name him, but their bonus types remain held.


def rows():
    for stat, rev in DIAMONDS.items():
        kind, value = ("Enhancement", "15") if stat in ABILITIES else ("Competence", "22")
        yield "Colorless", f"Diamond of {stat} +{value}", rev, stat, kind, value
    for name, rev, stat in SPELL_RUBIES:
        yield "Red", f"Ruby of {name} 166", rev, stat, "Equipment", "166"
    for name, rev, stat in DAMAGE_RUBIES:
        yield "Red", f"Ruby of {name} (10d6)", rev, stat, "Bool", 1
    for color, prefix, group in (("Blue", "Sapphire", SAPPHIRES), ("Yellow", "Topaz", TOPAZES)):
        for suffix, rev, stat, kind, value in group:
            yield color, f"{prefix} of {suffix}", rev, stat, kind, value


def apply(catalog):
    additions = {}
    for color, name, rev, stat, kind, value in rows():
        option = {"name": name, "ml": 36, "wiki_url": f"https://ddowiki.com/?oldid={rev}",
                  "affixes": [{"name": stat, "type": kind, "value": value}]}
        if name in RANDALL:
            option["quests"] = ["Randall Lyric (Gravenhollow)"]
        additions.setdefault(color, []).append(option)
    for color, stones in additions.items():
        menu = catalog[color + " Augment Slot"]["*"]
        names = {stone["name"] for stone in stones}
        # A future raw refresh can reintroduce owned rows; serve only our record.
        menu[:] = sorted([opt for opt in menu if opt["name"] not in names] + stones,
                         key=lambda option: option["name"])
