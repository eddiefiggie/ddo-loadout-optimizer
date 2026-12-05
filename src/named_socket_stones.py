"""Individual named augment receipts. Boolean labels are existing priority identities."""
from src.mixed_augments import presence


def choices():
    def row(color, name, ml, revision, *effects):
        return color, {"name": name, "ml": ml, "wiki_url": f"https://ddowiki.com/?oldid={revision}",
                       "affixes": [{"name": stat, "type": kind, "value": value} for stat, kind, value in effects]}

    for effect, heroic, legendary in (("Acid Blast", 737812, 737553), ("Flaming Blast", 737859, 737554),
                                     ("Icy Blast", 737882, 737555), ("Shocking Blast", 737957, 737557)):
        yield row("Red", "Ruby of " + effect, 8, heroic, presence(effect))
        yield row("Red", "Legendary Ruby of " + effect, 30, legendary, presence("Greater " + effect))

    for label, rev, trigger, damage in (
        ("Erosion", 736072, "a blast of acid to corrode", "3 to 18"),
        ("Force", 736073, "a burst of magical force to strike", "3 to 12"),
        ("Righteousness", 736074, "a blast of holy energy to smite", "3 to 12 good"),
        ("the Glacier", 736817, "a burst of glacial frost to chill", "7 to 14"),
        ("the Inferno", 736076, "a blast of flame to scorch", "4 to 16"),
        ("the Tempest", 736818, "a bolt of lightning to strike", "1 to 20 electricity"),
    ):
        flag = (f"2% Chance On Hit to cause {trigger} your target, dealing {damage} damage "
                "per Minimum Level of the weapon to all nearby enemies")
        yield row("Red", "Ruby Eye of " + label, 1, rev, presence(flag))

    # A proc's stable priority requests presence only. Its dice or temporary
    # benefit do not enter sustained combat, spell power or hit point totals.
    for color, name, ml, rev, flags in (
        ("Red", "Ruby of Maiming", 8, 737904, ("Maiming",)),
        ("Red", "Meteoric Star Ruby", 1, 735973, ("2% Chance On Hit to cause a falling star to strike your target, dealing 3 to 18 Fire Damage and 1 to 6 Bludgeoning Damage per Minimum Level of the weapon to all nearby enemies, with a chance to also knock them prone",)),
        ("Red", "The Eye of Daanvi", 30, 738327, ("Lawful Aligned", "On each hit, deals 10d6 extra Law damage to all non-Lawful enemies.")),
        ("Red", "The Eye of Dolurrh", 30, 738328, ("Ghost Touch", "Unholy")),
        ("Red", "The Eye of Mabar", 30, 738329, ("Evil Aligned", "Vampirism", "When you slay an enemy, you gain 15 Temporary HP. If you are Undead, this healing becomes Negative.")),
        ("Red", "The Eye of Shavarath", 30, 738330, ("Immunity to Fear", "On a Critical Hit, this weapon applies the Shaken debuff.")),
        ("Red", "Ruby of Ghostbane", 1, 737870, ("Ghost Touch", "1 to 6 Bane damage on hit vs Undead")),
        ("Red", "Ruby of the Endless Night", 1, 737963, ("Inflicts a Negative Level on vorpal hits",)),
        ("Red", "Ruby of the Vampire Slayer", 1, 737969, ("Silver", "1 to 4 Light Damage")),
        ("Red", "Ruby of the Iron Hand", 1, 737965, ("Cold Iron",)),
        ("Red", "Ruby of the Snowpeaks", 4, 737967, ("1 to 8 Cold Damage", "Freezing Ice")),
        ("Red", "Ruby of the Adamantine Blessing", 1, 737961, ("Adamantine",)),
        ("Red", "Ruby of the Surging Tide", 1, 737968, ("Tidal Burst",)),
        ("Red", "Ruby of the Crushing Wave", 20, 737962, ("Crushing Wave",)),
        ("Red", "Ruby of Fey Bane", 6, 737848, ("Additional 2d8 Bane Damage to Fey creatures on hit",)),
        ("Red", "Ruby of Disintegration", 28, 737846, ("upgrade a weapon with a dark, insidious power deep within. Occasionally, this power lashes out violently at enemies and attempts to disintegrate them",)),
        ("Blue", "Crystallized Unicorn Tear", 28, 735114, ("5% chance to gain 150 temporary hit points when you are hit.",)),
        ("Blue", "Golem's Heart", 28, 735525, ("2% chance on your being hit to heal you for 20 to 120 Hit Points and deal 50 to 300 Electric damage to your surrounding enemies",)),
        ("Blue", "Sapphire of Greater Heroism", 28, 738015, ("Greater Heroism",)),
        ("Blue", "Essence of The Masque", 30, 737228, ("Soundproof",)),
        ("Blue", "Essence of the Champion of the Twins", 30, 737222, ("Healers Bounty",)),
        ("Yellow", "Essence of the Cloak of Strahd", 30, 737223, ("Invisibility Guard",)),
        ("Yellow", "Essence of the Nullscale Armor", 30, 737229, ("Nullmagic Guard",)),
        ("Yellow", "Essence of the Cracked Core", 30, 737225, ("Alchemical Conservation",)),
        ("Yellow", "Essence of Dark Diversion", 30, 737220, ("Occultation",)),
        ("Yellow", "Topaz of Anthem", 20, 738348, ("Anthem",)),
        ("Yellow", "Topaz of Augmented Summoning", 28, 738349, ("Feat: Augment Summoning",)),
        ("Yellow", "Topaz of Quick Movements", 6, 738431, ("Feat: Quick Draw",)),
    ):
        yield row(color, name, ml, rev, *(presence(flag) for flag in flags))

    yield row("Blue", "Sapphire of Heroism", 6, 738027, presence("Heroism"))
    yield row("Blue", "Sapphire of Snowpeaks Speed", 8, 738091, ("Speed", "Enhancement", "30"))
    yield row("Yellow", "Topaz of Lesser Dragonmarks", 4, 738409, ("Lesser Dragonmark Charges", "Enhancement", "1"))
    yield row("Yellow", "Topaz of Minor Rage", 4, 738417, ("Rage Charges", "Enhancement", "1"))
    yield row("Yellow", "Topaz of Minor Smiting", 4, 738418, presence("Extra Smite"), ("Smite Evil charges", "Enhancement", "1"))
    yield row("Yellow", "Draconic Soul Gem", 25, 737210, ("Elemental Resistance", "Enhancement", "30"))
    # The existing quarantine strips the conditional stack ceiling before scoring.
    yield row("Yellow", "Crystallized Drop of Tea", 28, 735113, ("Efficient Metamagic - Empower", "Enhancement", "4"),
              ("Universal Spell Power", "Psionic", "24"))


def named_hub_choices():
    """Additional named stones with their existing public hub URL. Item revisions are in named-hub-augments.md."""
    implement = presence("item becomes a Spellcasting Implement")

    def stone(color, name, ml, quest, *effects):
        return color, {"name": name, "ml": ml, "wiki_url": "https://ddowiki.com/page/Augment_Slot",
                       "quests": [quest], "affixes": [{"name": stat, "type": kind, "value": value}
                                                      for stat, kind, value in effects]}

    for prefix, ml, power in (("", 8, "70"), ("Legendary ", 30, "146")):
        for suffix, element in (("Acid", "Acid"), ("Flame", "Fire"), ("Frost", "Cold"), ("Wind", "Electric")):
            yield stone("Red", f"{prefix}Ruby of Implement's {suffix}", ml, "ToEE: Depths of the Temple",
                        (element + " Spell Power", "Equipment", power), implement)
    for tier, ml, cap in (("Heroic", 1, "1"), ("Legendary", 30, "3")):
        yield stone("Sun", f"Solar Gem of Dodge Cap ({tier})", ml, "Special Delivery", ("Dodge Cap", "Legendary", cap))
    yield stone("Red", "Ruby of the Gatekeepers", 8, "DDO Store", presence("Byeshk"))
    yield stone("Red", "Ruby of the Quori", 8, "Lahar", presence("Crystal"))
    yield stone("Orange", "Facet of Psionic Intrusion", 32, "Illithid Invasion", implement,
                ("Force Spell Power", "Equipment", "153"),
                presence("You also gain immunity to Mind-Altering Enchantments as if you were under the effects of the Protection from Evil spell"))
    yield stone("Red", "Deconstructor", 28, "Brothers of the Forge", presence("Adamantine"), presence("Destruction"),
                presence("6 to 36 bonus Rust damage on hit vs Constructs"))
    yield stone("Purple", "The Blackstone Liturgy", 32, "Fire Over Morgrave", implement,
                ("Negative Spell Power", "Equipment", "153"), ("Poison Spell Power", "Equipment", "153"))
    yield stone("Red", "The Eye of Lamannia", 30, "Growing Pains", presence("Item becomes a Spellcasting Implement"),
                ("Positive Spell Power", "Equipment", "146"), ("Force Spell Power", "Equipment", "146"))
