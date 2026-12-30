"""Missing damage components from the printed Sneak Attack Bonus inscriptions (#1311)."""

CLOAK = "Wretched Twilight"
UPGRADED = CLOAK + " [Upgraded]"
RING = "Seal of House Avithoul"
SWORD = "Treason"
SWORD_UPGRADED = SWORD + " [Upgraded]"
GOGGLES = "Tharne's Goggles"

INTUITION = "Goggles of Intuition"
OPPORTUNITY = "Lenses of Opportunity"

LEATHERS_13 = "Assassin Initiate's Leathers (level 13)"
LEATHERS_14 = "Assassin Initiate's Leathers (level 14)"
LEATHERS_15 = "Assassin Initiate's Leathers (level 15)"

GLOVES_12 = "Backstabber's Gloves (level 12)"

GLOVES_13 = "Backstabber's Gloves (level 13)"

GLOVES_14 = "Backstabber's Gloves (level 14)"
GLOVES_23 = "Backstabber's Gloves (level 23)"

GLOVES_24 = "Backstabber's Gloves (level 24)"

GLOVES_25 = "Backstabber's Gloves (level 25)"

SHADOWFELL = "Shard of the Shadowfell"
BRAVO = "Bravo's Sword"

PIWAFWI = "Drow Piwafwi"
REBELLION = "Rebellion"

IDENTITY = {
    PIWAFWI: (20, "Cloak", "Back items", 693731),
    REBELLION: (25, "Weapon", "Short Swords", 677095),
    SHADOWFELL: (15, "Trinket", "Trinket items", 634626),
    BRAVO: (10, "Weapon", "Short Swords", 677091),
    GLOVES_25: (25, "Gloves", "Hand items", 677121),
    GLOVES_24: (24, "Gloves", "Hand items", 677124),
    GLOVES_14: (14, "Gloves", "Hand items", 677089),
    GLOVES_23: (23, "Gloves", "Hand items", 677128),
    GLOVES_13: (13, "Gloves", "Hand items", 677088),
    GLOVES_12: (12, "Gloves", "Hand items", 677087),
    LEATHERS_13: (13, "Armor", "Light armor", 708564),
    LEATHERS_14: (14, "Armor", "Light armor", 708568),
    LEATHERS_15: (15, "Armor", "Light armor", 708569),
    INTUITION: (5, "Goggles", "Eye items", 677093),
    OPPORTUNITY: (15, "Goggles", "Eye items", 677094),
    CLOAK: (13, "Cloak", "Back items", 677098),
    RING: (21, "Ring", "Finger items", 677131),
    SWORD: (14, "Weapon", "Short Swords", 677097),
    GOGGLES: (13, "Goggles", "Eye items", 677096),
}
UPGRADERS = {UPGRADED: "Black Abbot", SWORD_UPGRADED: "Stormreaver"}


# Index in the fixed grant list, after selectable options have been separated.
# The ring's ability selection is printed at position 0 and is a separate channel.
COMPONENTS = {
    PIWAFWI: [(3, "Enhancement", "5", "8", "Sneak Attack Bonus +5")],
    REBELLION: [(2, "Enhancement", "5", "8", "Sneak Attack Bonus +5")],
    SHADOWFELL: [(0, "Enhancement", "4", "6", "Sneak Attack Bonus +4")],
    BRAVO: [(1, "Enhancement", "5", "8", "Sneak Attack Bonus +5")],
    GLOVES_25: [(1, "Enhancement", "5", "8", "Sneak Attack Bonus +5"),
                (2, "Insight", "3", "5", "Insightful Sneak Attack Bonus +3")],
    GLOVES_24: [(1, "Enhancement", "5", "8", "Sneak Attack Bonus +5"),
                (2, "Insight", "2", "3", "Insightful Sneak Attack Bonus +2")],
    GLOVES_14: [(1, "Enhancement", "4", "6", "Sneak Attack Bonus +4")],
    GLOVES_23: [(1, "Enhancement", "5", "8", "Sneak Attack Bonus +5"),
                (2, "Insight", "1", "2", "Insightful Sneak Attack Bonus +1")],
    GLOVES_13: [(1, "Enhancement", "4", "6", "Sneak Attack Bonus +4")],
    GLOVES_12: [(1, "Enhancement", "3", "5", "Sneak Attack Bonus +3")],
    LEATHERS_13: [(2, "Enhancement", "2", "3", "Sneak Attack Bonus +2")],
    LEATHERS_14: [(2, "Enhancement", "2", "3", "Sneak Attack Bonus +2")],
    LEATHERS_15: [(2, "Enhancement", "3", "5", "Sneak Attack Bonus +3")],
    INTUITION: [(0, "Enhancement", "2", "3", "Sneak Attack Bonus +2")],
    OPPORTUNITY: [(1, "Enhancement", "3", "5", "Sneak Attack Bonus +3")],
    SWORD: [(2, "Enhancement", "3", "5", "Sneak Attack Bonus +3")],
    SWORD_UPGRADED: [(3, "Enhancement", "4", "6", "Sneak Attack Bonus +4")],
    GOGGLES: [(0, "Enhancement", "5", "8", "Sneak Attack Bonus +5")],
    CLOAK: [(3, "Enhancement", "4", "6", "Sneak Attack Bonus +4")],
    UPGRADED: [(3, "Enhancement", "5", "8", "Sneak Attack Bonus +5")],
    RING: [(0, "Enhancement", "5", "8", "Sneak Attack Bonus +5"),
           (1, "Insight", "3", "5", "Insightful Sneak Attack Bonus +3")],
}


FIXED_ORDER = {
    PIWAFWI: ["Hide", "Move Silently", "Invisibility Guard", "Deception"],
    REBELLION: ["Enhancement Bonus (Weapon)", "Rebellion", "Deception", "Armor-Piercing",
                "Improved Deception", "Attuned to Heroism"],
    SHADOWFELL: ["Deception", "Dodge"],
    BRAVO: ["Enhancement Bonus (Weapon)", "Deception"],
    GLOVES_25: ["Bluff", "Deception", "Deception", "Improved Deception"],
    GLOVES_24: ["Bluff", "Deception", "Deception", "Improved Deception"],
    GLOVES_14: ["Bluff", "Deception", "Deception"],
    GLOVES_23: ["Bluff", "Deception", "Deception", "Improved Deception"],
    GLOVES_13: ["Bluff", "Deception", "Deception"],
    GLOVES_12: ["Bluff", "Deception", "Deception"],
    LEATHERS_13: ["Armor Class", "Enhancement Bonus (Armor)", "Deception", "Armor-Piercing"],
    LEATHERS_14: ["Armor Class", "Enhancement Bonus (Armor)", "Deception", "Armor-Piercing"],
    LEATHERS_15: ["Armor Class", "Enhancement Bonus (Armor)", "Deception", "Armor-Piercing"],
    INTUITION: ["Deception"],
    OPPORTUNITY: ["Seeker", "Deception", "Overfocus"],
    CLOAK: ["Ghostly", "Nullification", "Stealth Strike", "Deception"],
    UPGRADED: ["Ghostly", "Nullification", "Stealth Strike", "Deception", "Void Lore"],
    RING: ["Deception", "Deception", "Improved Deception"],
    GOGGLES: ["Deception", "True Seeing", "Search", "Spot"],
    SWORD: ["Enhancement Bonus (Weapon)", "Deception", "Deception", "Treason", "Armor-Piercing"],
    SWORD_UPGRADED: ["Enhancement Bonus (Weapon)", "Deception", "Treason", "Deception", "Armor-Piercing"],
}



# #1338. Raw index, retained revision, enhancement, third line, residual HP,
# Insight hit, Insight damage, #911 comment. HP only identifies the prior
# fallback. It is not a sourced type or a second transfer.
WHISPERCHAIN = {
    16: (8138, 708310, 4, "Ethereal", 20, 1, 2, 7682879940),
    17: (8139, 708309, 5, "Ethereal", 20, 1, 2, 7683351386),
    18: (8140, 708308, 5, "Ethereal", 30, 2, 3, 7683351386),
    23: (8141, 708300, 6, "Ghostly", 40, 3, 5, 7683867898),
    24: (8142, 708298, 7, "Ghostly", 40, 4, 6, 7683867898),
    25: (8143, 708297, 7, "Ghostly", 40, 5, 8, 7684368851),
}
for ml, (_, revision, _, third, _, hit, damage, _) in WHISPERCHAIN.items():
    name = f"Whisperchain (level {ml})"
    IDENTITY[name] = (ml, "Armor", "Light armor", revision)
    # Armor Class precedes the five enchantments in the planner only.
    FIXED_ORDER[name] = ["Armor Class", "Enhancement Bonus (Armor)", "Blurry", third,
                         "False Life", "Deception", "Heightened Awareness"]
    COMPONENTS[name] = [(5, "Insight", str(hit), str(damage), f"Insightful Sneak Attack Bonus +{hit}")]


def restore(records, item_meta):
    """Apply the reviewed fixed occurrences; retain separately printed procs and sets."""
    pending = {}
    for host in records:
        name = host["name"]
        if name not in COMPONENTS:
            continue
        source = name.removesuffix(" [Upgraded]")
        identity = IDENTITY[source]
        if (name in pending or host["url"] != "/page/Item:" + source.replace(" ", "_").replace("'", "%27")
                or (host["ml"], host["slot"], host["type"], item_meta.get(source, {}).get("revid")) != identity):
            raise ValueError(f"Review qualifying damage host or revision: {name}")
        upgrade = host.get("upgraded_from") or {}
        if ((name in UPGRADERS) != bool(upgrade)
                or upgrade and (upgrade.get("item"), upgrade.get("upgrader")) != (source, UPGRADERS[name])):
            raise ValueError(f"Review qualifying damage upgrade: {name}")
        grants = host["affixes"]
        expected = FIXED_ORDER[name]
        if [g["name"] for g in grants] != expected:
            raise ValueError(f"Review qualifying damage placement: {name}")
        result = grants.copy()
        for index, bonus, hit, damage, inscription in reversed(COMPONENTS[name]):
            if (grants[index]["type"], str(grants[index]["value"])) != (bonus, hit):
                raise ValueError(f"Review qualifying damage hit and type: {name}")
            result.insert(index + 1, dict(name="Sneak Attack Damage", type=bonus, value=damage, via=inscription))
        pending[name] = (host, result)
    if pending.keys() != COMPONENTS.keys():
        raise ValueError("Missing qualifying damage host")
    for host, result in pending.values():
        host["affixes"] = result
