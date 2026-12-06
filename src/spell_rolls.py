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
            options.insert(9, {"roll_name": "Resistance", "affixes": [
                {"name": stat, "type": "Resistance", "value": str(rating)}
                for stat in ("Fortitude Save", "Reflex Save", "Will Save")]})
            catalog[GENERAL][host] = options
    # Retain the native catalog host traversal order, including unrelated rolls.
    catalog[GENERAL] = dict(sorted(catalog[GENERAL].items()))


# Individual item revisions in docs/wiki-evidence/raid-upgrades-and-spell-rolls.md.
# Each row has exactly one independently reconstructed roll menu.
def _host_receipts():
    power_levels = tuple(level for level, _ in POWER_TIERS)
    focus_levels = tuple(level for level, _ in FOCUS_TIERS)
    families = [
        ("Shadowmail", power_levels, (708483, 708485, 708486, 708492, 708494, 708495),
         "Medium armor", "Armor", GENERAL, None),
        ("Wizard's Ward", power_levels, (690624, 690641, 690633, 690615, 690614, 690613),
         "Orbs", "Offhand", SPELL_POWER, None),
        ("Nether Orb", focus_levels, (690628, 690639, 690629, 690644, 690627, 690638),
         "Orbs", "Offhand", GENERAL, "wiki_tail"),
    ]
    for color, revisions in (
        ("Blue", (650090, 650097, 650112, 650100, 664368, 664369)),
        ("Green", (650117, 650121, 650127, 650120, 649182, 649195)),
        ("Grey", (650119, 650118, 650130, 664361, 664362, 664366)),
        ("Red", (650143, 650152, 650134, 650154, 650162, 650166)),
        ("Violet", (650139, 650140, 650146, 650169, 650144, 650147)),
    ):
        families.append((f"Prismatic Cloak, {color}", focus_levels, revisions,
                         "Back items", "Cloak", GENERAL, "wiki_tail"))
    return {f"{family} (level {level})": (level, category, slot, revision, label, tail)
            for family, levels, revisions, category, slot, label, tail in families
            for level, revision in zip(levels, revisions, strict=True)}


_HOST_RECEIPTS = _host_receipts()


def host_label(item, meta):
    from urllib.parse import unquote

    name = item["name"]
    receipt = _HOST_RECEIPTS.get(name)
    if receipt is None:
        raise ValueError(f"{name}: missing spell roll receipt")
    level, category, slot, revision, label, tail = receipt
    identity = (level, category, slot)
    path = item.get("url", "")
    if (not path.startswith("/page/Item:") or unquote(path[11:]).replace("_", " ") != name
            or tuple(item.get(k) for k in ("ml", "type", "slot")) != identity
            or tuple(meta.get(k) for k in ("ml", "type", "slot")) != identity
            or item["spell_roll_source"] != revision or meta.get("revid") != revision
            or item.get("socket_source") != tail or "crafting" in item or "augmentUpgrades" in item):
        raise ValueError(f"{name}: conflicting spell roll receipt")
    return label
