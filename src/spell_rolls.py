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
    # Retain the native catalog host traversal order, including unrelated rolls.
    catalog[GENERAL] = dict(sorted(catalog[GENERAL].items()))
