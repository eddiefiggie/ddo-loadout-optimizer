"""Released Sun and Moon socket gems from Wiki table 731143 and item receipts."""
HUB = 731143
LEVELS = (("Heroic", 1), ("Epic", 20), ("Legendary", 30))
EPIC = {
    "Solar": set("Charisma Constitution Dexterity Dodge Doublestrike Imbuement Intelligence Reflex Strength Strikethrough Wisdom".split())
             | {"Fortification Bypass", "Spell Critical Chance", "Tactical DCs"},
    "Lunar": {"Magical Protection", "Spell Difficulty", "Spellpower"},
}
# Individual receipts override the hub where it omits a row or needs clarification.
REVISIONS = {
    ("Solar", "Heal and Listen"): (738230, 738231),
    ("Solar", "Arcane Endurance"): (738172, 738173),
    ("Solar", "Enduring"): (738217, 738218),
    ("Solar", "Spell Critical Damage"): (738284, 738285),
    ("Solar", "Linguistics"): (738246, 738247),
    ("Solar", "Threat Decrease"): (738303, 738304),
    ("Solar", "Threat Increase"): (738305, 738306),
    ("Lunar", "Negative Amplification"): (737610, 737611),
    ("Lunar", "Natural Armor"): (737606, 737607),
    ("Lunar", "Heal and Listen"): (737587, 737588),
    ("Lunar", "Linguistics"): (737599, 737600),
    ("Lunar", "Repair and Use Magic Device"): (737620, 737621),
}


def choices(family):
    solar = family == "Solar"
    normal = "Artifact" if solar else "Profane"
    rows = []

    def add(label, stats, values, kind=normal, percent=False):
        for index, (tier, ml) in enumerate(LEVELS):
            if tier == "Epic" and label not in EPIC[family]:
                continue
            if values[index] is None:
                continue
            name = f"{family} Gem of {label} ({tier})"
            pair = REVISIONS.get((family, label))
            revision = pair[index // 2] if pair else HUB
            if name == "Lunar Gem of Magical Protection (Epic)":
                revision = 737601
            value = str(values[index]) + ("%" if percent else "")
            rows.append({"name": name, "ml": ml, "wiki_url": f"https://ddowiki.com/?oldid={revision}",
                         "affixes": [{"name": stat, "type": kind, "value": value} for stat in stats]})

    for ability in ("Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma"):
        add(ability, [ability], (2, 3, 4))
    for school in ("Abjuration", "Conjuration", "Enchantment", "Evocation", "Illusion", "Necromancy", "Transmutation"):
        add(school, [school + " Focus"], (2, 3, 4))
    for label in ("Balance and Tumble", "Disable Device and Open Lock", "Haggle and Perform",
                  "Hide and Move Silently", "Jump and Swim", "Search and Spot"):
        add(label, label.split(" and "), (2, 4, 6))
    add("Heal and Listen", ["Heal", "Listen", "Concentration"], (2, 4, 6))
    add("Linguistics", ["Diplomacy", "Intimidate", "Bluff"], (2, 4, 6))
    if not solar:
        add("Repair and Use Magic Device", ["Repair", "Use Magic Device"], (2, None, 6))
    for label, stat in (("Blast Dice", "Eldritch Blast Dice"), ("Pact Dice", "Power in Pact")):
        add(label, [stat], (1, 2, 3))
    for label in ("Healing Amplification", "Negative Amplification", "Repair Amplification"):
        kind = "Enhancement" if not solar and label == "Negative Amplification" else normal
        add(label, [label], (10, 20, 30), kind)
    for label in ("Melee Power", "Ranged Power"):
        add(label, [label], (5, 10, 15))
    add("Swift Charging", ["Rune Arm Charge Rate"], (5, 10, 15), percent=True)
    add("Spellpower", ["Potency"], (15, 20, 25))
    if not solar:
        for label, stat, values in (
            ("Accuracy", "Accuracy", (1, None, 4)), ("Weapon Damage", "Deadly", (2, None, 4)),
            ("Natural Armor", "Armor Class", (5, None, 10)),
            ("Physical Protection", "Physical Sheltering", (10, None, 30)),
            ("Magical Protection", "Magical Sheltering", (10, 20, 30)),
            ("Spell Difficulty", "Spell Focus Mastery", (1, 2, 3)),
        ):
            add(label, [stat], values)
        return rows

    for label, stat, values in (
        ("Attack", "Accuracy", (2, 3, 4)), ("Damage", "Deadly", (2, 3, 4)),
        ("Critical Confirmation", "Seeker", (2, None, 4)),
        ("Arcana", "Wizardry", (50, 100, 150)), ("Assassination", "Assassinate", (1, 2, 3)),
        ("Imbuement", "Imbue Dice", (1, 2, 3)), ("Sneak Attack Dice", "Sneak Attack Dice", (1, 2, 3)),
        ("Sneak Attack Damage", "Sneak Attack Damage", (1, 2, 3)), ("Tactical DCs", "Combat Mastery", (1, 2, 3)),
        ("Spell DCs", "Spell Focus Mastery", (1, 2, 3)), ("Rune Arm DCs", "Rune Arm DCs", (1, 2, 3)),
        ("Spell Penetration", "Spell Penetration", (3, 6, 10)),
        ("Physical Resistance Rating", "Physical Sheltering", (10, 20, 30)),
        ("Magical Resistance Rating", "Magical Sheltering", (10, 20, 30)),
        ("MRR Cap", "Magical Sheltering Cap", (10, 20, 30)),
    ):
        add(label, [stat], values)
    for save in ("Reflex", "Will", "Fortitude"):
        add(save, [save + " Save"], (1, 2, 3))
    for label, stats, values in (
        ("Alignment Absorption", ["Alignment Absorption"], (3, 6, 10)),
        ("Elemental Absorption", [el + " Absorption" for el in ("Fire", "Cold", "Electric", "Acid")], (3, 6, 10)),
        ("Force Absorption", ["Force Absorption"], (2, 4, 6)),
        ("Armor Layers", ["Armor Class (%)"], (5, 10, 15)), ("Cruelty", ["Damage vs. the Helpless"], (5, 10, 15)),
        ("Dodge", ["Dodge"], (3, 6, 10)), ("Doubleshot", ["Doubleshot"], (5, 10, 15)),
        ("Doublestrike", ["Doublestrike"], (5, 10, 15)), ("Fortification Bypass", ["Armor-Piercing"], (10, 20, 30)),
        ("Missile Deflection", ["Missile Deflection"], (3, 6, 10)), ("Strikethrough", ["Strikethrough"], (5, 10, 15)),
        ("Spell Critical Chance", ["Spell Lore"], (2, 4, 6)),
        ("Threat Decrease", ["Diversion", "Distant Diversion", "Mystic Diversion"], (10, None, 20)),
        ("Threat Increase", ["Incite"], (50, None, 100)),
    ):
        add(label, stats, values, percent=True)
    for label, stat, values in (
        ("Enduring", "False Life (%)", (5, None, 10)),
        ("Arcane Endurance", "Maximum Spell Points (%)", (3, None, 10)),
        ("Spell Critical Damage", "Spell Intensity", (5, None, 15)),
    ):
        add(label, [stat], values, "Legendary", percent=True)
    return rows


def apply(catalog):
    for socket, family in (("Sun", "Solar"), ("Moon", "Lunar")):
        menu = catalog.setdefault(socket + " Augment Slot", {"*": []})
        verified = choices(family)
        owned = {row["name"] for row in verified}
        fallback = [row for row in menu["*"] if row["name"] not in owned]
        menu["*"] = sorted([*fallback, *verified], key=lambda row: row["name"])
