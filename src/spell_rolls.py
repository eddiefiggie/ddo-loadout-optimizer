"""Fixed menus for independently verified, mutually exclusive spell rolls."""

GENERAL = "One of the following"
SPELL_POWER = "One of the following Spell Power bonuses"

# Ordered by the stable selection identity used in existing loadouts.
POWER_STATS = tuple(f"{element} Spell Power" for element in ("Acid", "Cold", "Electric", "Fire", "Force"))
FOCUS_STATS = tuple(f"{school} Focus" for school in ("Conjuration", "Enchantment", "Evocation", "Necromancy", "Transmutation"))
POWER_TIERS = ((16, 78), (17, 84), (18, 90), (23, 108), (24, 114), (25, 120))
FOCUS_TIERS = ((17, 2), (18, 3), (19, 3), (26, 4), (27, 5), (28, 5))


def apply(catalog):
    for label, family, tiers, stats in (
        (GENERAL, "Shadowmail", POWER_TIERS, POWER_STATS),
        (GENERAL, "Nether Orb", FOCUS_TIERS, FOCUS_STATS),
        (SPELL_POWER, "Wizard's Ward", POWER_TIERS, POWER_STATS),
    ):
        hosts = catalog.setdefault(label, {})
        for ml, value in tiers:
            hosts[f"{family} (level {ml})"] = [
                {"affixes": [{"name": stat, "type": "Equipment", "value": str(value)}]} for stat in stats
            ]
    # A Resistance roll grants all saves together. Keep its original record
    # quarantined by roll_groups until the drop-roll solver supports bundles.
    skills = ("Bluff", "Concentration", "Diplomacy", "Haggle", "Heal", "Intimidate",
              "Listen", "Search", "Spellcraft", "Spot")
    for color in ("Blue", "Green", "Grey", "Red", "Violet"):
        for ml in (17, 18, 19, 26, 27, 28):
            host = f"Prismatic Cloak, {color} (level {ml})"
            rating, skill, sp = (6, 13, 150) if ml < 20 else (10, 20, 250)
            grants = [("Accuracy", "Competence", rating), ("Armor Class", "Natural", rating)]
            grants.extend((name, "Competence", skill) for name in skills)
            grants.append(("Wizardry", "Enhancement", sp))
            options = [{"affixes": [{"name": stat, "type": kind, "value": str(value)}]}
                       for stat, kind, value in grants]
            options[9:9] = [row for row in catalog[GENERAL].get(host, [])
                            if row["affixes"][0]["name"] == "Resistance"]
            catalog[GENERAL][host] = options
    # Retain the native catalog host traversal order, including unrelated rolls.
    catalog[GENERAL] = dict(sorted(catalog[GENERAL].items()))
