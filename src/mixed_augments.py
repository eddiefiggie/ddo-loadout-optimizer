"""Native mixed-color augments from the individual Wiki item revisions.

Blackstone Liturgy and Psionic Intrusion retain their legacy records pending
host-level Implement attribution. Order follows existing saved menu ordering.
"""

SOURCE = "https://ddowiki.com/?oldid="


def presence(name):
    return (name, "Bool", 1)


POOLS = {
    "Purple": [
        ("Essence of the Cobalt Guard", 737224, 30, "Soulforge", presence("Improved Quelling Strikes")),
        ("Facet of Coalesced Impacts", 737232, 32, "Illithid Invasion", presence("Greater Reinforced Fists")),
        ("Feareater", 737251, 28, "The Dryad and the Demigod", presence("Sovereign Nightmares")),
        ("Lifetaker", 737562, 28, "Witch Hunt", presence("Legendary Slay Living")),
    ],
    "Orange": [
        ("A Treatise on Battle", 736832, 32, "Fire Over Morgrave", ("Combat Mastery", "Enhancement", "11"), presence("Immunity to Fear")),
        ("Citrene of Greater Dragonmarks", 736841, 28, "The Final Enemy", ("Greater Dragonmark Charges", "Enhancement", "1")),
        ("Dismagicka", 737119, 28, "The Dryad and the Demigod", presence("Improved Shattermantle")),
        ("Essence of Constellation, Broken and Reforged", 737219, 30, "Soulforge", presence("Improved Destruction")),
        ("Essence of the Spear of the Mournlands", 737230, 30, "Soulforge", presence("Touch of the Mournlands")),
        ("Meridian Fragment", 735972, 28, "Fire on Thunder Peak", ("Efficient Metamagic - Maximize", "Enhancement", "6"), ("Universal Spell Power", "Psionic", "24")),  # Conditional cap removed by conditional_quarantine.
        ("Scourge of the Outsiders", 738132, 28, "The Thornwright", presence("deal 4 to 24 Bane damage to Outsiders on hit. On Vorpal Hit: If an outsider struck by this weapon has fewer than 1000 Hit Points, it is instantly slain. If the outsider has above 1000 hit points, it takes 100 damage.")),
    ],
    "Green": [
        ("Brightbane Emerald", 735087, 8, "The Isle of Dread", ("Command", "Insight", "4")),
        ("Demonheart Emerald", 736858, 8, "The Isle of Dread", presence("Demonic Shield")),
        ("Emerald of Arcane Empowerment", 737211, 28, "Hunt or Be Hunted", ("Imbue Dice", "Enhancement", "1")),
        ("Emerald of Bitter Wounds", 737212, 28, "The Dryad and the Demigod", presence("Greater Boon of Undeath")),
        ("Emerald of Greater Rage", 737214, 28, "Swim at Your Own Risk", ("Rage Charges", "Enhancement", "3")),
        ("Emerald of Greater Smiting", 737215, 28, "Danger at Dunwater", ("Smite Evil charges", "Enhancement", "3")),
        ("Essence of Pomura's Memento", 737221, 30, "Soulforge", ("Spell Lore", "Insight", "5%")),
        ("Essence of Ultimatum", 737231, 30, "Soulforge", presence("Petrification Immunity")),
        ("Essence of the Dethek Runestone", 737226, 30, "Soulforge", presence("Runic Revitalization")),
        ("Facet of Condensed Power", 737233, 32, "Illithid Invasion", ("Power Store", "Enhancement", "10%")),
        ("Legendary Brightbane Emerald", 735811, 30, "The Isle of Dread", ("Command", "Insight", "7")),
        ("Legendary Demonheart Emerald", 737550, 30, "The Isle of Dread", presence("Improved Demonic Shield")),
        ("Legendary Wraithborn Emerald", 737561, 30, "The Isle of Dread", presence("Ghostly")),
        ("Storm's Bulwark", 738318, 28, "The Knight Who Cried Windmill", presence("ward against the Knockdowns and Slows of an Air Elemental")),
        ("Weaverwisp Melody", 738480, 32, "Fire Over Morgrave", presence("Melody: Bulwark")),
        ("Wraithborn Emerald", 738525, 8, "The Isle of Dread", presence("Ethereal")),
    ],
}


def apply(catalog):
    for color, rows in POOLS.items():
        menu = catalog.setdefault(color + " Augment Slot", {"*": []})
        owned = {row[0] for row in rows}
        options = [opt for opt in menu["*"] if opt["name"] not in owned]
        for name, revision, ml, location, *grants in rows:
            options.append({
                "name": name, "ml": ml, "quests": [location],
                "wiki_url": SOURCE + str(revision),
                "affixes": [{"name": stat, "type": kind, "value": value}
                            for stat, kind, value in grants],
            })
        menu["*"] = sorted(options, key=lambda option: option["name"])
