"""Socket augments reconstructed from individual rendered item revisions."""

# Heroic/legendary names, stat, bonus type, values and individual revisions.
BOOKS = (
    ("Red", "A History of Draconic Interference", "A Legendary History of Draconic Interference", "Dragon Bane", "Bool", 1, 1, 736830, 736831),
    ("Red", "Bestiary of the Planes", "Legendary Bestiary of the Planes", "Magical Beast Bane", "Bool", 1, 1, 736834, 737548),
    ("Red", "Encyclopedia of the Dead, Vol. 1", "Encyclopedia of the Dead, Vol. 3", "Undead Bane", "Bool", 1, 1, 737217, 737218),
    ("Red", "The Finite Limits of Construction", "The Infinite Limits of Construction", "Construct Bane", "Bool", 1, 1, 738331, 738332),
    ("Yellow", "Guide to Animal Handling", "Legendary Guide to Animal Handling", "Wild Empathy Charges", "Enhancement", "1", "3", 737520, 737551),
    ("Blue", "How To Cast Fast", "How To Cast Faster", "Efficient Metamagic - Quicken", "Enhancement", "1", "3", 737528, 737529),
    ("Yellow", "Moment to Moment", "Legendary Moment to Legendary Moment", "Action Boost Charges", "Enhancement", "1", "3", 737799, 737552),
    ("Yellow", "The Art of Persuasion, Vol. 1", "The Art of Persuasion, Vol. 3", "Assassinate", "Enhancement", "10", "16", 738320, 738321),
    ("Yellow", "The Art of Sabotage, Vol. 1", "The Art of Sabotage, Vol. 3", "Armor-Piercing", "Enhancement", "14%", "22%", 738322, 738323),
)
SCHOOLS = (
    ("Abjuration", "Abjuration", 738336, 738400, 738337),
    ("Conjuration", "Conjured", 738361, 738401, 738362),
    ("Enchantment", "Enchanted", 738385, 738402, 738384),
    ("Evocation", "Evocation", 738386, 738403, 738387),
    ("Illusion", "Illusory", 738407, 738404, 738408),
    ("Necromancy", "Necromantic", 738419, 738405, 738420),
    ("Transmutation", "Transmuted", 738464, 738406, 738465),
)
BYPASSES = (
    ("Bludgeoning Blows", "Bludgeoning Type Bypass", 1, 737814),
    ("Piercing Precision", "Piercing Type Bypass", 1, 737916),
    ("Slashing Strikes", "Slashing Type Bypass", 1, 737959),
    ("Chaos", "Chaotic Aligned", 4, 737815), ("Evil", "Evil Aligned", 4, 737847),
    ("Good", "Good Aligned", 4, 737881), ("Order", "Lawful Aligned", 4, 737915),
    ("Adamantine Arms", "Adamantine", 8, 737813), ("Iron Blows", "Cold Iron", 8, 737893),
    ("Silvered Strikes", "Silver", 8, 737958),
)


def choices():
    def stone(color, name, ml, stat, kind, value, rev):
        return color, {"name": name, "ml": ml, "wiki_url": f"https://ddowiki.com/?oldid={rev}",
                       "affixes": [{"name": stat, "type": kind, "value": value}]}

    for color, low, high, stat, kind, v1, v2, r1, r2 in BOOKS:
        for name, ml, value, rev in ((low, 18, v1, r1), (high, 32, v2, r2)):
            entry = stone(color, name, ml, stat, kind, value, rev)
            if stat == "Undead Bane":
                entry[1]["affixes"].append({"name": "Ghost Touch", "type": "Bool", "value": 1})
            yield entry
    for title, save, r1, r2 in (("Fortitude", "Fortitude", 738324, 738333),
                                ("Reflexes", "Reflex", 738325, 738334),
                                ("Willpower", "Will", 738326, 738335)):
        for prefix, ml, value, rev in (("", 18, "8", r1), ("Legendary ", 32, "12", r2)):
            yield stone("Blue", f"The {prefix}Book of Defense: {title}", ml, save + " Save", "Resistance", value, rev)
    for school, power, r1, r2, r3 in SCHOOLS:
        for label, ml, value, rev in ((school, 16, "5", r1), ("Greater " + school, 24, "6", r2),
                                      (power + " Power", 30, "8", r3)):
            yield stone("Yellow", "Topaz of " + label, ml, school + " Focus", "Equipment", value, rev)
    for name, stat, ml, rev in BYPASSES:
        yield stone("Red", "Ruby of " + name, ml, stat, "Bool", 1, rev)
    for color, name, stat, kind, low, high, r1, r2 in (
        ("Yellow", "Arrowbound Topaz", "Doubleshot", "Enhancement", "4%", "8%", 735083, 737547),
        ("Yellow", "Swordcrossed Topaz", "Doublestrike", "Enhancement", "6%", "15%", 738319, 737559),
        ("Red", "Coalescent Ruby", "Potency", "Equipment", "41", "100", 736856, 737549),
        ("Blue", "Undying Sapphire", "Undying", "Enhancement", "65", "225", 738477, 737560),
        ("Blue", "Sapphire of Riposte", "Riposte", "Insight", "2", "6", 738080, 735825),
    ):
        yield stone(color, name, 8, stat, kind, low, r1)
        yield stone(color, "Legendary " + name, 30, stat, kind, high, r2)
    yield stone("Blue", "Sapphire of Good Luck +1 (named)", 4, "Good Luck", "Luck", "1", 736294)
    yield stone("Blue", "Sapphire of Good Luck +3", 28, "Good Luck", "Luck", "3", 738014)
