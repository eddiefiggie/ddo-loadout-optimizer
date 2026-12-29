"""Restore fixed armor effects from individually reviewed item-page prefixes."""
import hashlib
import json
from functools import lru_cache

from src.wiki_affix_carriers import SHARD, _records, restore_acd


@lru_cache(maxsize=1)
def armor_effect_hosts():
    return json.loads(SHARD.with_name("armor_effect_prefixes.json").read_text())["records"]


ROBE_GRANTS = {
    "Greater Inferno": ("Greater Inferno clicky", "Bool", 1),
    "Evocation Focus I": ("Evocation Focus", "Equipment", "1"),
    "Combustion +78": ("Fire Spell Power", "Equipment", "78"),
    "Fire Lore III": ("Fire Lore", "Equipment", "3"),
    "Feather Falling": ("Feather Falling", "Bool", 1),
    "Suppressed Power": ("Suppressed Power", "Bool", 1),
    "Greater Spark": ("Greater Spark clicky", "Bool", 1),
    "+6 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+6"),
    "+15 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+15"),
    "Wizardry +195": ("Wizardry", "Enhancement", "195"),
    "Lightning Lore +16%": ("Lightning Lore", "Equipment", "16"),
    "Magnetism +111": ("Electric Spell Power", "Equipment", "111"),
    "Protection +8": ("Armor Class", "Deflection", "8"),
    "Spell Resonance": ("Spell Resonance", "Bool", 1),
    "Soundproof": ("Soundproof", "Bool", 1),
}
for amount in (111, 146):
    ROBE_GRANTS[f"Resonance +{amount}"] = ("Sonic Spell Power", "Equipment", str(amount))
    ROBE_GRANTS[f"Impulse +{amount}"] = ("Force Spell Power", "Equipment", str(amount))
for amount in (36, 51):
    ROBE_GRANTS[f"Sonic Resistance +{amount}"] = ("Sonic Resistance", "Enhancement", str(amount))


DETHEK_GRANTS = {
    "+13 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+13"),
    "Spellcasting Implement +39": ("Universal Spell Power", "Implement", "39"),
    "Permanent Efficacy": ("Permanent Efficacy", "Bool", 1),
    "Insightful Devotion +71": ("Positive Spell Power", "Insight", "71"),
    "Natural Armor +13": ("Armor Class", "Natural", "13"),
    "Stone Paws": ("Stone Paws", "Bool", 1),
    "Runic Revitalization": ("Runic Revitalization", "Bool", 1),
}


def printed_grants(label, *, cloth_armor=False):
    if cloth_armor and label in ROBE_GRANTS:
        return [ROBE_GRANTS[label]]
    deathblock_absorption = {"Deathblock II": "6", "Deathblock IV": "12", "Deathblock VI": "18", "Deathblock VII": "21", "Deathblock VIII": "24", "Deathblock IX": "27"}
    if label in deathblock_absorption:
        return [("Negative Energy Absorption", "Enhancement", deathblock_absorption[label]), ("Deathblock", "Bool", 1)]
    if label == "Construct Fortification (10%)":
        return [("Fortification", "Insight", "10")]
    if label == "DR 15/Epic":
        return [("DR", "Epic", "15")]
    if label == "Gorgon Breath — 3 Charges":
        return [("Gorgon Breath clicky", "Bool", 1)]
    if label == "Titan Shield — 1 Charges":
        return [("Titan Shield clicky", "Bool", 1)]
    if label in {"Elemental Absorption +18%", "Elemental Absorption +19%", "Elemental Absorption +20%"}:
        return [("Elemental Absorption", "Enhancement", label.removeprefix("Elemental Absorption +")[:-1])]
    if label in {"Rage — 3 Charges", "Acid Breath — 3 Charges", "Protection from Evil — 3 Charges"}:
        return [(label.removesuffix(" — 3 Charges") + " clicky", "Bool", 1)]
    if label == "Protection +2":
        return [("Armor Class", "Deflection", "2")]
    if label == "Shadow Walk — 1 Charges (Recharged/Day:1)":
        return [("Shadow Walk clicky", "Bool", 1)]
    if label in {"Resistance +5", "Resistance +6", "Resistance +8", "Resistance +9"}:
        return [("Resistance", "Resistance", label.removeprefix("Resistance +"))]
    belt_spell = label.removesuffix(" — 3 Charges (Recharged/Day: 3)")
    if belt_spell != label and belt_spell in {"Greater Ardor", "Greater Inferno", "Greater Freeze", "Greater Erosion"}:
        return [(belt_spell + " clicky", "Bool", 1)]
    if label == "Wizardry VI":
        return [("Wizardry", "Enhancement", "6")]
    if label in {"Rage — 5 Charges", "Rage — 5 Charges (Recharged/Day:5)"}:
        return [("Rage clicky", "Bool", 1)]
    if label in {"Curse of Foolishness", "Curse of Dullness"}:
        return [(label, "Bool", 1)]
    if label == "Summon Legendary Dinosaur — 1 Charge (Recharged/Day: 1)":
        return [("Summon Legendary Dinosaur clicky", "Bool", 1)]
    if label in {"Greater Efficacy — 2 Charges (Recharged/Day: 2)", "Greater Efficacy — 3 Charges (Recharged/Day: 3)"}:
        return [("Greater Efficacy clicky", "Bool", 1)]
    if label in {"Wild Mage Surge — 3 Charges", "Chain Lightning — 3 Charges (Recharged/Day:3)", "True Seeing — 1 Charges"}:
        return [(label.split(" — ", 1)[0] + " clicky", "Bool", 1)]
    if label == "Dark Discorporation":
        return [("Dark Discorporation clicky", "Bool", 1)]
    if label == "Starter":
        return [("Starter", "Bool", 1)]
    if label.startswith("DR "):
        amount, bypass = label[3:].split("/")
        if amount.isdecimal() and (bypass in {"Good", "Lawful", "Chaotic"}
                                   or (bypass == "Evil" and amount in {"5", "15", "50"})
                                   or (bypass == "-" and amount in {"2", "3", "5", "15"})):
            return [("DR", bypass, amount)]
    for prefix, name, bonus in (
        ("Quality Armor Bonus +", "Armor Class", "Quality"),
        ("Quality Stunning +", "Stunning", "Quality"),
        ("Attack Bonus +", "Accuracy", "Competence"),
        ("Accuracy +", "Accuracy", "Competence"),
        ("Rough Hide +", "Armor Class", "Primal Natural"),
        ("Legendary Conditioning +", "False Life (%)", "Legendary"),
    ):
        if label.startswith(prefix):
            amount = label[len(prefix):]
            if prefix.startswith("Legendary") and amount.endswith("%"):
                amount = amount[:-1]
            if amount.isdecimal():
                return [(name, bonus, amount)]
    raise ValueError(f"Unsupported reviewed armor effect {label!r}")


def signature(row, residual, carrier):
    payload = json.dumps([row, residual, carrier], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def _projector_grants(row):
    # The worn imbue prints after the socket but precedes the fired shot in the roster.
    hosts = {
        "The Astral Projector": (720636, 7, "III", "3", "II", "2", "66", "18"),
        "The Epic Astral Projector": (720635, 21, "V", "5", "IV", "4", "115", "28"),
    }
    rev, ml, tier, tier_value, rank, rank_value, power, life = hosts[row["name"]]
    labels = [f"Maximum Charge Tier {tier}", "Ghost Shot", f"Radiance +{power}",
              f"Lifesealed +{life}", "Ghostly", "Disrupting Weapons", "Green Augment Slot",
              f"Rune Arm Imbue: Evil Shot {rank}", "Craftable Rune Arm"]
    if ((row["revision"], row["ml"], row["type"], row["slot"]) != (rev, ml, "Rune Arms", "Offhand")
            or row["prefix"] != labels
            or row["positions"] != [[0, 0], [7, 1], [1, 2], [2, 3], [4, 4], [5, 5]]):
        raise ValueError(f"{row['name']}: changed rune arm identity, rank or occurrence")
    return [
        dict(name="Maximum Charge Tier", type="Untyped", value=tier_value),
        dict(name="Rune Arm Imbue: Evil Shot", type="Untyped", value=rank_value),
        dict(name="Ghost Shot", type="Bool", value=1),
        dict(name="Radiance", type="Equipment", value=power),
        dict(name="Ghostly", type="Bool", value=1),
        dict(name="Disrupting Weapons", type="Bool", value=1),
    ]


PHIARLAN_SHIELD_REVISIONS = {
    "Battered Phiarlan Shield (angular)": 677539,
    "Battered Phiarlan Shield (round)": 677528,
}
PHIARLAN_PRINTED_GRANTS = {
    "+3 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+3"),
    "Acid Guard +2": ("Acid Guard", "Bool", 1),
    "Acid Absorption +15%": ("Acid Absorption", "Enhancement", "15"),
    # Compatibility label only. The Phiarlan owner normalizes it to a presence.
    "Absorb Enchantment Spells": ("Absorb Enchantment Spells clicky", "Bool", 1),
}
CHAOS_BOTTLE_GRANTS = {
    "Spell Turmoil": ("Spell Turmoil", "Bool", 1),
    "Potency +52": ("Potency", "Equipment", "52"),
    "Wizardry +129": ("Wizardry", "Enhancement", "129"),
    "Magical Sheltering +16": ("Magical Sheltering", "Enhancement", "16"),
    "Taint of Chaos": ("Taint of Chaos", "Bool", 1),
}


LEGENDARY_CHAOS_BOTTLE_GRANTS = {
    "Spell Turmoil": CHAOS_BOTTLE_GRANTS["Spell Turmoil"],
    "Potency +98": ("Potency", "Equipment", "98"),
    "Wizardry +269": ("Wizardry", "Enhancement", "269"),
    "Magical Sheltering +33": ("Magical Sheltering", "Enhancement", "33"),
    "Taint of Chaos": CHAOS_BOTTLE_GRANTS["Taint of Chaos"],
}

LEADEN_CLOUDS_GRANTS = {
    "Spellcasting Implement +12": ("Universal Spell Power", "Implement", "12"),
    "+4 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+4"),
    "Sonic Lore V": ("Sonic Lore", "Equipment", "5"),
    "Thundering": ("Thundering", "Bool", 1),
    "Resonance +66": ("Sonic Spell Power", "Equipment", "66"),
}
LEADEN_CLOUDS_VARIANTS = {
    "Hammer of the Leaden Clouds (historic)": (631358, ["Thundering", "Resonance +66"]),
    "Hammer of the Leaden Clouds (level 12)": (649951, ["Resonance +66", "Thundering"]),
}


WHIRLING_BELT_VALUES = {
    "Belt of Whirling Blades": ("6", "9", "6", "3"),
    "Legendary Belt of Whirling Blades": ("11", "15", "11", "6"),
}
SEEKER_TAP_GRANTS = {
    "Toughness": ("Toughness", "Bool", 1),
    "Seeker +10": ("Seeker", "Enhancement", "10"),
    "Use Magic Device +5": ("Use Magic Device", "Competence", "5"),
}


SCOPED_ITEM_GRANTS = {
    'Dynamistic Quiver': {"Ranged Power +2": ("Ranged Power", "Enhancement", "2")},
    'Epic Dynamistic Quiver': {"Ranged Power +4": ("Ranged Power", "Enhancement", "4")},
    "Legendary Helm of Frost": {"Polar Ray — 5 Charges (Recharged/Day:5)": ("Polar Ray clicky", "Bool", 1)},
    "Legendary Illusionist's Garb": {"Prismatic Spray — 5 Charges (Recharged/Day:5)": ("Prismatic Spray clicky", "Bool", 1)},
    "Legendary Diabolist's Robe": {"Summon Monster IX — 5 Charges (Recharged/Day:5)": ("Summon Monster IX clicky", "Bool", 1)},
    "Legendary Dragon's Eye": {"Greater Efficacy — 5 Charges (Recharged/Day:5)": ("Greater Efficacy clicky", "Bool", 1)},
    "Jungle Cloak": {"Regrowth — 1 Charges (Recharged/Day:1)": ("Regrowth clicky", "Bool", 1)},
    "Legendary Big Top": {"Otto's Irresistible Dance — 3 Charges (Recharged/Day:3)": ("Otto's Irresistible Dance clicky", "Bool", 1)},
    "Legendary Darkstorm Helm": {"Call Lightning Storm — 3 Charges (Recharged/Day:3)": ("Call Lightning Storm clicky", "Bool", 1)},
    "Legendary Diabolist's Docent": {"Summon Monster IX — 3 Charges (Recharged/Day:3)": ("Summon Monster IX clicky", "Bool", 1)},
    "Hammer of Life": {"Restoration — 1 Charges": ("Restoration clicky", "Bool", 1)},
    "Hellfire Crossbow": {"Scorching Ray — 3 Charges": ("Scorching Ray clicky", "Bool", 1)},
    "Helm of Frost": {"Frost Lance — 3 Charges": ("Frost Lance clicky", "Bool", 1)},
    "Illusionist's Garb": {"Hypnotic Pattern — 5 Charges": ("Hypnotic Pattern clicky", "Bool", 1)},
    "Epic Stinkpelt's Hide": {"Cloudkill — 2 Charges": ("Cloudkill clicky", "Bool", 1)},
    "Epic Wolf Whistle": {"Summon Epic Thaarak Hound — 1 Charges": ("Summon Epic Thaarak Hound clicky", "Bool", 1)},
    "Epic Wooden Prayer Beads": {"Protection from Elements, Mass — 3 Charges (Recharged/Day:3)": ("Protection from Elements, Mass clicky", "Bool", 1)},
    "Eyes of Charming": {"Charm Person — 3 Charges": ("Charm Person clicky", "Bool", 1)},
    "Flamedagger": {"Burning Hands — 3 Charges (Recharged/Day:1)": ("Burning Hands clicky", "Bool", 1)},
    "Epic Sapphire Studded Buckles": {"Shield — 3 Charges": ("Shield clicky", "Bool", 1)},
    "Epic Shimmering Pendant": {"Suggestion — 3 Charges": ("Suggestion clicky", "Bool", 1)},
    "Epic Silver Flame Bracers": {"Restoration — 3 Charges": ("Restoration clicky", "Bool", 1)},
    "Epic Token of the Proven": {"Feather Fall — 3 Charges": ("Feather Fall clicky", "Bool", 1)},
    "Corsair's Cap": {"Water Breathing — 3 Charges": ("Water Breathing clicky", "Bool", 1)},
    "Crystal Prism": {"Suggestion": ("Suggestion clicky", "Bool", 1)},
    "Darkstorm Helm": {"Call Lightning Storm — 1 Charges": ("Call Lightning Storm clicky", "Bool", 1)},
    "Deezil's Ornament": {"Resist Energy: Fire": ("Resist Energy: Fire clicky", "Bool", 1)},
    "Diabolist's Docent": {"Summon Monster III — 1 Charges": ("Summon Monster III clicky", "Bool", 1)},
    "Draconic Necklace": {"Greater Heroism": ("Greater Heroism clicky", "Bool", 1)},
    "Emerald of the Twelve": {"Panacea": ("Panacea clicky", "Bool", 1)},
    "Epic Helm of Frost": {"Polar Ray — 5 Charges": ("Polar Ray clicky", "Bool", 1)},
    "Epic Illusionist's Garb": {"Prismatic Spray — 5 Charges": ("Prismatic Spray clicky", "Bool", 1)},
    "Epic Hellfire Crossbow": {"Scorching Ray — 3 Charges": ("Scorching Ray clicky", "Bool", 1)},
    "Epic Mask of Tragedy": {"Crushing Despair — 5 Charges": ("Crushing Despair clicky", "Bool", 1)},
    "Epic Ornamented Dagger (level 20)": {"Lesser Maximize — 3 Charges": ("Lesser Maximize clicky", "Bool", 1)},
    "Epic Ornamented Dagger (level 24)": {"Lesser Maximize — 3 Charges": ("Lesser Maximize clicky", "Bool", 1)},
    "Epic Ornamented Dagger (level 28)": {"Lesser Maximize — 3 Charges": ("Lesser Maximize clicky", "Bool", 1)},
    "Epic Pillar of Light": {"Searing Light — 3 Charges (Recharged/Day:3)": ("Searing Light clicky", "Bool", 1)},
    "Curative Cloak": {"Cure Light Wounds": ("Cure Light Wounds clicky", "Bool", 1)},
    "Cloak of Faith": {"Shield of Faith": ("Shield of Faith clicky", "Bool", 1)},
    "Bubble Belt": {"Water Breathing — 3 Charges": ("Water Breathing clicky", "Bool", 1)},
    "Brilliant Docent of the Dawn": {"Aid — 3 Charges": ("Aid clicky", "Bool", 1)},
    "Cape of the Roc": {"Roc's Strength — 3 Charges": ("Roc's Strength clicky", "Bool", 1)},
    "Bracers of Spiderkind": {"Summon Monster IV — 3 Charges (Recharged/Day:3)": ("Summon Monster IV clicky", "Bool", 1)},
    "Bete Noir": {"Unholy Blight  — 3 Charges": ("Unholy Blight clicky", "Bool", 1)},
    "Bouquet of Flowers": {"Good Hope — 20 Charges": ("Good Hope clicky", "Bool", 1)},
    "Blessed Goggles": {"Bless — 1 Charges": ("Bless clicky", "Bool", 1)},
    "Slave Master's Staff": {"Elemental Resonance +70": ("Elemental Resonance", "Equipment", "70")},
    "Boneshard Flute": {"Command Undead — 3 Charges": ("Command Undead clicky", "Bool", 1)},
    "Bluefire Necklace": {"Fire Shield (fire version) — 3 Charges": ("Fire Shield (fire version) clicky", "Bool", 1)},
    "Belt of Braided Beards": {"Teleport — 3 Charges (Recharged/Day:3)": ("Teleport clicky", "Bool", 1)},
    "Purple Chiton Pouch": {"Power in Pact +1": ("Power in Pact", "Enhancement", "1")},
    "Page Regalia: Exiled Tactica": {"Undying +270": ("Undying", "Enhancement", "270")},
    "Official Risia Ice Games Ice Skates": {"Tropical Winter Wonderland": ("Tropical Winter Wonderland", "Bool", 1)},
    "Bold Trinket": {"Damage Bonus +1": ("Deadly", "Competence", "1")},
    "Brass Beaver": {
        "Repair Moderate Damage": ("Repair Moderate Damage clicky", "Bool", 1),
        "Repair +7": ("Repair", "Competence", "7"),
    },
    "Battle Coin": {
        "Heal Moderate Wounds": ("Heal Moderate Wounds clicky", "Bool", 1),
        "Attack Bonus +1": ("Accuracy", "Competence", "1"),
    },
    "Legendary Madness of the Demon Lords": {
        "+16 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+16"),
        "Wild Frenzy +122": ('Wild Frenzy', None, '122'),
        "Unbalancing": ('Unbalancing', 'Bool', 1),
    },
    "Circle of Malevolence": {
        "Improved Harm \u2014 3 Charges": ('Improved Harm clicky', 'Bool', 1),
        "Resistance +10": ('Resistance', 'Resistance', '10'),
        "Vitality +44": ('False Life', 'Vitality', '44'),
        "Insightful Sheltering +17": ('Sheltering', 'Insight', '17'),
        "Intimidate +25": ('Intimidate', 'Competence', '25'),
        "Incite +120": ('Incite', 'Enhancement', '120'),
    },
    "Ring of Master Artifice (level 3)": {
        "Repair Light Damage": ("Repair Light Damage clicky", "Bool", 1),
        "Wizardry +57": ("Wizardry", "Enhancement", "57"),
        "Reconstruction +54": ("Reconstruction", "Equipment", "54"),
        "Repair Lore 8%": ("Repair Lore", "Equipment", "8"),
    },
    "Iron Cloak of the Wolf": {"Attack Bonus +2": ("Accuracy", "Competence", "2")},
    "Epic Ring of Baphomet": {
        "Bestow Curse \u2014 3 Charges": ("Bestow Curse clicky", "Bool", 1),
        "Strength +9": ("Strength", "Enhancement", "9"),
        "Physical Sheltering +24": ("Physical Sheltering", "Enhancement", "24"),
        "Alignment Absorption +18%": ("Alignment Absorption", "Enhancement", "18"),
        "Curse of Foolishness": ("Curse of Foolishness", "Bool", 1),
        "Curse of Repulsiveness": ("Curse of Repulsiveness", "Bool", 1),
    },
    "Epic Marshreed Cloak": {
        "Camouflage \u2014 3 Charges": ("Camouflage clicky", "Bool", 1),
        "Insightful Intelligence +4": ("Intelligence", "Insight", "4"),
        "Exceptional Nimble Skills +8": ("Nimble Skills Bonus", "Exceptional", "8"),
        "Hide +17": ("Hide", "Competence", "17"),
    },
    "Embrace of the Spider Queen": {
        "Exceptional Fortification +10%": ("Fortification", "Insight", "10"),
        "DR 5/-": ("DR", "-", "5"),
    },
    "Epic Diabolist's Robe": {
        "Summon Monster IX \u2014 3 Charges": ("Summon Monster IX clicky", "Bool", 1),
        "+6 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+6"),
        "Intelligence +9": ("Intelligence", "Enhancement", "9"),
        "Charisma +9": ("Charisma", "Enhancement", "9"),
        "Conjuration Focus +6": ("Conjuration Focus", "Equipment", "6"),
        "Spell Resistance +28": ("Spell Resistance", "Enhancement", "28"),
    },
    "Epic Scorched Bracers": {
        "Fire Storm \u2014 5 Charges": ("Fire Storm clicky", "Bool", 1),
        "Combustion +111": ("Fire Spell Power", "Equipment", "111"),
        "Physical Sheltering +24": ("Physical Sheltering", "Enhancement", "24"),
        "Fire Resistance +36": ("Fire Resistance", "Enhancement", "36"),
    },
    "Slaver's Hand Crossbow": {
        "Poison Burst": ("Poison Burst", "Bool", 1),
        "Bleed": ("Bleed", "Bool", 1),
        "Constitution Poison, Virulent": ("Constitution Poison, Virulent", "Bool", 1),
    },
    "Reflection of the Warblade": {
        "The Warblade's Wrath": ("The Warblade's Wrath", "Bool", 1),
        "Dripping with Magma": ("Dripping with Magma", "Bool", 1),
    },
    "Circle of Hatred": {
        "Harm — 3 Charges": ("Harm clicky", "Bool", 1),
        "Intimidate +15": ("Intimidate", "Competence", "15"),
        "Resistance +5": ("Resistance", "Resistance", "5"),
        "Incite +20": ("Incite", "Enhancement", "20"),
    },
    "Obsidian of the Twelve": {"Raise Dead — 2 Charges": ("Raise Dead clicky", "Bool", 1)},
    "Alabaster of the Twelve": {"Cure Serious Wounds, Mass — 3 Charges": ("Cure Serious Wounds, Mass clicky", "Bool", 1)},
    "Yogg-Ratha Plate": {"Protection from Evil — 3 Charges": ("Protection from Evil clicky", "Bool", 1)},
    "Xachosian Eardweller": {"Xachosian Spell Frenzy — 3 Charges": ("Xachosian Spell Frenzy clicky", "Bool", 1)},
    "Wolfinson's Monocular Enhancer": {"Reconstruct — 1 Charges": ("Reconstruct clicky", "Bool", 1)},
    "Wooden Prayer Beads": {"Bless — 3 Charges": ("Bless clicky", "Bool", 1)},
    "Wither, the Venomous Voice": {"Grip of Venom": ("Grip of Venom", "Bool", 1)},
    "Wolf Whistle": {"Charm Canine — 3 Charges": ("Charm Canine clicky", "Bool", 1)},
    "Wind Howler Mask": {"Tendon Slice +11": ("Tendon Slice", "Untyped", "11")},
    "Witchdoctor's Mantle": {"Will Save +2": ("Will Save", "Resistance", "2")},
    "Webs of the Drow Penitent": {"Enhanced Ki +1": ("Ki", "Untyped", "1")},
    "Weathered Targe": {"Densewood": ("Densewood", "Bool", 1)},
    "Wall of Wood (level 24)": {"DR 15/Slashing": ("DR", "Slashing", "15")},
    "Wall of Wood (level 23)": {"DR 10/Slashing": ("DR", "Slashing", "10")},
    "Wall of Wood (level 22)": {"DR 10/Slashing": ("DR", "Slashing", "10")},
    "Wall of Wood (level 17)": {"DR 10/Slashing": ("DR", "Slashing", "10")},
    "Wall of Wood (level 16)": {"DR 5/Slashing": ("DR", "Slashing", "5")},
    "Wall of Wood (level 15)": {"DR 5/Slashing": ("DR", "Slashing", "5")},
    "Volley, Arbalest of the Damned": {
        "Nightmares": ("Nightmares", "Bool", 1),
        "Blunted Ammunition": ("Blunted Ammunition", "Bool", 1),
    },
    "Visions of Precision": {"Enhanced Ki +3": ("Ki", "Untyped", "3")},
    "Vile Blasphemy": {"Power Drain — 1 Charges": ("Power Drain clicky", "Bool", 1)},
    "Vial of Slumberdust": {"Sleep — 3 Charges": ("Sleep clicky", "Bool", 1)},
    "Vestments of Light": {"Cure Light Wounds — 3 Charges": ("Cure Light Wounds clicky", "Bool", 1)},
    "Undying Gaze": {"Fear — 1 Charges": ("Fear clicky", "Bool", 1)},
    "Twisted Talisman": {"Blood Sacrifice — 3 Charges (Recharged/Day:1)": ("Blood Sacrifice clicky", "Bool", 1)},
    "Treasure Hunter's Spyglass (level 4)": {"Detect Secret Doors — 1 Charges": ("Detect Secret Doors clicky", "Bool", 1)},
    "Treasure Hunter's Spyglass (level 8)": {"Detect Secret Doors — 1 Charges": ("Detect Secret Doors clicky", "Bool", 1)},
    "Trapsmith's Crossbow (level 26)": {"Poison VIII": ("Poison", "Bool", 1)},
    "Trapsmith's Crossbow (level 27)": {"Poison VIII": ("Poison", "Bool", 1)},
    "Trapsmith's Crossbow (level 16)": {"Poison V": ("Poison", "Bool", 1)},
    "Trapsmith's Crossbow (level 25)": {"Poison VII": ("Poison", "Bool", 1)},
    "Trapsmith's Crossbow (level 14)": {"Poison IV": ("Poison", "Bool", 1)},
    "Trapsmith's Crossbow (level 15)": {"Poison V": ("Poison", "Bool", 1)},
    "Tower Shield of the Fallen Age": {'Rough Hide +7': ('Armor Class', 'Primal Natural', '7'), 'Legendary Conditioning +20%': ('False Life (%)', 'Legendary', '20')},
    "Tower Shield of the Golden Age": {'Legendary Conditioning +20%': ('False Life (%)', 'Legendary', '20')},
    "Tourney Armor": {"DR 5/Adamantine": ("DR", "Adamantine", "5")},
    "Topaz of the Twelve": {"Heal — 1 Charges": ("Heal clicky", "Bool", 1)},
    "Totemic Staff of Splinterskull": {"Summon Monster III — 3 Charges": ("Summon Monster III clicky", "Bool", 1)},
    "Token of the Proven": {"Feather Fall — 3 Charges": ("Feather Fall clicky", "Bool", 1)},
    "Thunderstorm Crescent (level 17)": {"Voltaic": ("Voltaic", "Bool", 1)},
    "Thunderstorm Crescent (level 22)": {"Voltaic": ("Voltaic", "Bool", 1)},
    "Thorn Blade (level 30)": {
        "Critical Wounding 3": ("Critical Wounding", "Bool", 1),
        "Legendary Cursespewing": ("Legendary Cursespewing", "Bool", 1),
    },
    "Thorn Boots": {"Rough Hide +3": ("Armor Class", "Primal Natural", "3")},
    "Thorn Blade (level 20)": {
        "Critical Wounding 2": ("Critical Wounding", "Bool", 1),
    },
    "Thorn Blade (level 25)": {
        "Critical Wounding 3": ("Critical Wounding", "Bool", 1),
        "Cursespewing": ("Cursespewing", "Bool", 1),
    },
    "Thorn Blade (level 10)": {
        "Critical Wounding 2": ("Critical Wounding", "Bool", 1),
    },
    "Thorn Blade (level 15)": {
        "Critical Wounding 2": ("Critical Wounding", "Bool", 1),
        "Cursespewing": ("Cursespewing", "Bool", 1),
    },
    "The Unbreakable Divinity": {"Temperance of Spirit": ("Temperance of Spirit", "Bool", 1)},
    "The Unspeakable Power": {"Legendary Ash": ("Legendary Ash", "Bool", 1)},
    "The Volley's Aria": {"Shadow Striker": ("Shadow Striker", "Bool", 1)},
    "The Wide Open Sky": {"Soul Tear": ("Soul Tear", "Bool", 1)},
    "The Turmoil Within (level 25)": {"Attack Bonus +4": ("Accuracy", "Competence", "4")},
    "The Turmoil Within (level 23)": {"Attack Bonus +4": ("Accuracy", "Competence", "4")},
    "The Turmoil Within (level 24)": {"Attack Bonus +4": ("Accuracy", "Competence", "4")},
    "The Slime Father's Staff": {
        "Legendary Slime": ("Legendary Slime", "Bool", 1),
        "Revel in Blood (Bludgeoning)": ("Revel in Blood (Bludgeoning)", "Bool", 1),
    },
    "The Turmoil Within (level 13)": {
        "Attack Bonus +2": ("Accuracy", "Competence", "2"),
    },
    "The Skull of the Horned King": {"Enhanced Bloodrage": ("Bloodrage", "Bool", 1)},
    "The Slayer of the Living": {"Revel in Blood (Magic)": ("Revel in Blood (Magic)", "Bool", 1)},
    "The Sixth Toe of the Shadow King": {"Smoke Screen +40%": ("Smoke Screen", "Enhancement", "40")},
    "The Inferno's Demands": {"Fire Vulnerability": ("Fire Vulnerability", "Bool", 1)},
    "The Inferno's Desire": {"Mind Tear": ("Mind Tear", "Bool", 1)},
    "The Heart's Walls": {"Legendary Conditioning +20%": ("False Life (%)", "Legendary", "20")},
    "The Immortal Sun Flask": {"Brilliance of the Shattered Sun": ("Brilliance of the Shattered Sun", "Bool", 1)},
    "The Hallowed Splinters": {"Mind Tear": ("Mind Tear", "Bool", 1)},
    "The Heart of the Prince": {"Lifeblood of the Undead Prince": ("Lifeblood of the Undead Prince", "Bool", 1)},
    "The Dragon Dagger": {"Dragon's Edge 3": ("Dragon's Edge", "Enhancement", "3")},
    "The Dumpster Fire": {"Shield +8": ("Armor Class", "Shield", "8")},
    "The Darkwood Skull": {"Darkwood": ("Darkwood", "Bool", 1)},
    "The Disciplinator": {"Smiting Weapons": ("Smiting Weapons", "Bool", 1)},
    "The Butcher's Mind": {"Legendary Ash": ("Legendary Ash", "Bool", 1)},
    "The Big Top": {"Otto's Resistible Dance": ("Otto's Resistible Dance clicky", "Bool", 1)},
    "The Blood of Demons": {"Blood Rage": ("Blood Rage", "Bool", 1)},
    "Thayan Pactmage's Bangle": {"Power in Pact +3": ("Power in Pact", "Enhancement", "3")},
    "The Baron's Bandolier": {"Blood Rage": ("Blood Rage", "Bool", 1)},
    "Terrorweb Chitin Breastplate": {"Superior Nimbleness": ("Superior Nimbleness", "Bool", 1)},
    "Thaarak Wraps": {"Phantasmal Killer": ("Phantasmal Killer clicky", "Bool", 1)},
    "Tenderizer": {"Maladroit": ("Maladroit", "Bool", 1)},
    "Terror": {"Phantasmal Killer": ("Phantasmal Killer clicky", "Bool", 1)},
    "Syne, the Way of the Melody": {"Melody: Imperial Resonance": ("Melody: Imperial Resonance", "Bool", 1)},
    "Templar's Bastion": {"DR 5/Evil": ("DR", "Evil", "5")},
    "Stygian Wrath": {"Sinister Chill": ("Sinister Chill", "Bool", 1)},
    "Sun Blade": {"Extra damage vs Undead": ("Extra damage vs Undead", "Bool", 1)},
    "Storm's Harness": {
        "Shocking": ("Shocking", "Bool", 1),
        "Shocking Blast": ("Shocking Blast", "Bool", 1),
        "Greater Reinforced Fists": ("Greater Reinforced Fists", "Bool", 1),
    },
    "Storna's Pendant": {"Insightful Faith": ("Faith", "Bool", 1)},
    "Storm in a Bottle": {"Stormrage": ("Stormrage clicky", "Bool", 1)},
    "Stonework Beam": {"Percussive Maintenance 2": ("Percussive Maintenance", "Bool", 1)},
    "Stone Shoes": {"Weighty Asset": ("Weighty Asset", "Bool", 1)},
    "Steps' Lenses of Seein' Hidden Hand Secrets": {"Hidden Hand Secret Visibility": ("Hidden Hand Secret Visibility", "Bool", 1)},
    "Stinkpelt's Hide": {"Curse of Repulsiveness": ("Curse of Repulsiveness", "Bool", 1)},
    "Steady Handed Armbands (level 25)": {"Attack Bonus +4": ("Accuracy", "Competence", "4")},
    "Steel-Toed Steps": {"Diehard": ("Diehard", "Bool", 1)},
    "Steady Handed Armbands (level 23)": {"Attack Bonus +4": ("Accuracy", "Competence", "4")},
    "Steady Handed Armbands (level 24)": {"Attack Bonus +4": ("Accuracy", "Competence", "4")},
    "Steady Handed Armbands (level 13)": {"Attack Bonus +1": ("Accuracy", "Competence", "1")},
    "Steady Handed Armbands (level 14)": {"Attack Bonus +2": ("Accuracy", "Competence", "2")},
    "Statica, the Concentrated Charge": {"Lightning Lash": ("Lightning Lash", "Bool", 1)},
    "Steady Handed Armbands (level 12)": {"Attack Bonus +1": ("Accuracy", "Competence", "1")},
    "Staff of Irian": {
        "Deific Focus III": ("Deific Focus", "Sacred", "3"),
        "Irian's Fury": ("Irian's Fury", "Bool", 1),
        "Irian's Might": ("Irian's Might", "Bool", 1),
    },
    "Staff of Arcane Power": {"Staff of Arcane Power: Spell Selection": ("Staff of Arcane Power: Spell Selection clicky", "Bool", 1)},
    "Staff of Fleshshaping": {
        "Healing Lore V": ("Healing Lore", "Equipment", "5"),
        "Void Lore V": ("Negative Lore", "Equipment", "5"),
        "Efficient Metamagic - Empower Healing II": ("Efficient Metamagic - Empower Healing", "Enhancement", "2"),
    },
    "Spiral, the Voice of the Elements": {"Elemental Spiral": ("Elemental Spiral", "Bool", 1)},
    "St. Mu'Ray's Fire": {
        "Rune Arm Charge Rate: 25%": ("Rune Arm Charge Rate", "Enhancement", "25"),
        # Preserve the Roman rank consumed by the existing lore normalization.
        "Lightning Lore VII": ("Lightning Lore", "Equipment", "7"),
    },
    "Spite, the Fractured Shards": {
        "Sovereign Disruption": ("Sovereign Disruption", "Bool", 1),
        "Hemorrhaging": ("Hemorrhaging", "Bool", 1),
    },
    "Spear of the Mournlands": {"Touch of the Mournlands": ("Touch of the Mournlands", "Bool", 1)},
    "Spider Silk Robe": {"Move Silently +5": ("Move Silently", "Competence", "5")},
    "Spear of the Hunter": {
        "The Falling Star": ("The Falling Star", "Bool", 1),
        "Thrill of the Hunt": ("Thrill of the Hunt", "Bool", 1),
    },
    "Smuggler's Gear": {"Blur": ("Blur clicky", "Bool", 1)},
    "Song-Chime Locket": {"Melody: Bulwark": ("Melody: Bulwark", "Bool", 1)},
    "Sly Gloves": {"Attack Bonus +2": ("Accuracy", "Competence", "2")},
    "Small Shard Trinket": {"Cure Serious Wounds": ("Cure Serious Wounds clicky", "Bool", 1)},
    "Sinister Handaxe": {
        "+5 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+5"),
        "Bleed": ("Bleed", "Bool", 1),
        "Keen": ("Keen", "Bool", 1),
    },
    "Sir Squilliam V, Esq.": {
        "Legendary Ice Shards Guard": ("Legendary Ice Shards Guard", "Bool", 1),
    },
    "Signet of the Prince of Pleasure": {
        "Healing Intensity +12%": ("Healing Intensity", "Enhancement", "12"),
        "Efficient Metamagic - Empower Healing I": ("Efficient Metamagic - Empower Healing", "Enhancement", "1"),
    },
    "Legendary Signet of the Prince of Pleasure": {
        "Efficient Metamagic - Empower Healing II": ("Efficient Metamagic - Empower Healing", "Enhancement", "2"),
    },
    "Silence of the Tasty Hams": {
        "Shadow Weapons": ("Shadow Weapons clicky", "Bool", 1),
    },
    "Sightless": {
        "Ranged Power +6": ("Ranged Power", "Enhancement", "6"),
        "Melee Power +6": ("Melee Power", "Enhancement", "6"),
    },
    "Signet of Caustic Persuasion": {
        "Melf's Acid Arrow": ("Melf's Acid Arrow clicky", "Bool", 1),
        "Corrosion +66": ("Acid Spell Power", "Equipment", "66"),
    },
    "Shield of Morning (level 17)": {
        "Shield of Lesser Sunburst": ("Shield of Lesser Sunburst", "Bool", 1),
    },
    "Shield of Morning (level 26)": {
        "Shield of Greater Sunburst": ("Shield of Greater Sunburst", "Bool", 1),
    },
    "Shen's Robe": {
        "Solid Fog": ("Solid Fog clicky", "Bool", 1),
    },
    "Shard of Xoriat": {
        "Summon Xoriat Horror": ("Summon Xoriat Horror clicky", "Bool", 1),
    },
    "Shimmering Arrowhead": {
        "Attack Bonus +2": ("Accuracy", "Competence", "2"),
    },
    "Rahl's Might": {
        "Improved Destruction": ("Improved Destruction", "Bool", 1),
    },
    "Shadow Dragonplate Armor": {
        "Shadow Phase": ("Shadow Phase clicky", "Bool", 1),
    },
    "Shadow Dragonscale Armor": {
        "Shadow Phase": ("Shadow Phase clicky", "Bool", 1),
    },
    "Shadow Dragonhide Armor": {
        "Shadow Phase": ("Shadow Phase clicky", "Bool", 1),
    },
    "Sanctity, the Morninglord's Keep": {
        "Holy 6": ("Holy", "Bool", 1),
        "Axiomatic 6": ("Axiomatic", "Bool", 1),
        "Cold Iron": ("Cold Iron", "Bool", 1),
        "Ghostbane 6": ("Ghostbane", "Bool", 1),
        "Coruscating 6": ("Coruscating", "Bool", 1),
        "Metalline": ("Metalline", "Bool", 1),
    },
    "Scepter of the Fleshweaver": {
        "Spellcasting Implement +10": ("Universal Spell Power", "Implement", "10"),
        "+4 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+4"),
        "Stone to Flesh": ("Stone to Flesh clicky", "Bool", 1),
    },
    "Ruby Encrusted Gauntlets": {
        "Flame Strike": ("Flame Strike clicky", "Bool", 1),
        "Combustion +73": ("Fire Spell Power", "Equipment", "73"),
        "Radiance +73": ("Radiance", "Equipment", "73"),
    },
    "Sacrificial Dagger": {
        "Poison Burst": ("Poison Burst", "Bool", 1),
        "Negative Energy Spike": ("Negative Energy Spike", "Bool", 1),
        "Life Stealing": ("Life Stealing", "Bool", 1),
        "Lesser Vampirism": ("Lesser Vampirism", "Bool", 1),
    },
    "Epic Robe of Shadow (level 20)": {
        "Void Lore VI": ("Negative Lore", "Equipment", "6"),
    },
    "Epic Robe of Shadow (level 24)": {
        "Void Lore VI": ("Negative Lore", "Equipment", "6"),
    },
    "Robe of Shadow (level 12)": {
        "Void Lore IV": ("Negative Lore", "Equipment", "4"),
    },
    "Robe of Shadow (level 16)": {
        "Void Lore V": ("Negative Lore", "Equipment", "5"),
    },
    "Robe of Shadow (level 4)": {
        "Nullification +42": ("Negative Spell Power", "Equipment", "42"),
        "Void Lore II": ("Negative Lore", "Equipment", "2"),
    },
    "Robe of Shadow (level 8)": {
        "Nullification +54": ("Negative Spell Power", "Equipment", "54"),
        "Void Lore III": ("Negative Lore", "Equipment", "3"),
    },
    "Ring of the High Priest": {
        "Greater Command": ("Greater Command clicky", "Bool", 1),
        "Wisdom +6": ("Wisdom", "Enhancement", "6"),
    },
    "Ring of Prowess": {
        "Melee Power +2": ("Melee Power", "Enhancement", "2"),
        "Ranged Power +2": ("Ranged Power", "Enhancement", "2"),
    },
    "Ring of Baphomet": {
        "Bestow Curse": ("Bestow Curse clicky", "Bool", 1),
        "Strength +6": ("Strength", "Enhancement", "6"),
        "Physical Sheltering +15": ("Physical Sheltering", "Enhancement", "15"),
        "Alignment Absorption +15%": ("Alignment Absorption", "Enhancement", "15"),
        "Curse of Foolishness": ("Curse of Foolishness", "Bool", 1),
        "Curse of Repulsiveness": ("Curse of Repulsiveness", "Bool", 1),
    },
    "Ring of Balance": {
        "Dismissal": ("Dismissal clicky", "Bool", 1),
        "Balance +13": ("Balance", "Competence", "13"),
    },
    "Rebellion": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
    },
    "Drow Piwafwi": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
    },
    "Bravo's Sword": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
    },
    "Shard of the Shadowfell": {
        "Sneak Attack Bonus +4": ("Deception", "Sneak Attack", "4"),
    },
    "Backstabber's Gloves (level 25)": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
        "Insightful Sneak Attack Bonus +3": ("Deception", "Insight", "3"),
    },
    "Backstabber's Gloves (level 24)": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
        "Insightful Sneak Attack Bonus +2": ("Deception", "Insight", "2"),
    },
    "Backstabber's Gloves (level 23)": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
        "Insightful Sneak Attack Bonus +1": ("Deception", "Insight", "1"),
    },
    "Backstabber's Gloves (level 14)": {
        "Sneak Attack Bonus +4": ("Deception", "Sneak Attack", "4"),
    },
    "Backstabber's Gloves (level 13)": {
        "Sneak Attack Bonus +4": ("Deception", "Sneak Attack", "4"),
    },
    "Backstabber's Gloves (level 12)": {
        "Sneak Attack Bonus +3": ("Deception", "Sneak Attack", "3"),
    },
    "Assassin Initiate's Leathers (level 15)": {
        "Sneak Attack Bonus +3": ("Deception", "Sneak Attack", "3"),
    },
    "Assassin Initiate's Leathers (level 13)": {
        "Sneak Attack Bonus +2": ("Deception", "Sneak Attack", "2"),
    },
    "Assassin Initiate's Leathers (level 14)": {
        "Sneak Attack Bonus +2": ("Deception", "Sneak Attack", "2"),
    },
    "Lenses of Opportunity": {
        "Seeker +4": ("Seeker", "Enhancement", "4"),
        "Sneak Attack Bonus +3": ("Deception", "Sneak Attack", "3"),
    },
    "Goggles of Intuition": {
        "Sneak Attack Bonus +2": ("Deception", "Sneak Attack", "2"),
    },
    "Tharne's Goggles": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
    },
    "Treason": {
        "Sneak Attack Bonus +3": ("Deception", "Sneak Attack", "3"),
    },
    "Seal of House Avithoul": {
        "Sneak Attack Bonus +5": ("Deception", "Sneak Attack", "5"),
        "Insightful Sneak Attack Bonus +3": ("Deception", "Insight", "3"),
    },
    "Wretched Twilight": {
        "Sneak Attack Bonus +4": ("Deception", "Sneak Attack", "4"),
    },
    "Purple Dragon Armor": {
        "Fortification +100%": ("Fortification", "Enhancement", "100"),
        "DR 5/-": ("DR", "-", "5"),
    },
    "Purging the Pantheon": {
        "Quell": ("Quell clicky", "Bool", 1),
        "Fortification +75%": ("Fortification", "Enhancement", "75"),
        "Protection +5": ("Armor Class", "Deflection", "5"),
    },
    "Precision Lenses": {
        "Manslayer": ("Manslayer", "Bool", 1),
    },
    "Poniard of Pain": {
        "Freezing 4": ("Freezing", "Bool", 1),
    },
    "Polycurse Dagger": {
        "Corrosive Salt": ("Corrosive Salt", "Bool", 1),
    },
    "Epic Helm of the Red Dragon": {
        "Fire Shield (fire version)": ("Fire Shield (fire version) clicky", "Bool", 1),
    },
    "Planar Lariat": {
        "Greater Heroism": ("Greater Heroism clicky", "Bool", 1),
        "Quality Shield +1": ("Armor Class", "Quality", "1"),
    },
    "Perfected Helm of the Red Dragon": {
        "Fire Shield (fire version)": ("Fire Shield (fire version) clicky", "Bool", 1),
    },
    "Palisade, the Ward of Karliath": {
        "Legendary Conditioning +15%": ("False Life (%)", "Legendary", "15"),
        "Curse Absorption": ("Curse Absorption", "Bool", 1),
    },
    "Official Kobold Union Buckle": {
        "Carrying Capacity +5": ("Carrying Capacity", "Enhancement", "5"),
    },
    "Null, the Darkness Without": {
        "Nullification +145": ("Negative Spell Power", "Equipment", "145"),
        "Insightful Nullification +72": ("Negative Spell Power", "Insight", "72"),
        "Void Lore 21%": ("Negative Lore", "Equipment", "21"),
        "Insightful Necromancy Focus +3": ("Necromancy Focus", "Insight", "3"),
        "Devotion +145": ("Positive Spell Power", "Equipment", "145"),
        "Insightful Devotion +72": ("Positive Spell Power", "Insight", "72"),
        "Healing Lore 21%": ("Healing Lore", "Equipment", "21"),
        # This legacy rank carrier is consumed by null_sickle.bind_hands;
        # no stacking type is stated or scored.
        "Efficient Metamagic - Empower Healing II": ("Efficient Metamagic - Empower Healing", "Enhancement", "2"),
        "Spellcasting Implement +28": ("Universal Spell Power", "Implement", "28"),
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
    },
    "Noxious Embers": {
        "Lesser Maximize": ("Lesser Maximize clicky", "Bool", 1),
    },
    "Nightforge Armbands": {
        "Heroism": ("Heroism clicky", "Bool", 1),
    },
    "Nicked Kama": {
        "Tendon Slice +3": ("Tendon Slice", "Untyped", "3"),
        "Deadly +3": ("Deadly", "Competence", "3"),
    },
    "Nether Grasps (level 16)": {
        "Diversion 20% (Insight)": ("Diversion 20% (Insight)", "Bool", 1),
    },
    "Necklace of Contemplation": {
        "Attack Bonus +1": ("Accuracy", "Competence", "1"),
    },
    "Mysterious Bauble": {
        "Major Mnemonic Aid": ("Major Mnemonic Aid clicky", "Bool", 1),
    },
    "Mycelic Mauler": {
        "Acidic 3": ("Acidic", "Bool", 1),
        "Corroding 7": ("Corroding", None, "7"),
        "Staggering 45": ("Staggering", "Bool", 1),
        "Crippling": ("Crippling", "Bool", 1),
    },
    "Mummy Wrappings": {
        "Fearsome": ("Fearsome", "Bool", 1),
    },
    "Mithral Cloak of the Wolf": {
        "Dodge +6%": ("Dodge", "Enhancement", "6"),
        "Attack Bonus +3": ("Accuracy", "Competence", "3"),
        "Diversion 20% (Insight)": ("Diversion 20% (Insight)", "Bool", 1),
    },
    "Marilith Chain": {
        # #911 receipt 8186093712. Restore only the truncated intake tuple.
        # dr_qualifiers (#1302) emits the single full OR-bypass presence.
        "DR 5/Good or Lawful": ("DR", "Good", "5"),
        "Taint of Evil": ("Taint of Evil", "Bool", 1),
    },
    "Litany of the Dead": {
        "Turn the Page": ("Turn the Page clicky", "Bool", 1),
        "Litany of the Dead - Ability Bonus": ("Litany of the Dead - Ability Bonus", None, "1"),
        "Litany of the Dead - Combat Bonus": ("Litany of the Dead - Combat Bonus", "Profane", "1"),
    },
    "Lenses of the Woodsman": {
        "Attack Bonus +3": ("Accuracy", "Competence", "3"),
        "Seeker +6": ("Seeker", "Enhancement", "6"),
    },
    "Legendary Wind Howler Bracers": {
        "Cyclonic Blast": ("Cyclonic Blast clicky", "Bool", 1),
    },
    "Legendary Tower Shield of the Fallen Age": {
        "Rough Hide +14": ("Armor Class", "Primal Natural", "14"),
        "Legendary Conditioning 20%": ("False Life (%)", "Legendary", "20"),
    },
    "Legendary Sunken Radiance": {
        "Sovereign Banishing": ("Sovereign Banishing", "Bool", 1),
    },
    "Legendary Stinkpelt's Hide": {
        "Cloudkill": ("Cloudkill clicky", "Bool", 1),
        "Curse of Repulsiveness": ("Curse of Repulsiveness", "Bool", 1),
    },
    "Legendary Small Shield of the Fallen Age": {
        "Rough Hide +14": ("Armor Class", "Primal Natural", "14"),
        "Conditioning 10%": ("False Life (%)", "Legendary", "10"),
    },
    "Legendary Sinister Handaxe": {
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Keen": ("Keen", "Bool", 1),
        "Better Offhanded": ("Better Offhanded", "Bool", 1),
    },
    "Legendary Severed Tentacle": {
        "Titan's Grip": ("Titan's Grip clicky", "Bool", 1),
    },
    "Legendary Ring of Unbridled Might": {
        "Insightful Stunning +7": ("Stunning", "Insight", "7"),
        "Insightful Accuracy +10": ("Accuracy", "Insight", "10"),
    },
    "Legendary Ring of Prowess": {
        "Melee Power +8": ("Melee Power", "Enhancement", "8"),
        "Ranged Power +8": ("Ranged Power", "Enhancement", "8"),
    },
    "Legendary Ring of Baphomet": {
        "Bestow Curse": ("Bestow Curse clicky", "Bool", 1),
        "Curse of Foolishness": ("Curse of Foolishness", "Bool", 1),
        "Curse of Repulsiveness": ("Curse of Repulsiveness", "Bool", 1),
    },
    "Legendary Resplendant Fury": {
        "Insightful Radiance +71": ("Radiance", "Insight", "71"),
        "Coalesced Flame": ("Coalesced Flame", "Bool", 1),
    },
    "Legendary Precision Lenses": {
        "Manslayer": ("Manslayer", "Bool", 1),
    },
    "Legendary Planar Lariat": {
        "Greater Heroism": ("Greater Heroism clicky", "Bool", 1),
        "Quality Shield +3": ("Armor Class", "Quality", "3"),
    },
    "Legendary Immaculate Globe": {
        "Permanent Efficacy": ("Permanent Efficacy", "Bool", 1),
    },
    "Legendary Helm of the Red Dragon": {
        "Fire Shield (fire version)": ("Fire Shield (fire version) clicky", "Bool", 1),
    },
    "Legendary Flamewhip Belt": {
        "Fire Intensity +24%": ("Fire Intensity", "Enhancement", "24"),
        "Quality Wizardry +79": ("Wizardry", "Quality", "79"),
    },
    "Legendary Dwarven Brawler's Wraps": {
        "Greater Reinforced Fists": ("Greater Reinforced Fists", "Bool", 1),
        "Glass Jaw Strike": ("Glass Jaw Strike", "Bool", 1),
    },
    "Legendary Dusk Heart": {
        "Mass Death Ward": ("Death Ward, Mass clicky", "Bool", 1),
        "Dusk": ("Dusk", "Bool", 1),
    },
    "Legendary Duergarcraft Buckler": {
        "Legendary Conditioning": ("False Life (%)", "Legendary", "5"),
    },
    "Legendary Drow Captain's Mask": {
        "Teleport": ("Teleport clicky", "Bool", 1),
        "Smoke Screen +40%": ("Smoke Screen", "Enhancement", "40"),
        "Physical Sheltering +41": ("Physical Sheltering", "Enhancement", "41"),
    },
    "Legendary Bracers of the Spider Queen": {
        "Necromancy Focus +13": ("Necromancy Focus", "Equipment", "13"),
        "Insightful Necromancy Focus +6": ("Necromancy Focus", "Insight", "6"),
        "Efficient Metamagic - Empower II": ("Efficient Metamagic - Empower", "Enhancement", "2"),
    },
    "Legendary Book of Spirits": {
        "Ghostly": ("Ghostly", "Bool", 1),
        "Diversion +20%": ("Diversion", "Enhancement", "20"),
    },
    "Lash, the Arbalest of Arcs": {
        "Lightning Lash": ("Lightning Lash", "Bool", 1),
        "Sparkscale": ("Sparkscale", "Bool", 1),
        "Legendary Armor-Piercing 5%": ("Armor-Piercing", "Legendary", "5"),
    },
    "Lantern of the Abyss": {
        "Firestorm Lore +13%": ("Firestorm Lore", "Equipment", "13"),
        "Burning Glory 1": ("Burning Glory", None, "1"),
        "Rough Hide +7": ("Armor Class", "Primal Natural", "7"),
    },
    "Kelas' Volatile Mixture": {
        "Legendary Virulent Poison Guard": ("Legendary Virulent Poison Guard", "Bool", 1),
        "Legendary Air Guard": ("Legendary Air Guard", "Bool", 1),
        "The Golden Curse": ("The Golden Curse", "Bool", 1),
    },
    "Keeper of the Crimson Covenant": {
        "First Litany of the Crimson Covenant": ("First Litany of the Crimson Covenant", "Bool", 1),
        "Second Litany of the Crimson Covenant": ("Second Litany of the Crimson Covenant", "Bool", 1),
        "Third Litany of the Crimson Covenant": ("Third Litany of the Crimson Covenant", "Bool", 1),
        "Final Litany of the Crimson Covenant": ("Final Litany of the Crimson Covenant", "Bool", 1),
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Keen": ("Keen", "Bool", 1),
    },
    "Implement of the Deep Woods": {
        "Fire Lore VI": ("Fire Lore", "Equipment", "6"),
        "Lightning Lore VI": ("Lightning Lore", "Equipment", "6"),
        "Restoration": ("Restoration clicky", "Bool", 1),
    },
    "Epic Quiver of Alacrity": {
        "Concentration -50": ("Concentration", "Penalty", "-50"),
        "Stealth Strike": ("Stealth Strike", "Bool", 1),
        # Qualifying attack only. #1300 restores the separate +6 damage once.
        "Insightful Sneak Attack Bonus +4": ("Deception", "Insight", "4"),
    },
    "Epic Locus of Vol": {
        "Fearsome": ("Fearsome", "Bool", 1),
        "Blood Rage": ("Blood Rage", "Bool", 1),
    },
    "Epic Litany of the Dead": {
        "Turn the Page": ("Turn the Page clicky", "Bool", 1),
        "Litany of the Dead II - Ability Bonus": ("Litany of the Dead II - Ability Bonus", "Profane", "2"),
        "Litany of the Dead II - Combat Bonus": ("Litany of the Dead II - Combat Bonus", "Profane", "4"),
    },
    "Epic Docent of Shadow (level 24)": {
        "Void Lore VI": ("Negative Lore", "Equipment", "6"),
    },
    "Epic Docent of Shadow (level 20)": {
        "Void Lore VI": ("Negative Lore", "Equipment", "6"),
    },
    "Docent of Shadow (level 16)": {
        "Void Lore V": ("Negative Lore", "Equipment", "5"),
    },
    "Docent of Shadow (level 4)": {
        "Void Lore II": ("Negative Lore", "Equipment", "2"),
    },
    "Docent of Shadow (level 12)": {
        "Nullification +66": ("Negative Spell Power", "Equipment", "66"),
        "Void Lore IV": ("Negative Lore", "Equipment", "4"),
        "Necromancy Focus I": ("Necromancy Focus", "Equipment", "1"),
    },
    "Docent of Shadow (level 8)": {
        "Nullification +54": ("Negative Spell Power", "Equipment", "54"),
        "Void Lore III": ("Negative Lore", "Equipment", "3"),
    },
    "Crystallized Eternity (level 36)": {
        "Tendon Slice 12": ("Tendon Slice", "Untyped", "12"),
        "Electrifying 7": ("Electrifying", "Bool", 1),
        "Freezing 16": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 32)": {
        "Tendon Slice 11": ("Tendon Slice", "Untyped", "11"),
        "Electrifying 6": ("Electrifying", "Bool", 1),
        "Freezing 15": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 28)": {
        "Tendon Slice 10": ("Tendon Slice", "Untyped", "10"),
        "Electrifying 6": ("Electrifying", "Bool", 1),
        "Freezing 13": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 24)": {
        "Tendon Slice 9": ("Tendon Slice", "Untyped", "9"),
        "Electrifying 5": ("Electrifying", "Bool", 1),
        "Freezing 12": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 20)": {
        "Tendon Slice 8": ("Tendon Slice", "Untyped", "8"),
        "Electrifying 4": ("Electrifying", "Bool", 1),
        "Freezing 10": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 16)": {
        "Tendon Slice 6": ("Tendon Slice", "Untyped", "6"),
        "Electrifying 4": ("Electrifying", "Bool", 1),
        "Freezing 9": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 12)": {
        "Tendon Slice 5": ("Tendon Slice", "Untyped", "5"),
        "Electrifying 3": ("Electrifying", "Bool", 1),
        "Freezing 7": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 8)": {
        "Tendon Slice 4": ("Tendon Slice", "Untyped", "4"),
        "Electrifying 2": ("Electrifying", "Bool", 1),
        "Freezing 6": ("Freezing", "Bool", 1),
    },
    "Crystallized Eternity (level 4)": {
        "Tendon Slice 3": ("Tendon Slice", "Untyped", "3"),
        "Electrifying 2": ("Electrifying", "Bool", 1),
        "Freezing 4": ("Freezing", "Bool", 1),
    },
    "Dream Cloak": {
        "Deep Slumber": ("Deep Slumber clicky", "Bool", 1),
        "Enchantment Focus I": ("Enchantment Focus", "Equipment", "1"),
        "Charisma +5": ("Charisma", "Enhancement", "5"),
    },
    "Divinity, the Morninglord's Goal": {
        "Holy 6": ("Holy", "Bool", 1),
        "Axiomatic 6": ("Axiomatic", "Bool", 1),
        "Cold Iron": ("Cold Iron", "Bool", 1),
        "Ghostbane 6": ("Ghostbane", "Bool", 1),
        "Coruscating 6": ("Coruscating", "Bool", 1),
        "Metalline": ("Metalline", "Bool", 1),
    },
    "Bard's Cloak": {
        "Greater Command": ("Greater Command clicky", "Bool", 1),
        "Charisma +6": ("Charisma", "Enhancement", "6"),
        "Perform +15": ("Perform", "Competence", "15"),
    },
    "Adamantine Cloak of the Wolf": {
        "Attack Bonus +4": ("Accuracy", "Competence", "4"),
        "Diversion 20% (Insight)": ("Diversion 20% (Insight)", "Bool", 1),
    },
    "Epic Seraphim": {
        "Sacred": ("Sacred", "Bool", 1),
        "Insightful Faith": ("Faith", "Bool", 1),
    },
    "Legendary Null Blade": {
        "+16 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+16"),
        "Unholy 7": ("Unholy", "Bool", 1),
        "Murderous Edge": ("Murderous Edge", "Bool", 1),
        "Lawful Outsider Bane 7": ("Lawful Outsider Bane", "Bool", 1),
        "Taint of Evil": ("Taint of Evil", "Bool", 1),
    },
    "Epic Golden Guile": {
        "Ghostly": ("Ghostly", "Bool", 1),
        "Bluff +17": ("Bluff", "Competence", "17"),
        "Diplomacy +17": ("Diplomacy", "Competence", "17"),
        # Preserve the split intake text. #1043 applies the qualified
        # +5 Enhancement Bluff once in harvest_affixes.
        "Improved Deception +17": ("Improved Deception +17 (Bug: Provides +5 to bluff, not", None, "17"),
        "Exceptional Alluring Skills +8": ("Alluring Skills Bonus", "Exceptional", "8"),
    },
    "The Brass Admiral": {
        "Strength +14": ("Strength", "Enhancement", "14"),
        "Insightful Command +7": ("Command", "Insight", "7"),
        "Insightful Combat Mastery +6": ("Combat Mastery", "Insight", "6"),
        "Tendon Slice 11": ("Tendon Slice", "Untyped", "11"),
    },
    "Legendary Mycelic Mauler": {
        "Acidic 7": ("Acidic", "Bool", 1),
        "Corroding 16": ("Corroding", None, "16"),
        "Staggering 117": ("Staggering", "Bool", 1),
        "Crippling": ("Crippling", "Bool", 1),
    },
    "Legendary Lantern of the Abyss": {
        "Power of Firestorm +169": ("Power of the Firestorm", "Equipment", "169"),
        "Firestorm Lore +25%": ("Firestorm Lore", "Equipment", "25"),
        "Burning Glory 6": ("Burning Glory", None, "6"),
        "Rough Hide +16": ("Armor Class", "Primal Natural", "16"),
    },
    "Epic Cavalry Plate (legacy) (level 24)": {
        "+6 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+6"),
        "Demonic Shield": ("Demonic Shield", "Bool", 1),
        "DR 13/Chaotic": ("DR", "Chaotic", "13"),
        "Resistance +7": ("Resistance", "Resistance", "7"),
        "Mithral": ("Mithral", "Bool", 1),
    },
    "Brine Shaman's Staff": {
        "Spellcasting Implement +6": ("Universal Spell Power", "Implement", "6"),
        "+2 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+2"),
        "Tidal": ("Tidal", "Bool", 1),
        "Gust of Wind": ("Gust of Wind clicky", "Bool", 1),
    },
    "Restored Elfcraft Breastplate": {
        "+6 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+6"),
        "Spell Penetration III": ("Spell Penetration", "Equipment", "3"),
        "Spell Lore VI": ("Spell Lore", "Equipment", "6"),
        "Potency +72": ("Potency", "Equipment", "72"),
        "Mithral": ("Mithral", "Bool", 1),
    },
    "Esper, the Shadowblade": {
        "Spellcasting Implement +29": ("Universal Spell Power", "Implement", "29"),
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Shadowblade": ("Shadowblade", "Bool", 1),
        "Impactful 6": ("Impactful", "Bool", 1),
        "Force Blast 6": ("Force Blast", "Bool", 1),
        "Constricting Nightmare": ("Constricting Nightmare", "Bool", 1),
    },
    "Legendary Twisted Missile": {
        "Dragging of Depths 6": ("The Dragging of the Depths", "Bool", 1),
        "Maiming 6": ("Maiming", "Bool", 1),
        "Weaken Undead": ("Weaken Undead", "Bool", 1),
        "Returning": ("Returning", "Bool", 1),
    },
    "Legendary Tinder": {
        "Legendary Magma Surge": ("Legendary Magma Surge", "Bool", 1),
        "Flaming Blast 6": ("Flaming Blast", "Bool", 1),
        "Fire Lore +21%": ("Fire Lore", "Equipment", "21"),
        "Combustion +146": ("Fire Spell Power", "Equipment", "146"),
    },
    "Drow Captain's Mask": {
        "Teleport": ("Teleport clicky", "Bool", 1),
        "Smoke Screen +22%": ("Smoke Screen", "Enhancement", "22"),
        "Dodge +7%": ("Dodge", "Enhancement", "7"),
        "Physical Sheltering +17": ("Physical Sheltering", "Enhancement", "17"),
    },
    "Amulet of the Brute": {
        "Curse of Dullness": ("Curse of Dullness", "Bool", 1),
        "Curse of Foolishness": ("Curse of Foolishness", "Bool", 1),
        "Constitution +1": ("Constitution", "Enhancement", "1"),
    },
    "Moldy Quarterstaff": {"Starter": ("Starter", "Bool", 1)},
    "Moldy Light Crossbow": {"Starter": ("Starter", "Bool", 1)},
    "Rusty Rapier": {"Starter": ("Starter", "Bool", 1)},
    "Rusty Longsword": {"Starter": ("Starter", "Bool", 1)},
    "Rusty Heavy Mace": {"Starter": ("Starter", "Bool", 1)},
    "Rusty Great Axe": {"Starter": ("Starter", "Bool", 1)},
    "Ember Sickle": {"Starter": ("Starter", "Bool", 1)},
    "Ember Shortbow": {"Starter": ("Starter", "Bool", 1)},
    "Ember Repeating Light Crossbow": {"Starter": ("Starter", "Bool", 1)},
    "Ember Rapier": {"Starter": ("Starter", "Bool", 1)},
    "Ember Longsword": {"Starter": ("Starter", "Bool", 1)},
    "Ember Heavy Mace": {"Starter": ("Starter", "Bool", 1)},
    "Ember Great Axe": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Quarterstaff": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Longsword": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Shortsword": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Scimitar": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Rapier": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Kama": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Handwraps": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Greatsword": {"Starter": ("Starter", "Bool", 1)},
    "+2 Starter Great Axe": {"Starter": ("Starter", "Bool", 1)},
    "+1 Starter Great Axe": {"Starter": ("Starter", "Bool", 1)},
    "Axe of Famine": {"Life-Devouring": ("Life-Devouring", "Bool", 1), "Strength Sapping": ("Strength Sapping", "Bool", 1)},
    "Legendary Chimera's Fang": {"Legendary Chimera's Ferocity": ("Legendary Chimera's Ferocity", "Bool", 1)},
    "Epic Chimera's Fang": {"Greater Chimera's Ferocity": ("Greater Chimera's Ferocity", "Bool", 1)},
    "Chimera's Fang": {"Maiming 2": ("Maiming", "Bool", 1), "Dragonshard Focus: Sentinel": ("Dragonshard Focus: Sentinel", "Bool", 1)},
    "Epic Spinal Tap": {"Greater Puncturing": ("Greater Puncturing", "Bool", 1), "Greater Wounding": ("Greater Wounding", "Bool", 1)},
    "Spinal Tap": {"Puncturing": ("Puncturing", "Bool", 1)},
    "Windlasher (level 24)": {"Weapon Focus: Falchion": ("Weapon Focus: Falchion", "Bool", 1)},
    "Windlasher (level 23)": {"Weapon Focus: Falchion": ("Weapon Focus: Falchion", "Bool", 1)},
    "Windlasher (level 14)": {"Weapon Focus: Falchion": ("Weapon Focus: Falchion", "Bool", 1)},
    "Windlasher (level 13)": {"Weapon Focus: Falchion": ("Weapon Focus: Falchion", "Bool", 1)},
    "Windlasher (level 12)": {"Weapon Focus: Falchion": ("Weapon Focus: Falchion", "Bool", 1)},
    "Windlasher (level 25)": {"Wailing": ("Wailing", "Bool", 1), "Weapon Focus: Falchion": ("Weapon Focus: Falchion", "Bool", 1)},
    "Tail of Suulomades": {"Harnessed Lightning": ("Harnessed Lightning", "Bool", 1), "Aligned": ("Aligned", "Bool", 1)},
    "Omen, Herald of the Fall": {"Wrath of the Zealot": ("Wrath of the Zealot", "Bool", 1), "Favored Weapon": ("Favored Weapon", "Bool", 1)},
    "Vampiric Cleaver": {"Vampirism 1": ("Vampirism", "Bool", 1)},
    "Nightblade": {"Byeshk": ("Byeshk", "Bool", 1)},
    "Legendary Maiming Cleaver": {"Maiming 6": ("Maiming", "Bool", 1)},
    "Forgeblade": {"True Law": ("True Law", "Bool", 1)},
    "Hunter's Slayer (level 26)": {"Greater Bane of the Unnatural": ("Greater Bane of the Unnatural", "Bool", 1)},
    "Hunter's Slayer (level 25)": {"Greater Bane of the Unnatural": ("Greater Bane of the Unnatural", "Bool", 1)},
    "Hunter's Slayer (level 24)": {"Bane of the Unnatural": ("Bane of the Unnatural", "Bool", 1)},
    "Retribution": {"True Law": ("True Law", "Bool", 1)},
    "The Deep Father's Fang": {"Legendary Ash": ("Legendary Ash", "Bool", 1)},
    "Risk": {"Vicious": ("Vicious", "Bool", 1)},
    "Fell Shiv (level 27)": {"Greater Vorpal": ("Greater Vorpal", "Bool", 1)},
    "Fell Shiv (level 26)": {"Greater Vorpal": ("Greater Vorpal", "Bool", 1)},
    "Fell Shiv (level 25)": {"Greater Vorpal": ("Greater Vorpal", "Bool", 1)},
    "Fell Shiv (level 16)": {"Improved Vorpal": ("Improved Vorpal", "Bool", 1)},
    "Fell Shiv (level 15)": {"Improved Vorpal": ("Improved Vorpal", "Bool", 1)},
    "Fell Shiv (level 14)": {"Improved Vorpal": ("Improved Vorpal", "Bool", 1)},
    "Whisperdoom's Fang": {"Enfeebling": ("Enfeebling", "Bool", 1)},
    "Grievous Blade": {"Puncturing": ("Puncturing", "Bool", 1)},
    "Epic Cursed Shard": {"Weakening 2": ("Weakening", "Bool", 1)},
    "Cursed Shard": {"Weakening 1": ("Weakening", "Bool", 1)},
    "Epic Assassin's Kiss": {"Greater Dispelling": ("Greater Dispelling", "Bool", 1)},
    "Assassin's Kiss": {"Greater Dispelling": ("Greater Dispelling", "Bool", 1)},
    "Legendary Ancient Vulkoorim Dagger": {"Giant Slayer": ("Giant Slayer", "Bool", 1)},
    "Epic Ancient Vulkoorim Dagger": {"Giant Slayer": ("Giant Slayer", "Bool", 1)},
    "Ancient Vulkoorim Dagger": {"Giant Slayer": ("Giant Slayer", "Bool", 1)},
    "Nightshard": {"Byeshk": ("Byeshk", "Bool", 1)},
    "Finality, the Fall of the Sun": {"Legendary Negation": ("Legendary Negation", "Bool", 1)},
    "Sword of Pain": {"Acid Touch": ("Acid Touch", "Bool", 1)},
    "Tiefling Assassin's Blade": {"Poison": ("Poison", "Bool", 1)},
    "The Willbreaker": {"Shattermantle": ("Shattermantle", "Bool", 1)},
    "Legendary Envenomed Blade": {"Enervation": ("Enervation", "Bool", 1)},
    "Envenomed Blade": {"Deadly Spider Venom": ("Deadly Spider Venom", "Bool", 1)},
    "Epic Sting": {"Large Scorpion Poison": ("Large Scorpion Poison", "Bool", 1)},
    "Sting": {"Large Scorpion Poison": ("Large Scorpion Poison", "Bool", 1)},
    "Legendary Mirage": {"Legendary Cursespewing": ("Legendary Cursespewing", "Bool", 1)},
    "Fang of Siberys": {"Peals of Thunder": ("Peals of Thunder", "Bool", 1)},
    "Epic Leopard's Chill": {"Epic Freezing Ice": ("Epic Freezing Ice", "Bool", 1)},
    "Turbulent Epee": {"Treason": ("Treason", "Bool", 1)},
    "Tyrzza's Bane": {"True Law": ("True Law", "Bool", 1)},
    "Vivace, the Dreamcarver": {"Sonic Intensity +20%": ("Sonic Intensity", "Enhancement", "20")},
    "Savaran's Tooth": {"Dragon's Edge 3": ("Dragon's Edge", "Enhancement", "3")},
    "Legendary Savaran's Tooth": {"Dragon's Edge 7": ("Dragon's Edge", "Enhancement", "7")},
    "Bloody Bite": {"Proficiency: Rapier": ("Proficiency: Rapier", "Bool", 1)},
    "Axe of Savaran": {"Dragon's Edge 3": ("Dragon's Edge", "Enhancement", "3")},
    "Legendary Axe of Savaran": {"Dragon's Edge 7": ("Dragon's Edge", "Enhancement", "7")},
    "Wing of Tailara": {"Dragon's Edge 3": ("Dragon's Edge", "Enhancement", "3")},
    "Legendary Wing of Tailara": {"Dragon's Edge 7": ("Dragon's Edge", "Enhancement", "7")},
    "Untold, Crack in the Sky": {
        "Greater Electric Storm": ("Greater Electric Storm", "Bool", 1),
        "Electrifying 6": ("Electrifying", "Bool", 1),
    },
    "Drysvayla's Axe": {"Dragon's Edge 3": ("Dragon's Edge", "Enhancement", "3")},
    "Legendary Drysvayla's Axe": {"Dragon's Edge 7": ("Dragon's Edge", "Enhancement", "7")},
    "Epic Riftmaker": {
        "Bloodletter VII": ("Bloodletter", "Bool", 1),
        "Melee Power +6": ("Melee Power", "Enhancement", "6"),
    },
    "Calamity, a Brush with Death": {"Crippling Flames": ("Crippling Flames", "Bool", 1)},
    "Duergarcraft Khopesh": {"Banishing 45": ("Banishing", "Bool", 1)},
    "Ironwood Khopesh (level 25)": {"Cosmic": ("Cosmic", "Bool", 1)},
    "Tchurvul's Kukri": {
        "Curse of Repulsiveness": ("Curse of Repulsiveness", "Bool", 1),
        "Tchurvul's Touch": ("Tchurvul's Touch", "Bool", 1),
    },
    "Legendary Midnight Greetings": {"Utter Disintegration": ("Utter Disintegration", "Bool", 1)},
    "The Legendary Dumpster Fire": {"Shield +13": ("Armor Class", "Shield", "13")},
    "The Legendary Willbreaker": {"Improved Shattermantle": ("Improved Shattermantle", "Bool", 1)},
    "The Repulsor Boots": {"Enhanced Jet Propulsion": ("Jet Propulsion", "Bool", 1)},
    "The Masque": {"Howl of Terror": ("Howl of Terror clicky", "Bool", 1)},
    "The Mistfallen": {"Illusory Death 1": ("Illusory Death", None, "1"),
        "Efficient Metamagic - Empower II": ("Efficient Metamagic - Empower", "Enhancement", "2")},
    "The Magic Conch": {"Horn of Thunder": ("Horn of Thunder clicky", "Bool", 1)},
    "The Legendary Magic Conch": {"Horn of Thunder": ("Horn of Thunder clicky", "Bool", 1)},
    "The Legendary Mistfallen": {"Illusory Death 3": ("Illusory Death", None, "3"),
        "Efficient Metamagic - Empower II": ("Efficient Metamagic - Empower", "Enhancement", "2")},
    "The Legendary Iron Tabernacle": {"Sunburst 117": ("Sunburst", None, "117")},
    "The Iron Tabernacle": {"Sunburst 45": ("Sunburst", None, "45")},
    "The Labrythine Edge": {"Keen": ("Keen", "Bool", 1), "Identity Crisis": ("Identity Crisis", "Bool", 1)},
    "Legendary Planar Spike": {"Maiming 6": ("Maiming", "Bool", 1)},
    "Epic Midnight Greetings": {"Clever Strike": ("Clever Strike", "Bool", 1)},
    "Savior, the Breaker of Chains": {"Memory of Chains Broken": ("Memory of Chains Broken", "Bool", 1)},
    "Grix's Gouger": {"Electric Vulnerability": ("Electric Vulnerability", "Bool", 1)},
    "Epic Crisis Claw": {"Maiming 6": ("Maiming", "Bool", 1)},
    "Legendary Maiming Rocksplitter": {"Maiming 6": ("Maiming", "Bool", 1)},
    "Vampiric Rocksplitter": {"Vampirism 1": ("Vampirism", "Bool", 1)},
    "Lightning Coil": {
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Static Attraction": ("Static Attraction", "Bool", 1),
    },
    "Mori's Focus": {
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Soul Tear": ("Soul Tear", "Bool", 1),
    },
    "The Butcher's Tongue": {"Legendary Vacuum": ("Legendary Vacuum", "Bool", 1)},
    "Hellstroke Heavy Mace": {"Maiming 6": ("Maiming", "Bool", 1)},
    "Legendary Beacon of Night": {"Sovereign Disruption": ("Sovereign Disruption", "Bool", 1)},
    "Phosphor": {"Sun Burst": ("Sun Burst", "Bool", 1)},
    "Mace of Smiting": {"Smiting": ("Smiting", "Bool", 1)},
    "Mace of the Wraith": {"Force": ("Force", "Bool", 1)},
    "The Butcher's Teeth": {"Legendary Vacuum": ("Legendary Vacuum", "Bool", 1)},
    "Shrieking Star": {"Roaring": ("Roaring", "Bool", 1)},
    "Suncrusher": {"Smiting": ("Smiting", "Bool", 1)},
    "The Butcher's Mouth": {"Legendary Vacuum": ("Legendary Vacuum", "Bool", 1)},
    "Epic Morningstar of the Heretic": {"Improved Quelling Strikes": ("Improved Quelling Strikes", "Bool", 1), "Unholy Blight": ("Unholy Blight clicky", "Bool", 1)},
    "Lamplighter": {
        "Flaming Blast 6": ("Flaming Blast", "Bool", 1),
        "Lights Out": ("Lights Out", "Bool", 1),
    },
    "Legendary Suncrusher": {"Sovereign Smiting": ("Sovereign Smiting", "Bool", 1)},
    "The Wicked Pull": {
        "Sirocco +50": ("Sirocco", "Bool", 1),
        "Proficiency: Greatclub": ("Proficiency: Greatclub", "Bool", 1),
    },
    "Legendary The Wicked Pull": {
        "Sirocco +122": ("Sirocco", "Bool", 1),
        "Proficiency: Greatclub": ("Proficiency: Greatclub", "Bool", 1),
    },
    "Dampened Greatclub of the Scrag": {
        "True Chaos": ("True Chaos", "Bool", 1),
        "Regeneration": ("Regeneration", "Bool", 1),
    },
    "Hammer of the Leaden Clouds (level 13)": {
        "+5 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+5"),
        "Sonic Lore V": LEADEN_CLOUDS_GRANTS["Sonic Lore V"],
        "Thundering": LEADEN_CLOUDS_GRANTS["Thundering"],
    },
    "Hammer of the Leaden Clouds (level 25)": {
        "+7 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+7"),
        "Sonic Lore VI": ("Sonic Lore", "Equipment", "6"),
        "Wailing": ("Wailing", "Bool", 1),
    },
    "The Banhammer": {
        "Improved Smiting": ("Improved Smiting", "Bool", 1),
        "Anchoring": ("Anchoring", "Bool", 1),
    },
    "Ratkiller (legacy) (level 12)": {"Stunning +6": ("Stunning", "Enhancement", "6")},
    "Ratkiller (legacy) (level 16)": {"Stunning +8": ("Stunning", "Enhancement", "8")},
    "Epic Ratkiller (legacy) (level 20)": {"Stunning +8": ("Stunning", "Enhancement", "8")},
    "Epic Ratkiller (legacy) (level 24)": {"Stunning +12": ("Stunning", "Enhancement", "12")},
    "Ratkiller (legacy) (level 4)": {
        "+1 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+1"),
        "Stunning +2": ("Stunning", "Enhancement", "2"),
        "Lesser Animal Bane": ("Lesser Animal Bane", "Bool", 1),
    },
    "Ratkiller (legacy) (level 8)": {
        "+2 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+2"),
        "Stunning +4": ("Stunning", "Enhancement", "4"),
        "Animal Bane": ("Animal Bane", "Bool", 1),
    },
    "Legendary Hammer of Life": {
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
    },
    "Giant's Fist (level 26)": {"Impact": ("Impact", "Bool", 1)},
    "Giant's Fist (level 27)": {"Impact": ("Impact", "Bool", 1)},
    "Giant's Fist (level 28)": {"Impact": ("Impact", "Bool", 1)},
    "Tira's Splendor": {
        "Tira's Splendor": ("Tira's Splendor", "Bool", 1),
        "Embodiment of Law": ("Embodiment of Law", "Bool", 1),
    },
    "Toven's Hammer": {"Lightning Strike Weapons": ("Lightning Strike Weapons", "Bool", 1)},
    "The Unspeakable Maw": {
        "Rune Arm Charge Rate +30%": ("Rune Arm Charge Rate", "Enhancement", "30"),
        "Legendary Ash": ("Legendary Ash", "Bool", 1),
    },
    "Glorious Obscenity": {
        "Mind Turbulence": ("Mind Turbulence", "Bool", 1),
        "Taint of Chaos": ("Taint of Chaos", "Bool", 1),
    },
    "Knives Eternal": {
        "Spike Guard": ("Spike Guard", "Bool", 1),
        "Spiked": ("Spiked", "Bool", 1),
    },
    "Legendary Lucid Dreams": {
        "Sovereign Nightmares": ("Sovereign Nightmares", "Bool", 1),
        "Mind Drain": ("Mind Drain", "Bool", 1),
    },
    "Animus": {
        "Banishing Weapons": ("Banishing Weapons", "Bool", 1),
        "Taint of Evil": ("Taint of Evil", "Bool", 1),
    },
    "Chimera's Breath": {
        "Proficiency: Bastard Sword": ("Proficiency: Bastard Sword", "Bool", 1),
        "Diehard": ("Diehard", "Bool", 1),
    },
    "Machination of Madness": {
        "Taint of Chaos": ("Taint of Chaos", "Bool", 1),
        "Rune Arm Charge Rate +30%": ("Rune Arm Charge Rate", "Enhancement", "30"),
    },
    "Legendary Envenomed Craft": {
        "Acid Intensity +24%": ("Acid Intensity", "Enhancement", "24"),
        "Insightful Spell Lore V": ("Spell Lore", "Insight", "5"),
        "Insightful Rune Arm Focus +6": ("Rune Arm Focus", "Insight", "6"),
    },
    "Celestia, Brightest Star of Day": {
        "Radiance": ("Radiance (enchantment)", "Bool", 1),
        "Fiery Detonation": ("Fiery Detonation", "Bool", 1),
        "Attuned to Heroism": ("Attuned to Heroism", "Bool", 1),
    },
    "Nova, the Wild Star": {
        "Legendary Steam": ("Legendary Steam", "Bool", 1),
        "Returning": ("Returning", "Bool", 1),
    },
    "Waste, the Weak's End": {
        "Grip of Venom": ("Grip of Venom", "Bool", 1),
        "Venomscale": ("Venomscale", "Bool", 1),
        "Legendary Paralysis": ("Legendary Paralysis", "Bool", 1),
    },
    "Staff of the Summer Solstice": {
        "Titania's Warmth": ("Titania's Warmth", "Bool", 1),
        "Purifying Flame Lore +22%": ("Purifying Flame Lore", "Equipment", "22"),
        "Summer's Impertenence": ("Summer's Impertenence", "Bool", 1),
    },
    "Staff of the Winter Solstice": {
        "Shielded by Moonlight": ("Shielded by Moonlight", "Bool", 1),
        "Winter's Impertenence": ("Winter's Impertenence", "Bool", 1),
    },
    "The Mad Lute": {
        "Thunderclap": ("Thunderclap", "Bool", 1),
        "Sonic Lore V": ("Sonic Lore", "Equipment", "5"),
        "Proficiency: Greatclub": ("Proficiency: Greatclub", "Bool", 1),
    },
    "Dagan's Mallet": {
        "Knee Cracker": ("Knee Cracker", "Bool", 1),
        "Thunderbane": ("Thunderbane", "Bool", 1),
        "Forged Lightning": ("Forged Lightning", "Bool", 1),
    },
    "The Fetid Prince's Fury": {
        "Legendary Slime": ("Legendary Slime", "Bool", 1),
        "Revel in Blood (Bludgeoning)": ("Revel in Blood (Bludgeoning)", "Bool", 1),
        "Blunt Trauma": ("Blunt Trauma", "Bool", 1),
        "Disintegrate 7": ("Disintegrate", "Bool", 1),
    },
    "Dwarven Thrower": {
        "Extra damage vs Giants": ("Extra damage vs Giants", "Bool", 1),
        "Returning": ("Returning", "Bool", 1),
        "Extra damage vs non-Giants": ("Extra damage vs non-Giants", "Bool", 1),
    },
    "Nature's Vengeance": {
        "Sun Burst": ("Sun Burst", "Bool", 1),
        "Greater Stability": ("Greater Stability", "Bool", 1),
        "Densewood": ("Densewood", "Bool", 1),
    },
    "Elfcrafted Robe": {"Evocation Focus +1": ("Evocation Focus", "Equipment", "1")},
    "Yeenoghu's Reign": {
        "Enhanced Bloodrage": ("Bloodrage", "Bool", 1),
        "Ram's Might": ("Ram's Might", "Bool", 1),
    },
    "Driftwood": {
        "Insightful Impulse +74": ("Force Spell Power", "Insight", "74"),
        "Quality Impulse +36": ("Force Spell Power", "Quality", "36"),
        "Natural Armor +13": ("Armor Class", "Natural", "13"),
        "Corrosive Salt Guard": ("Corrosive Salt Guard", "Bool", 1),
    },
    "Legendary Toven's Hammer": {
        "Insightful Intelligence +6": ("Intelligence", "Insight", "6"),
        "Transform Kinetic Energy": ("Transform Kinetic Energy", "Bool", 1),
        "Rune Arm Charge Rate +30%": ("Rune Arm Charge Rate", "Enhancement", "30"),
        "Sovereign Lightning Strike": ("Sovereign Lightning Strike", "Bool", 1),
    },
    "The Hunter's Darkblade": {
        "+15 Enhancement Bonus": ("Enhancement Bonus (Weapon)", "Enhancement", "+15"),
        "Keen": ("Keen", "Bool", 1),
        "Unholy Burst 6": ("Unholy Burst", "Bool", 1),
        "Insightful Nullification +74": ("Negative Spell Power", "Insight", "74"),
        "Quality Nullification +36": ("Negative Spell Power", "Quality", "36"),
    },
}


FORGES_FLAME_VARIANTS = {
    "Forge's Flame": ("12", "II", "2", "2"),
    "Legendary Forge's Flame": ("24", "V", "5", "6"),
}
RESPLENDENCE_RADIANCE = {"Resplendence": "90", "Epic Resplendence": "150"}


WAVE_STAFF_GRANTS = {
    "Echo of Wave": {
        "Cerulean Wave": ("Cerulean Wave", "Bool", 1),
        "Frozen Storm Lore +11%": ("Frozen Storm Lore", "Equipment", "11"),
    },
    "Legendary Echo of Wave": {"Legendary Cerulean Wave": ("Legendary Cerulean Wave", "Bool", 1)},
    "Reflection of Wave": {
        "Paragon Cerulean Wave": ("Paragon Cerulean Wave", "Bool", 1),
        "Greater Water Elemental Form": ("Greater Water Elemental Form", "Bool", 1),
    },
}


SACRED_TURNING_OCCURRENCES = {
    'Chainmail Coif': (628931, 2, 6),
    'Epic Chainmail Coif': (629923, 2, 9),
    'Legendary Chainmail Coif': (631924, 2, 13),
    "Alaric's Grim Gauntlets": (628179, 4, 14),
    'Epic Pillar of Light': (630275, 6, 11),
    "Glory's Guard": (631131, 2, 1),
    'Hallowed Gauntlets': (631348, 1, 10),
    'Tattered Scrolls of the Broken One': (681153, 1, 13),
    "Storna's Pendant": (685535, 0, 3),
    "Legendary Storna's Pendant": (685433, 0, 14),
    'Band of the Holy Way': (628424, 1, 7),
    'Legendary Band of the Holy Way': (631799, 1, 14),
    'Epic Sacred Helm': (630352, 3, 9),
    'Legendary Sacred Helm': (632809, 2, 13),
    'The Dark Six-Fingered Glove': (682160, 3, 9),
    'Legendary The Dark Six-Fingered Glove': (682161, 3, 14),
}


# Separate the retained structural identity from the newly observed effect revision.
UPDATED_EFFECT_REVISIONS = {
    "Legendary Cloak of Night (level 32)": (722700, 738692),
    "Legendary Cloak of Night (level 36)": (722707, 738693),
    "Incandescent Band": (631535, 729286),
    "Curative Cloak": (629269, 738706),
    "Cloak of Faith": (629013, 738705),
    "Brass Beaver": (628752, 731227),
    "Legendary Madness of the Demon Lords": (700230, 730992),
    "Circle of Malevolence": (684821, 731239),
    "Ring of Master Artifice (level 3)": (650157, 731224),
    "Epic Marshreed Cloak": (630218, 738714),
    "Epic Ring of Baphomet": (630322, 731236),
    "Epic Diabolist's Robe": (689632, 731632),
    "Epic Scorched Bracers": (630384, 726887),
    "Circle of Hatred": (628985, 731234),
    "Yogg-Ratha Plate": (708369, 740096),
    "Vile Blasphemy": (635720, 739969),
    "Tourney Armor": (635576, 740931),
    "Thorn Blade (level 30)": (707100, 739681),
    "Thorn Blade (level 20)": (707098, 739686),
    "Thorn Blade (level 25)": (707099, 739687),
    "Thorn Blade (level 10)": (707096, 739684),
    "Thorn Blade (level 15)": (707097, 739685),
    "Sinister Handaxe": (724198, 724198),
    "Signet of Caustic Persuasion": (634755, 731233),
    "Scepter of the Fleshweaver": (689645, 731240),
    "Ruby Encrusted Gauntlets": (634396, 738683),
    "Ring of the High Priest": (634296, 731235),
    "Ring of Baphomet": (712586, 731232),
    "Ring of Balance": (731230, 731230),
    "Purging the Pantheon": (634068, 731216),
    "Legendary Sinister Handaxe": (671299, 724199),
    "Legendary Drow Captain's Mask": (710276, 730994),
    "Legendary Bracers of the Spider Queen": (707260, 723038),
    "Legendary Book of Spirits": (730987, 730987),
    "Keeper of the Crimson Covenant": (722376, 730464),
    "Docent of Shadow (level 12)": (722710, 730310),
    "Crystallized Eternity (level 36)": (722723, 729856),
    "Crystallized Eternity (level 32)": (722722, 729857),
    "Crystallized Eternity (level 28)": (722721, 729858),
    "Crystallized Eternity (level 24)": (722720, 729859),
    "Crystallized Eternity (level 20)": (722719, 729860),
    "Crystallized Eternity (level 16)": (722718, 729861),
    "Crystallized Eternity (level 12)": (722717, 729862),
    "Crystallized Eternity (level 8)": (722716, 729863),
    "Crystallized Eternity (level 4)": (722715, 729864),
    "Dream Cloak": (690603, 738707),
    "Bard's Cloak": (628428, 738703),
    "Legendary Null Blade": (719379, 739958),
    "Legendary Lantern of the Abyss": (699721, 730895),
    "Brine Shaman's Staff": (628794, 730801),
    "Esper, the Shadowblade": (686434, 739187),
    "Legendary Twisted Missile": (668213, 724194),
    "Drow Captain's Mask": (702010, 730995),
    "Epic Cloak of Night (level 24)": (722702, 738690),
    "Epic Cloak of Night (level 28)": (722701, 738691),
    "Epic Cape of the Roc": (629897, 738709),
    "Epic Smuggler's Gear": (630449, 731010),
    "Epic Diabolist's Docent": (689650, 731631),
    "Infested Chainmail": (708325, 731014),
    "Cloak of Night (level 16)": (722706, 738685),
    "Epic Cloak of Night (level 20)": (722703, 738687),
    "Epic Infested Chainmail": (708305, 731015),
    "Epic Infested Scalemail": (664358, 731016),
}


# Direct item transcriptions in #1192, with ordinal independently retained by
# the existing passive-item or Clubs projector. Definition revision 682740
# specifies the strongest item reduction per feat and supplies no bonus type.
_MAXIMIZE = {
    "Disordered Vision": (629543, 15, "Goggles", "Eye items", None, 0, "II", "2", "4"),
    "Blood-Red Lenses": (645735, 15, "Goggles", "Eye items", None, 0, "II", "2", "4"),
    "Arcane Shard": (628289, 10, "Weapon", "Quarterstaffs", None, 2, "II", "2", "4"),
    "Plume of Adherence": (633996, 15, "Helm", "Head items", None, 0, "I", "1", "2"),
    "Legendary Defiled Reliquary Blessed Sceptre": (632055, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Defiled Reliquary Gleaming Sceptre": (629398, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Kinetic Sceptre": (629410, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Mending Sceptre": (629420, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Shocking Sceptre": (629427, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Legendary Defiled Reliquary Kinetic Sceptre": (632078, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Legendary Defiled Reliquary Mending Sceptre": (632087, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Legendary Defiled Reliquary Shocking Sceptre": (632094, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Defiled Reliquary Blessed Sceptre": (629387, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Booming Sceptre": (629388, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Burning Sceptre": (629389, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Caustic Sceptre": (629390, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Deathly Sceptre": (629394, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Defiled Reliquary Freezing Sceptre": (629397, 18, "Weapon", "Clubs", 671051, 4, "I", "1", "2"),
    "Legendary Defiled Reliquary Booming Sceptre": (632056, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Legendary Defiled Reliquary Burning Sceptre": (632057, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Legendary Defiled Reliquary Caustic Sceptre": (632058, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Legendary Defiled Reliquary Deathly Sceptre": (632062, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Legendary Defiled Reliquary Freezing Sceptre": (632065, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
    "Legendary Defiled Reliquary Gleaming Sceptre": (632066, 32, "Weapon", "Clubs", 671051, 4, "II", "2", "4"),
}


def _maximize_rank(row, correction):
    name = row["name"]
    revision, ml, slot, kind, category, ordinal, roman, rank, discount = _MAXIMIZE[name]
    stat = "Efficient Metamagic - Maximize"
    label = f"{stat} {roman}"
    path = "/page/Item:" + name.replace(" ", "_")
    if ((row["revision"], row["ml"], row["slot"], row["type"], row["url"],
         row.get("category_revision"), row["definition_revision"], row["discount_sp"])
            != (revision, ml, slot, kind, path, category, 682740, int(discount))
            or row["positions"] != [[ordinal, 0]] or row["prefix"][ordinal:ordinal + 1] != [label]
            or row["prefix"].count(label) != 1
            or (correction.get("wiki_url"), correction.get("verified"), correction.get("tooltip"))
            != ("https://ddowiki.com" + path, f"2026-12-03, item revision {revision}, ML {ml}; #1192",
                f"Maximize {roman} ({discount} SP reduction)")
            or (correction.get("name"), correction.get("type"), correction.get("from"), correction.get("to"))
            != (stat, "Enhancement", rank, discount)):
        raise ValueError(f"{name}: changed Maximize placement or rank correction")
    # Reconstruct the engine input; value_corrections applies the SP discount later.
    return dict(name=stat, type=correction["type"], value=rank)


# Variant item pages print four tier-II effects. The separate Wiki rule owns
# magnitude and same-feat stacking; it does not name an Enhancement bonus.
_STAFF_RANK_II = tuple(f"Efficient Metamagic - {feat} II" for feat in
                       ("Maximize", "Empower", "Enlarge", "Extend"))
_STAFF_RULE = {
    "revision": 741329, "url": "https://ddowiki.com/page/Efficient_Metamagic", "rank": 2,
    "scope": "additional cost of the respective feat",
    "stacking": "highest like item effect; stacks with corresponding caster enhancement",
    "stated_bonus_type": None,
    "discount_sp": {"Maximize": 4, "Empower": 2, "Enlarge": 2, "Extend": 2},
}
_STAFF_METAMAGIC = {
    "Epic Staff of Arcane Power": (689889, 20, 4, 1, [[3, 0], [9, 5]]),
    "Legendary Staff of Arcane Power": (720050, 30, 5, 2, [[0, 0], [4, 1]]),
}

_NOXIOUS_ENLARGE_RULE = {"revision": 741329, "stated_bonus_type": None}
_NOXIOUS_ENLARGE = {
    "Noxious Embers": (633792, 13, 2, "1"),
    "Epic Noxious Embers": (684823, 26, 1, "2"),
}


def restore(item, row, metadata):
    item = restore_acd(item, "armor", armor_row=row)
    tail = list(item["affixes"])
    identity_revision = metadata.get("revid")
    effect_revision = identity_revision
    if item["name"] in UPDATED_EFFECT_REVISIONS:
        expected_identity, effect_revision = UPDATED_EFFECT_REVISIONS[item["name"]]
        if identity_revision != expected_identity or not row or row.get("identity_revision") != expected_identity:
            raise ValueError(f"{item['name']}: changed structural revision")
    if (not row or row["revision"] != effect_revision
            or any(key in item and row[key] != item[key] for key in ("name", "url", "ml", "slot", "type"))
            or any(row[key] != metadata.get(key) for key in ("ml", "slot", "type"))
            or signature(row, tail, item.get("affix_carrier_source")) != item.get("armor_effect_source")):
        raise ValueError(f"{item['name']}: changed armor effect receipt or residual")
    # Pin r708314, both alternatives, exact hover, adjacent owners and empty tail.
    if item["name"] == "Marilith Chain" and item["armor_effect_source"] != (
            "2b421958146b08328ae2d441e5919984b687576ea3041348cbebc005c281cfd7"):
        raise ValueError("Marilith Chain: changed compound DR receipt or ownership")
    if row["name"] == "Epic Golden Guile":
        label = "Improved Deception +17"
        # #911 comment 8099176908. Preserve the space before the adjacent
        # bug note and check both rendered fields separately from the summary.
        direct = dict(
            source_revision_url="https://ddowiki.com/index.php?title=Item:Epic_Golden_Guile&oldid=630146",
            printed_index=3, printed=label,
            tooltip=("Improved Deception: This item makes your weapons hard to focus upon and thus provides "
                     "a +17 enhancement bonus to Bluff checks. In addition, while using this item your weapons "
                     "have a chance to envelop the target in darkness, making them vulnerable to sneak attacks "
                     "for a short time."),
            adjacent_bug=" (Bug: Provides +5 to bluff, not +17)",
        )
        typed = _records(SHARD, SHARD.stat().st_mtime_ns).get(row["name"])
        if (tail or item.get("affix_carrier_source") is not None
                or (row["revision"], row["url"], row["ml"], row["slot"], row["type"]) !=
                (630146, "/page/Item:Epic_Golden_Guile", 20, "Necklace", "Neck items")
                or row["prefix"] != ["Ghostly", "Bluff +17", "Diplomacy +17", label,
                                     "Exceptional Alluring Skills +8", "Yellow Augment Slot"]
                or row["positions"] != [[i, i] for i in range(5)]
                or row.get("improved_deception_receipt") != direct
                or row["tooltips"].get(label) !=
                "Printed +17 Enhancement Bluff and chance of darkness briefly making target vulnerable "
                "to sneak attacks. Bug note: actual Bluff bonus +5."
                or typed != {"revid": 630146, "unread": ["<qualified>"], "affixes": [
                    ["Ghostly", "Bool", 1], ["Bluff", "Competence", 17],
                    ["Diplomacy", "Competence", 17], ["Alluring Skills Bonus", "Exceptional", 8]]}):
            raise ValueError("Epic Golden Guile: changed qualified bonus or ownership")
    if row["name"] == "Epic Quiver of Alacrity":
        label = "Insightful Sneak Attack Bonus +4"
        if (tail or item.get("affix_carrier_source") is not None
                or (row["revision"], row["url"], row["ml"], row["slot"], row["type"]) !=
                (717902, "/page/Item:Epic_Quiver_of_Alacrity", 20, "Quiver", "Quiver items")
                or row["prefix"] != ["Concentration -50", "Speed XV", "Stealth Strike", label, "Doubleshot +8%"]
                or row["positions"] != [[0, 0], [2, 1], [3, 2]]
                or row["tooltips"].get(label) !=
                "+4 Insight attack and +6 Insight damage on any qualifying sneak attack, including non-Rogues."):
            raise ValueError("Epic Quiver of Alacrity: changed qualifying bonus receipt or ownership")
    # The retained individual-page harvest gives a typed presence, not a
    # printed ordinal. Keep the residual Guard and the separate ML12 Deathblock.
    dusk = {"Cloak of Night (level 8)": (8, 722704),
            "Cloak of Night (level 12)": (12, 722705)}.get(row["name"])
    if dusk:
        ml, revision = dusk
        title = row["name"].replace(" ", "_")
        receipt = _records(SHARD, SHARD.stat().st_mtime_ns).get(row["name"])
        if ((row["revision"], row["ml"], row["url"], row["slot"], row["type"]) !=
                (revision, ml, "/page/Item:" + title, "Cloak", "Back items")
                or row.get("source_revision_url") != f"https://ddowiki.com/index.php?title=Item:{title}&oldid={revision}"
                or row.get("prefix") != [] or row.get("positions") != []
                or (row.get("typed_index"), row.get("raw_index")) != (0, 1)
                or item.get("affix_carrier_source") is not None
                or tail != [dict(name="Invisibility Guard", type="Bool", value=1)]
                or receipt != {"revid": revision, "affixes": [["Dusk", "Bool", 1]]}
                or type(receipt["affixes"][0][2]) is not int):
            raise ValueError(f"{row['name']}: changed Dusk receipt or ownership")
        stat, bonus, value = receipt["affixes"][0]
        return [*tail, dict(name=stat, type=bonus, value=value)]
    if row["name"] in REFLECTING_SHIELDS:
        name = row["name"]
        rev, level, _ = REFLECTING_SHIELDS[name]
        legendary = name == "Legendary Shield of Reflecting"
        title = "Item:" + name.replace(" ", "_")
        expected = dict(position=3, printed="Absorb Petrification - 5 Charges (Recharged/Day:  5)",
                        scope="Absorbs most petrification spells targeting the wielder.",
                        charges=5, recharge_per_day=5, activation=None)
        carrier = "partial:category:item:passive:8c63b7aa51190568ef24394c273f90c9ac1f92e51c1840c287a613b744b874f2"
        if legendary:
            carrier = "partial:category:item:passive:28a24c957ac0cb0338f503685de74457bac29907f3250a3736c8dadb691a5b25"
            expected.update(
                printed="Absorb Petrification – 5 Charges (Recharged/Day: 5)",
                tooltip=("This effect absorbs most petrification spells. Only a few such spells can be absorbed "
                         "before the item ceases to function and must have time to dissipate the absorbed energy."))
            if row.get("rule_revision_url") != "https://ddowiki.com/index.php?title=Absorb_Petrification&oldid=612627":
                raise ValueError(f"{name}: changed absorption rule")
        if (tail or row.get("prefix") != [] or (row["revision"], row["url"], row["ml"], row["slot"], row["type"]) !=
                (rev, "/page/" + title, level, "Offhand", "Large shields")
                or row.get("source_revision_url") != f"https://ddowiki.com/index.php?title={title}&oldid={rev}"
                or row.get("positions") != [[3, 0]] or row.get("absorb_receipt") != expected
                or item.get("affix_carrier_source") != carrier):
            raise ValueError(f"{name}: changed absorption receipt or owner")
        # Preserve the intermediate label expected by correct_reflecting_absorption.
        return [dict(name="Absorb Petrification clicky", type="Bool", value=1)]
    # #911 comment 8200369368. The six current lines corroborate the earlier
    # Dodge owner. Only the final line supplies a new grant. Pin the complete
    # receipt (including both exact hovers), empty residual and carrier.
    cloak = {
        "Legendary Cloak of Night (level 32)": (
            32, 14, 745757, "54872e443339a80fdbbaae928bb49ea34b10dcf8d450ddc832076f7430760d1f"),
        "Legendary Cloak of Night (level 36)": (
            36, 15, 745758, "05cd372f1884ed53e3c7b41c494e6515d140c7f9791c2efd0a9c7d919c39faba"),
    }.get(row["name"])
    if cloak:
        ml, percent, dr_revision, digest = cloak
        title = row["name"].replace(" ", "_")
        typed = _records(SHARD, SHARD.stat().st_mtime_ns).get(row["name"])
        if (item["armor_effect_source"] != digest or tail
                or row.get("prefix") != [] or (row["url"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:" + title, ml, "Cloak", "Back items")
                or row.get("source_revision_url") != f"https://ddowiki.com/index.php?title=Item:{title}&oldid={effect_revision}"
                or row.get("grant") != dict(stat="Dodge", bonus_type="Enhancement", percent=percent)
                or typed != dict(revid=identity_revision, affixes=[["Dodge", "Enhancement", percent]])
                or row["dr_receipt"]["revision"] != dr_revision
                or row["positions"] != [[4, 0], [5, 1]]):
            raise ValueError("Legendary Cloak of Night: changed Dodge or DR receipt or owner")
        (stat, bypass, amount), = printed_grants(row["dr_receipt"]["labels"][5])
        return [dict(name="Dodge", type="Enhancement", value=str(percent)),
                dict(name=stat, type=bypass, value=amount)]
    if row["name"] == "Incandescent Band":
        if (row.get("prefix") != [] or row.get("positions") != [] or (row["url"], row["ml"], row["slot"], row["type"]) !=
                ("/page/Item:Incandescent_Band", 15, "Necklace", "Neck items")
                or row.get("redirect_url") != "https://ddowiki.com/index.php?title=Item:Incandescent_Band&oldid=729287"
                or row.get("source_item") != "Incandescent Bead"
                or row.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Incandescent_Bead&oldid=729286"
                or row.get("grant") != dict(raw_position=1, stat="Wisdom", bonus_type="Enhancement", value=6, recipient="wearer")
                or tail != [dict(name="Deathblock", type="Bool", value=1)]):
            raise ValueError("Incandescent Band: changed redirect, Wisdom receipt or residual")
        return [*tail, dict(name="Wisdom", type="Enhancement", value="6")]
    if row["name"] == "Legendary Madness of the Demon Lords":
        # The retired raw +5 differed from both the retained and the current
        # source. Source the already-correct public +16 directly, before the
        # unchanged adjacent owners. Do not reconstruct the stale raw value.
        expected = {'revision': 743644, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Legendary_Madness_of_the_Demon_Lords&oldid=743644', 'printed_ml': '35', 'printed_type': 'Great Sword / Slashing weapons', 'printed_damage': '6.40[1d10+6] + 16 Slash, Magic', 'position': 0, 'printed': '+16 Enhancement Bonus', 'tooltip': '+16 Enhancement Bonus+16 Enhancement Bonus: +16 enhancement bonus to attack and damage rolls.', 'lines': ['+16 Enhancement Bonus', 'Wild Frenzy +122', 'Revel in Blood (Slashing)', 'Unbalancing', 'Unwieldy', 'Orange\xa0Augment\xa0Slot', 'Purple\xa0Augment\xa0Slot']}
        if (tail or row["positions"] != [[0, 0], [1, 1], [3, 2]]
                or row["prefix"] != expected["lines"][:4]
                or row["tooltips"].get("+16 Enhancement Bonus") != "+16 Enhancement weapon attack and damage."
                or row.get("enhancement_source") != expected
                or (row["identity_revision"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                   (700230, 730992, 35, "Weapon", "Great Swords")):
            raise ValueError("Legendary Madness: changed direct enhancement source or ownership")
    if row["name"] == "Legendary Null Blade":
        # The item's own current r743666 enchantment and damage row confirm
        # the public +16; retain all separately reviewed adjacent owners.
        expected = {'revision': 743666, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Legendary_Null_Blade&oldid=743666', 'printed_ml': '35', 'printed_type': 'Short Sword / Slashing weapons', 'printed_damage': '6[1d10+3] + 16 Evil, Silver, Adamantine, Mithral, Cold Iron, Magic, Byeshk', 'position': 0, 'printed': '+16 Enhancement Bonus', 'tooltip': '+16 Enhancement Bonus+16 Enhancement Bonus: +16 enhancement bonus to attack and damage rolls.', 'lines': ['+16 Enhancement Bonus', 'Unholy 7', 'Revel in Blood (Slashing)', 'Murderous Edge', 'Lawful Outsider Bane 7', 'Taint of Evil', 'Orange\xa0Augment\xa0Slot', 'Purple\xa0Augment\xa0Slot']}
        if (tail or row["positions"] != [[0, 0], [1, 1], [3, 2], [4, 3], [5, 4]]
                or row["prefix"] != [line.replace("\xa0", " ") for line in expected["lines"]]
                or row["tooltips"].get("+16 Enhancement Bonus") != "+16 Enhancement to weapon attack and damage."
                or row.get("enhancement_source") != expected
                or (row["identity_revision"], row["revision"], row["ml"], row["slot"], row["type"]) !=
                   (719379, 739958, 35, "Weapon", "Short Swords")):
            raise ValueError("Legendary Null Blade: changed direct enhancement source or ownership")
    if row["name"] == "Null, the Darkness Without":
        expected = {'revision': 690666, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Null,_the_Darkness_Without&oldid=690666', 'printed_ml': '28', 'printed_type': 'Sickle / Slashing weapons', 'position': 7, 'hand': 'Off hand:', 'printed': 'Efficient Metamagic - Empower Healing II', 'tooltip': 'Efficient Metamagic - Empower Healing IIEfficient Metamagic - Empower Healing II: The additional spell point cost for using the Empower Healing Metamagic feat is reduced by 2 SP.', 'discount_sp': 2, 'stated_bonus_type': None, 'main': ['Nullification +145', 'Insightful Nullification +72', 'Void Lore +21%', 'Insightful Necromancy Focus +3'], 'off': ['Devotion +145', 'Insightful Devotion +72', 'Healing Lore +21%', 'Efficient Metamagic - Empower Healing II'], 'either': ['Spellcasting Implement +28', '+15 Enhancement Bonus'], 'sentience_note': 'This weapon changes versions depending on which hand it is equipped in. (Remember that slotting a Sentient Jewel into the item will lock it into the main hand version unless removed.)'}
        if (tail or (row["revision"], row["url"], row["ml"], row["slot"], row["type"]) !=
                (690666, "/page/Item:Null,_the_Darkness_Without", 28, "Weapon", "Sickles")
                or row["positions"] != [[i, i] for i in range(10)]
                or row["prefix"] != ["Nullification +145", "Insightful Nullification +72", "Void Lore 21%",
                                     "Insightful Necromancy Focus +3", "Devotion +145", "Insightful Devotion +72",
                                     "Healing Lore 21%", "Efficient Metamagic - Empower Healing II",
                                     "Spellcasting Implement +28", "+15 Enhancement Bonus"]
                or row.get("metamagic_source") != expected
                or row["tooltips"].get(expected["printed"]) != "Off hand: additional Empower Healing cost reduced by 2 SP."):
            raise ValueError("Null: changed exact hand-specific metamagic source or ownership")
    if row["name"] == "Palisade, the Ward of Karliath":
        expected = {'revision': 633870, 'source_revision_url': 'https://ddowiki.com/index.php?title=Item:Palisade,_the_Ward_of_Karliath&oldid=633870', 'printed_ml': '33', 'printed_type': 'Large Shield', 'position': 3, 'printed': 'Curse Absorption - 10 Charges (Recharged/Day: 10)', 'tooltip': 'Curse Absorption - 10 Charges (Recharged/Day: 10)Curse Absorption: This effect absorbs curses targeted at the wearer.', 'charges': 10, 'recharge_per_day': 10, 'activation': None, 'category': 'Curse Absorption items', 'lines': ['+15 Enhancement Bonus', 'Legendary Conditioning +15%', 'Feat: Mobility', 'Curse Absorption - 10 Charges (Recharged/Day: 10)', 'Sealed in Fire']}
        if (tail or (row["revision"], row["url"], row["ml"], row["slot"], row["type"]) !=
                (633870, "/page/Item:Palisade,_the_Ward_of_Karliath", 33, "Offhand", "Large shields")
                or row["positions"] != [[1, 0], [3, 1]]
                or row["prefix"] != ["+15 Enhancement Bonus", "Legendary Conditioning +15%",
                                     "Mobility", "Curse Absorption", "Sealed in Fire"]
                or row.get("absorption_source") != expected
                or row["tooltips"].get("Curse Absorption") != "Absorbs curses targeting the wearer. Ten charges, ten recharged per day."
                or item.get("affix_carrier_source") != "partial:category:0:0:2b81575a1aa5953b2732dbbdfb58932ec36a5139083b4cbe355aae1621941bf4"):
            raise ValueError("Palisade: changed exact curse absorption source or ownership")
    # Exact orb-host infobox fields; not the separate Orb Bonus enchantment.
    exact_orb_infobox = {
        'Increased Potential': (690650, '/page/Item:Increased_Potential', 14, '3', 'partial:item:passive:f2cb37ccfed7d9ffde0f64a7f05f078b6367c2950b485777b5d9be7654c667d0', 'wiki_socket_path:7d69fac391ae1f068f6247e3836938b0aae3756c9c0241262de47e04b2f42c61'),
        'Epic Increased Potential': (690652, '/page/Item:Epic_Increased_Potential', 28, '6', 'partial:item:passive:78cfa27443128b4bb179adc768d45509f05fe827bf48d49adb3be7bc8f238739', 'wiki_socket_path:2a49e551dacc9a97e4ed0a4553490d83bc29f6e00c09cd1cb38566ea055c149a'),
        "Death's Handiwork": (690654, '/page/Item:Death%27s_Handiwork', 15, '3', 'partial:item:passive:837b0202eb70d6c11cb14a13dee31679aaa2d4332b4466a5ef0dac047b4bdeae', 'wiki_socket_path:2110a7b131903b972c5ade2ed3cbed9e82d78f8ffaf7da323de1accec4eeb949'),
        "Legendary Death's Handiwork": (690658, '/page/Item:Legendary_Death%27s_Handiwork', 29, '6', 'partial:item:passive:ce0cdb995e6958076292a66899ad1b00a909911655ebdbb5ed0348c8254e8292', 'wiki_socket_path:49c52351764c8f0e3345133d48fd9ebe781ac99602778352e8d20fc5d6923d6f'),
    }.get(row["name"])
    if exact_orb_infobox:
        revision, path, ml, amount, owner, urlsource = exact_orb_infobox
        # Structural assembly validates and removes url_source before the
        # carrier is restored. Require its exact token in raw records, or the
        # exact resolved URL after that owner has validated it.
        url_ok = (item.get("url_source") == urlsource if "url_source" in item
                  else item.get("url") == path)
        if (tail or item.get("affix_carrier_source") != owner or not url_ok
                or (row["revision"], row["url"], row["ml"], row["slot"], row["type"], row["wiki_type"]) !=
                    (revision, path, ml, "Offhand", "Orbs", "Orb")
                or row.get("shield_bonus_cells") != ["Shield Bonus", "+" + amount]
                or row.get("infobox_shield_bonus") != int(amount)
                or row["prefix"] != [] or row["positions"] != []
                or row.get("source_revision_url") != "https://ddowiki.com/index.php?title=" + path.removeprefix("/page/") + f"&oldid={revision}"):
            raise ValueError(f"{row['name']}: changed exact orb shield infobox")
        return [dict(name="Armor Class", type="Shield", value=amount)]
    enhanced_phiarlan = {'Enhanced Phiarlan Veil Shield (angular)': (675788, '/page/Item:Enhanced_Phiarlan_Veil_Shield_(angular)', 'partial:item:passive:873451f163b28f3de4587893262186cc5a6d3601cb5e32187a5dc46f97c25fb2'), 'Enhanced Phiarlan Veil Shield (round)': (675793, '/page/Item:Enhanced_Phiarlan_Veil_Shield_(round)', 'partial:item:passive:9737eb0c5c786272bc9d0dcaac4c371f349f087fe626714cbacb7d2beb71298c')}.get(row["name"])
    if enhanced_phiarlan:
        revision, path, owner = enhanced_phiarlan
        label = 'Absorb Enchantment Spells - 5 Charges (Recharged/Day: 5)'
        absorption = {'position': 2, 'printed': 'Absorb Enchantment Spells - 5 Charges (Recharged/Day: 5)', 'tooltip': 'Absorb Enchantment Spells - 5 Charges (Recharged/Day:  5)Absorb Enchantment Spells:  This effect absorbs most enchantment-based spells. Only a few such spells can be absorbed before the item ceases to function and must have time to dissipate the absorbed energy.', 'charges': 5, 'recharge_per_day': 5, 'category': 'Absorb Enchantment Spells items'}
        if (tail or item.get("affix_carrier_source") != owner
                or (row["revision"], row["url"], row["ml"], row["slot"], row["type"], row["wiki_type"]) !=
                    (revision, path, 4, "Offhand", "Large shields", "Large Shield")
                or row.get("shield_bonus_cells") != ["Shield Bonus", "+6"]
                or row.get("infobox_shield_bonus") != 6
                or row["prefix"] != ["+3 Enhancement Bonus", "Acid Guard +2", label]
                or row["positions"] != [[2, 1]] or row.get("absorb_receipt") != absorption
                or not row.get("source_revision_url", "").endswith(f"&oldid={revision}")):
            raise ValueError(f"{row['name']}: changed Enhanced Phiarlan shield source or charge fields")
        # The legacy raw label is normalized to a passive presence by the existing
        # Phiarlan owner in harvest_affixes. Do not score a new clicky or capacity.
        return [dict(name="Armor Class", type="Shield", value="6"),
                dict(name="Absorb Enchantment Spells clicky", type="Bool", value=1)]
    quiver_power = {
        'Dynamistic Quiver': ('/page/Item:Dynamistic_Quiver', 14, 629693, 5, 2),
        'Epic Dynamistic Quiver': ('/page/Item:Epic_Dynamistic_Quiver', 28, 630012, 8, 4),
    }.get(row["name"])
    if quiver_power:
        path, ml, rev, doubleshot, power = quiver_power
        preceding = f"Doubleshot {doubleshot}%"
        receipt = dict(enchantment_position=1, stat="Ranged Power", bonus_type="Enhancement", value=power,
                       tooltip=f"This item provides a +{power} Enhancement bonus to Ranged Power.",
                       preceding=preceding, following="One of the following three effects:", sockets=[])
        marker, found_path = item.get("url_source"), item.get("url")
        bound_path = ((marker == "wiki_item_revision" and found_path is None)
                      or (marker in (None, "wiki_item_revision") and found_path == path))
        if (tail or item.get("affix_carrier_source") is not None or not bound_path
                or (row["url"], row["ml"], row["slot"], row["type"], row["revision"])
                    != (path, ml, "Quiver", "Quiver items", rev)
                or row["prefix"] != [preceding, f"Ranged Power +{power}"]
                or row["positions"] != [[1, 0]] or row.get("ranged_power_receipt") != receipt):
            raise ValueError(f"{row['name']}: changed fixed quiver Ranged Power evidence or ownership")
    steady_seeker = {
        "Steady Handed Armbands (level 23)": (23, 649381, 3),
        "Steady Handed Armbands (level 24)": (24, 649366, 4),
        "Steady Handed Armbands (level 25)": (25, 689487, 5),
    }.get(row["name"])
    if steady_seeker:
        ml, revision, amount = steady_seeker
        label = f"Exceptional Seeker +{amount}"
        path = f"/page/Item:Steady_Handed_Armbands_(level_{ml})"
        receipt = dict(position=1, stated_bonus_type="Insight", confirmation=amount,
                       critical_damage_before_multipliers=amount)
        if (tail or item.get("affix_carrier_source") is not None
                or (row["url"], row["ml"], row["revision"], row["slot"], row["type"])
                    != (path, ml, revision, "Bracers", "Wrist items")
                or row["prefix"] != ["Attack Bonus +4", label, "Colorless Augment Slot",
                                     "Yellow Augment Slot", "Mythic Wrist Boost +1 or +3"]
                or row["positions"] != [[0, 0], [1, 1]] or row.get("seeker_receipt") != receipt
                or row.get("tooltips") != {"Attack Bonus +4": "+4 Competence bonus to attack rolls."}):
            raise ValueError(f"{row['name']}: changed Steady Handed Seeker evidence or ownership")
    if row["name"] == "Lenses of Opportunity":
        path = "/page/Item:Lenses_of_Opportunity"
        marker, found_path = item.get("url_source"), item.get("url")
        bound = ((marker == "wiki_item_revision" and found_path is None)
                 or (marker in (None, "wiki_item_revision") and found_path == path))
        receipt = dict(position=0, stat="Seeker", bonus_type="Enhancement", value=4,
                       following="Sneak Attack Bonus +3", sockets=[],
                       tooltip="Provides a +4 Enhancement bonus to confirm critical hits, and a +4 Enhancement bonus to critical hit damage (before multipliers are applied).")
        if (not bound or tail or item.get("affix_carrier_source") is not None
                or (row["url"], row["ml"], row["slot"], row["type"], row["wiki_type"], row["revision"])
                    != (path, 15, "Goggles", "Eye items", "Jewelry/Goggles", 677094)
                or row.get("race_required") != "None"
                or row["prefix"] != ["Seeker +4", "Sneak Attack Bonus +3"]
                or row["positions"] != [[0, 0], [1, 1]] or row.get("seeker_receipt") != receipt
                or row.get("projection_scope") != "Qualifying hit component only. #1311 supplies qualifying damage separately."
                or row.get("tooltips") != {
                    "Seeker +4": "+4 Enhancement to critical confirmation and critical damage before multipliers.",
                    "Sneak Attack Bonus +3": "+3 Enhancement attack and +5 Enhancement damage on qualifying sneak attacks, even for non-Rogues.",
                }):
            raise ValueError("Lenses of Opportunity: changed fixed Seeker or independent sneak attack evidence")
    if row["name"] in ("Gloves of the Glacier", "Legendary Gloves of the Glacier"):
        heroic = row["name"] == "Gloves of the Glacier"
        preceding = ["Glacial Assault"] if heroic else ["Ice Lore +22%", "Quality Glaciation +36"]
        stats = ["Efficient Metamagic - Maximize", "Efficient Metamagic - Extend"]
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": {"Maximize": 4, "Extend": 2}}
        if (tail or (row["type"], row["slot"], row["ml"], row["revision"]) !=
                ("Hand items", "Gloves", 13 if heroic else 29, 631147 if heroic else 706158)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row["prefix"] != [*preceding, *[name + " II" for name in stats]]
                or row["positions"] != [[len(preceding), 0], [len(preceding) + 1, 1]]
                or row.get("metamagic_rule") != rule):
            raise ValueError(f"{item['name']}: changed Glacier order, rank, rule or ownership")
        # The engine uses its existing rank-2 carrier; the Wiki does not state a bonus type.
        return [dict(name=name, type="Enhancement", value="2") for name in stats]
    if row["name"] in ("Legendary Shaman's Beads", "Legendary Vulkoorim Dervish Robe"):
        beads = row["name"] == "Legendary Shaman's Beads"
        path, kind, slot, revision, prior, feats = (
            ("/page/Item:Legendary_Shaman%27s_Beads", "Neck items", "Necklace", 689840,
             ["Charisma +13", "Evocation Focus +8", "Shield +13"], [("Intensify", 2), ("Maximize", 4)])
            if beads else
            ("/page/Item:Legendary_Vulkoorim_Dervish_Robe", "Cloth armor", "Armor", 633155,
             ["+15 Enhancement Bonus", "Fortification +146%", "Exceptional Universal Spell Power +15"],
             [("Maximize", 4), ("Intensify", 2)]))
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": dict(feats)}
        names = ["Efficient Metamagic - " + feat for feat, _ in feats]
        if (tail or (row["url"], row["type"], row["slot"], row["ml"], row["revision"]) !=
                (path, kind, slot, 30, revision)
                or row["prefix"] != [*prior, *[name + " II" for name in names]]
                or row["positions"] != [[3, 0], [4, 1]]
                or row.get("metamagic_rule") != rule
                or not item["affix_carrier_source"].startswith(
                    "partial:lines:" if beads else "partial:category:item:passive:")):
            raise ValueError(f"{item['name']}: changed metamagic host, order, rank, rule or ownership")
        # Keep internal rank-2 encoding; the existing Maximize normalization derives its SP discount.
        return [dict(name=name, type="Enhancement", value="2") for name in names]
    signet = {
        'Signet of the Prince of Pleasure': (11, 707454, 1, 12, ['Blue'], 'ad4800a9e7bcc3218d6020dbd8d6b822016faab408ea9bf00fcb20d5032a008d'),
        'Legendary Signet of the Prince of Pleasure': (35, 707456, 2, 24, ['Green', 'Colorless'], 'cf64866059174c3d057f87e13ce459063bfb428b728a85950533cc5f31daed1d'),
    }.get(row["name"])
    if signet:
        ml, revision, amount, healing, sockets, prefix_source = signet
        name = row["name"]
        path = "/page/Item:" + name.replace(" ", "_")
        label = "Efficient Metamagic - Empower Healing " + "I" * amount
        marker, found_path = item.get("url_source"), item.get("url")
        bound = ((marker == "wiki_item_revision" and found_path is None)
                 or (marker in (None, "wiki_item_revision") and found_path == path))
        evidence = dict(position=2, stat="Efficient Metamagic - Empower Healing", discount_sp=amount,
                        stated_bonus_type=None, following="Nearly Complete: Spell Focus", sockets=sockets,
                        tooltip=f"The additional spell point cost for using the Empower Healing Metamagic feat is reduced by {amount} SP.")
        if (not bound or tail or item.get("affix_carrier_source") is not None
                or item.get("finger_prefix_source") != prefix_source
                or (row["url"], row["ml"], row["slot"], row["type"], row["wiki_type"], row["revision"])
                    != (path, ml, "Ring", "Finger items", "Jewelry/Ring", revision)
                or row["prefix"] != [f"Healing Intensity +{healing}%", f"Healing Lore +{healing}%", label]
                or row["positions"] != ([[0, 0], [2, 1]] if amount == 1 else [[2, 0]])
                or row.get("discount_receipt") != evidence):
            raise ValueError(f"{name}: changed fixed Empower Healing source or independent ring ownership")
    shadow_health = {
        "Docent of Shadow (level 4)": (722708, "Docents", "Docent", "race_required", [[1, 0], [2, 1]]),
        "Robe of Shadow (level 4)": (722205, "Cloth armor", "Clothing/Robe", "race_excluded", [[0, 0], [1, 1], [2, 2]]),
    }.get(row["name"])
    if shadow_health:
        rev, kind, wiki_kind, race_field, positions = shadow_health
        shadow_docent = kind == "Docents"
        receipt = {"position": 2, "scope": "wearer", "hit_points": 5, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +5 maximum health."}
        carrier = item.get("affix_carrier_source")
        if (tail or (not (carrier or "").startswith("partial:item:passive:") if shadow_docent else carrier is not None)
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 4, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != positions
                or row["prefix"] != ["Nullification +42", "Void Lore II", "Lesser False Life"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Lesser False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-four Shadow False Life source or ownership")
    shadow8 = {
        "Docent of Shadow (level 8)": (722709, "Docents", "Docent", "race_required"),
        "Robe of Shadow (level 8)": (722206, "Cloth armor", "Clothing/Robe", "race_excluded"),
    }.get(row["name"])
    if shadow8:
        rev, kind, wiki_kind, race_field = shadow8
        receipt = {"position": 3, "scope": "wearer", "hit_points": 10, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +10 maximum health.", "following": "Reaper Armor Enchantment"}
        if (tail or item.get("affix_carrier_source") is not None
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 8, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != [[1,0],[2,1],[3,2]]
                or row["prefix"] != ["Nightshield", "Nullification +54", "Void Lore III", "False Life"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-eight Shadow False Life source or ownership")
    shadow12 = {
        "Docent of Shadow (level 12)": (730310, "Docents", "Docent", "race_required", [[1,0],[2,1],[3,2],[4,3]]),
        "Robe of Shadow (level 12)": (722207, "Cloth armor", "Clothing/Robe", "race_excluded", [[2,0],[3,1]]),
    }.get(row["name"])
    if shadow12:
        rev, kind, wiki_kind, race_field, coordinates = shadow12
        receipt = {"position": 3, "scope": "wearer", "hit_points": 20, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +20 maximum health.", "following": "Necromancy Focus I"}
        if (tail or (not (item.get("affix_carrier_source") or "").startswith("partial:item:passive:") if kind == "Cloth armor" else item.get("affix_carrier_source") is not None)
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 12, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != coordinates
                or row["prefix"] != ["Nightshield", "Nullification +66", "Void Lore IV", "Improved False Life", "Necromancy Focus I"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Improved False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-twelve Shadow False Life source or ownership")
    shadow16 = {
        "Docent of Shadow (level 16)": (722711, "Docents", "Docent", "race_required", [[2,0],[3,1]]),
        "Robe of Shadow (level 16)": (722754, "Cloth armor", "Clothing/Robe", "race_excluded", [[2,0],[3,1]]),
    }.get(row["name"])
    if shadow16:
        rev, kind, wiki_kind, race_field, coordinates = shadow16
        receipt = {"position": 3, "scope": "wearer", "hit_points": 30, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +30 maximum health.", "following": "Necromancy Focus I"}
        if (tail or not (item.get("affix_carrier_source") or "").startswith("partial:item:passive:")
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 16, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != coordinates
                or row["prefix"] != ["Nightshield", "Nullification +78", "Void Lore V", "Greater False Life", "Necromancy Focus I"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Greater False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-sixteen Shadow False Life source or ownership")
    shadow20 = {
        "Epic Docent of Shadow (level 20)": (722712, "Docents", "Docent", "race_required", [[2,0],[3,1]]),
        "Epic Robe of Shadow (level 20)": (722756, "Cloth armor", "Clothing/Robe", "race_excluded", [[2,0],[3,1]]),
    }.get(row["name"])
    if shadow20:
        rev, kind, wiki_kind, race_field, coordinates = shadow20
        receipt = {"position": 3, "scope": "wearer", "hit_points": 40, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +40 maximum health.", "following": "Necromancy Focus II"}
        if (tail or not (item.get("affix_carrier_source") or "").startswith("partial:item:passive:")
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 20, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != coordinates
                or row["prefix"] != ["Nightshield", "Nullification +90", "Void Lore VI", "Superior False Life", "Necromancy Focus II", "Boon of Undeath"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Superior False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-twenty Shadow False Life source or ownership")
    shadow24 = {
        "Epic Docent of Shadow (level 24)": (722713, "Docents", "Docent", "race_required", [[2,0],[3,1]]),
        "Epic Robe of Shadow (level 24)": (722757, "Cloth armor", "Clothing/Robe", "race_excluded", [[2,0],[3,1]]),
    }.get(row["name"])
    if shadow24:
        rev, kind, wiki_kind, race_field, coordinates = shadow24
        receipt = {"position": 3, "scope": "wearer", "hit_points": 40, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +40 maximum health.", "following": "Necromancy Focus III"}
        if (tail or not (item.get("affix_carrier_source") or "").startswith("partial:item:passive:")
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 24, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != coordinates
                or row["prefix"] != ["Nightshield", "Nullification +114", "Void Lore VI", "Superior False Life", "Necromancy Focus III", "Boon of Undeath"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Superior False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-twenty-four Shadow False Life source or ownership")
    shadow28 = {
        "Epic Docent of Shadow (level 28)": (722202, "Docents", "Docent", "race_required"),
        "Epic Robe of Shadow (level 28)": (722758, "Cloth armor", "Clothing/Robe", "race_excluded"),
    }.get(row["name"])
    if shadow28:
        rev, kind, wiki_kind, race_field = shadow28
        receipt = {"position": 3, "scope": "wearer", "hit_points": 40, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +40 maximum health.", "following": "Necromancy Focus +7"}
        if (tail or not (item.get("affix_carrier_source") or "").startswith("partial:lines:")
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 28, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != [[3,0]]
                or row["prefix"] != ["Nightshield", "Nullification +139", "Void Lore +20%",
                    "Superior False Life", "Necromancy Focus +7", "Boon of Undeath"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Superior False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-twenty-eight Shadow False Life source or ownership")
    shadow32 = {
        "Legendary Docent of Shadow (level 32)": (722714, "Docents", "Docent", "race_required"),
        "Legendary Robe of Shadow (level 32)": (722759, "Cloth armor", "Clothing/Robe", "race_excluded"),
    }.get(row["name"])
    if shadow32:
        rev, kind, wiki_kind, race_field = shadow32
        receipt = {"position": 3, "scope": "wearer", "hit_points": 40, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +40 maximum health.", "following": "Necromancy Focus +10"}
        if (tail or not (item.get("affix_carrier_source") or "").startswith("partial:lines:")
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 32, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != [[3,0]]
                or row["prefix"] != ["Nightshield", "Nullification +153", "Void Lore +22%",
                    "Superior False Life", "Necromancy Focus +10", "Boon of Undeath"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Superior False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-thirty-two Shadow False Life source or ownership")
    shadow36 = {
        "Legendary Docent of Shadow (level 36)": (722204, "Docents", "Docent", "race_required"),
        "Legendary Robe of Shadow (level 36)": (722760, "Cloth armor", "Clothing/Robe", "race_excluded"),
    }.get(row["name"])
    if shadow36:
        rev, kind, wiki_kind, race_field = shadow36
        receipt = {"position": 3, "scope": "wearer", "hit_points": 40, "stated_bonus_type": None,
                   "tooltip": "This item grants the wearer +40 maximum health.", "following": "Necromancy Focus +14"}
        if (tail or not (item.get("affix_carrier_source") or "").startswith("partial:lines:")
                or (row["revision"], row["ml"], row["slot"], row["type"], row["wiki_type"])
                    != (rev, 36, "Armor", kind, wiki_kind)
                or row["url"] != "/page/Item:" + row["name"].replace(" ", "_")
                or row.get(race_field) != "Warforged" or row["positions"] != [[3,0]]
                or row["prefix"] != ["Nightshield", "Nullification +166", "Void Lore +24%",
                    "Superior False Life", "Necromancy Focus +14", "Boon of Undeath"]
                or row.get("false_life_receipt") != receipt
                or row["tooltips"].get("Superior False Life") != receipt["tooltip"]):
            raise ValueError(f"{item['name']}: changed level-thirty-six Shadow False Life source or ownership")
    if row["name"] in ("The Mistfallen", "The Legendary Mistfallen"):
        heroic = row["name"] == "The Mistfallen"
        rev, ml, orb, div, focus, death = (690667, 10, 5, 4, 1, 1) if heroic else (689876, 29, 15, 9, 3, 3)
        label = "Efficient Metamagic - Empower II"
        if (tail or (row["revision"], row["url"], row["ml"], row["slot"], row["type"]) !=
                (rev, "/page/Item:" + row["name"].replace(" ", "_"), ml, "Offhand", "Orbs")
                or row["prefix"] != [f"+{orb} Orb Bonus", f"Insightful Mystic Diversion +{div}%",
                                    f"Insightful Spell Focus Mastery +{focus}", f"Illusory Death {death}", label]
                or row["positions"] != [[3, 0], [4, 1]] or not item["affix_carrier_source"].startswith("partial:lines:")
                or row["tooltips"].get(label) != "Reduces the additional SP cost of the Empower feat by 2. No stacking type printed."
                or row.get("metamagic_receipt") != {"position": 4, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{item['name']}: changed Mistfallen Empower source or ownership")
    if row["name"] == "Legendary Bracers of the Spider Queen":
        label = "Efficient Metamagic - Empower II"
        if (tail or (row["revision"], row.get("identity_revision"), row["url"], row["ml"], row["slot"], row["type"])
                != (723038, 707260, "/page/Item:Legendary_Bracers_of_the_Spider_Queen", 35, "Bracers", "Wrist items")
                or row["prefix"] != ["Necromancy Focus +13", "Insightful Necromancy Focus +6",
                                     label, "Nearly Complete Ability Score"]
                or row["positions"] != [[0, 0], [1, 1], [2, 2]]
                or row["tooltips"].get(label) !=
                    "Reduces the additional SP cost of the Empower feat by 2. No stacking type printed."
                or row.get("metamagic_receipt") != {"position": 2, "discount_sp": 2, "stated_bonus_type": None}):
            raise ValueError(f"{item['name']}: changed legendary Spider Queen Empower source or ownership")
    if row["name"] == "Staff of Fleshshaping":
        if (tail or (row["revision"], row["url"], row["ml"], row["slot"], row["type"], row.get("required_trait"))
                != (635010, "/page/Item:Staff_of_Fleshshaping", 14, "Weapon", "Quarterstaffs", "None")
                or row["prefix"] != ["Spellcasting Implement +15", "+5 Enhancement Bonus", "Devotion +72",
                                      "Healing Lore V", "Nullification +72", "Void Lore V",
                                      "Efficient Metamagic - Empower Healing II"]
                or row["positions"] != [[3, 0], [5, 1], [6, 2]]
                or row.get("metamagic_receipt") != {"position": 6, "discount_sp": 2, "stated_bonus_type": None}
                or not item["affix_carrier_source"].startswith("partial:lines:")):
            raise ValueError(f"{item['name']}: changed Fleshshaping Empower Healing source or ownership")
    if row["name"] in ("Legendary Elder's Focus", "Skiver"):
        elder = row["name"] == "Legendary Elder's Focus"
        path, kind, slot, ml, revision, prior, feats = (
            ("/page/Item:Legendary_Elder%27s_Focus", "Neck items", "Necklace", 30, 689836,
             ["Wizardry +277", "Illusion Focus +8", "Magical Sheltering +34"], [("Extend", 2), ("Enlarge", 2)])
            if elder else
            ("/page/Item:Skiver", "Daggers", "Weapon", 14, 671152,
             ["+5 Enhancement Bonus", "Archmagi", "Spell Lore VI"], [("Extend", 1), ("Empower", 2)]))
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": dict(feats)}
        ranks = [("Efficient Metamagic - " + feat, rank) for feat, rank in feats]
        if (tail or (row["url"], row["type"], row["slot"], row["ml"], row["revision"]) !=
                (path, kind, slot, ml, revision)
                or row["prefix"] != [*prior, *[f"{n} {'I' if r == 1 else 'II'}" for n, r in ranks]]
                or row["positions"] != [[3, 0], [4, 1]]
                or row.get("metamagic_rule") != rule
                or not item["affix_carrier_source"].startswith(
                    "partial:lines:" if elder else "partial:category:item:passive:")):
            raise ValueError(f"{item['name']}: changed metamagic host, order, rank, rule or ownership")
        # Existing carrier encoding only; the item pages do not state a bonus type.
        return [dict(name=n, type="Enhancement", value=str(r)) for n, r in ranks]
    if row["name"] == "Marro, the Bone of Demons":
        feats = ("Embolden", "Intensify")
        names = ["Efficient Metamagic - " + feat for feat in feats]
        expected_tail = [{"name": "Greater Elemental Spell Power", "type": "Bool", "value": 1}]
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": {"Embolden": 2, "Intensify": 2}}
        if (tail != expected_tail or (row["url"], row["type"], row["slot"], row["ml"], row["revision"]) !=
                ("/page/Item:Marro,_the_Bone_of_Demons", "Clubs", "Weapon", 32, 633431)
                or row["prefix"] != ["Spellcasting Implement +32", "+15 Enhancement Bonus",
                    "Power of the Firestorm +158", *[n + " II" for n in names],
                    "Greater Elemental Spell Power", "Planar Searing"]
                or row["positions"] != [[3, 0], [4, 1]]
                or row.get("metamagic_rule") != rule
                or not item["affix_carrier_source"].startswith("partial:item:passive:")):
            raise ValueError(f"{item['name']}: changed Marro prefix, rank, rule or residual ownership")
        return [*[dict(name=n, type="Enhancement", value="2") for n in names], *tail]
    if row["name"] in ("Ring of the Blue Abishai", "Epic Ring of the Blue Abishai"):
        epic = row["name"].startswith("Epic ")
        ml, revision, rank, insight, quality, focus = (20, 690518, 2, 55, 27, 6) if epic else (5, 690557, 1, 29, 14, 3)
        path = "/page/Item:" + row["name"].replace(" ", "_")
        stat = "Efficient Metamagic - Enlarge"
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": {"Enlarge": rank}}
        if (tail or (row["url"], row["type"], row["slot"], row["ml"], row["revision"]) !=
                (path, "Finger items", "Ring", ml, revision)
                or row["prefix"] != [f"Insightful Magnetism +{insight}", f"Quality Magnetism +{quality}",
                    f"Evocation Focus +{focus}", f"{stat} {'II' if epic else 'I'}"]
                or row["positions"] != [[3, 0]] or row.get("metamagic_rule") != rule
                or not (item.get("affix_carrier_source") or "").startswith("partial:item:passive:")):
            raise ValueError(f"{item['name']}: changed Blue Abishai item, order, rank, rule or ownership")
        # Existing carrier encoding, not a claim that the source states a bonus type.
        return [dict(name=stat, type="Enhancement", value=str(rank))]
    if row["name"] in ("Legendary Ring of the Blue Abishai", "Molb's Fist"):
        ring = row["name"].startswith("Legendary")
        stat = "Efficient Metamagic - Enlarge"
        path, kind, slot, ml, revision, prefix, ordinal, index, rank = (
            ("/page/Item:Legendary_Ring_of_the_Blue_Abishai", "Finger items", "Ring", 30, 690538,
             ["Insightful Magnetism +75", "Quality Magnetism +37", "Evocation Focus +9", stat + " II"], 3, 0, 2)
            if ring else
            ("/page/Item:Molb%27s_Fist", "Hand items", "Gloves", 7, 633513,
             ["Wizardry II", stat + " I", "Ice Lore III"], 1, 1, 1))
        carrier = item.get("affix_carrier_source")
        residual = [] if ring else [
            dict(name="Wizardry", type="Enhancement", value="2"),
            dict(name="Cold Lore", type="Equipment", value="3"),
        ]
        rule = {"url": "https://ddowiki.com/page/Efficient_Metamagic", "revision": 741329,
                "stated_bonus_type": None, "discount_sp": {"Enlarge": rank}}
        if (tail != residual or (row["url"], row["type"], row["slot"], row["ml"], row["revision"]) !=
                (path, kind, slot, ml, revision)
                or row["prefix"] != prefix or row["positions"] != [[ordinal, index]]
                or row.get("metamagic_rule") != rule
                or (not (carrier or "").startswith("partial:item:passive:") if ring else carrier is not None)):
            raise ValueError(f"{item['name']}: changed Enlarge host, order, rank, rule or ownership")
        # Internal carrier representation only; the Wiki receipt does not state a bonus type.
        return [*tail[:index], dict(name=stat, type="Enhancement", value=str(rank)), *tail[index:]]
    if row["name"] in _MAXIMIZE:
        corrections = json.loads(SHARD.with_name("item_value_corrections.json").read_text())
        entries = [c for c in corrections[row["name"]] if c["name"] == "Efficient Metamagic - Maximize"]
        if tail or len(entries) != 1:
            raise ValueError(f"{row['name']}: ambiguous Maximize ownership")
        return [_maximize_rank(row, entries[0])]
    if row["name"] in ("The Astral Projector", "The Epic Astral Projector"):
        if tail:
            raise ValueError(f"{item['name']}: unexpected residual rune arm grants")
        return _projector_grants(row)
    # Exact same-revision body armor cells, distinct from enchantment bonus.
    epic_robe_revision = {
        "Epic Ironweave Robe": 686723,
        "Epic Robe of Dissonance": 630342,
    }.get(row["name"])
    if epic_robe_revision:
        path = "/page/Item:" + row["name"].replace(" ", "_")
        if (tail or (row["revision"], row["url"], row["ml"], row["slot"], row["type"], row["wiki_type"]) !=
                (epic_robe_revision, path, 20, "Armor", "Cloth armor", "Clothing")
                or row.get("body_infobox") != {"armor_bonus": 6, "race_absolutely_excluded": "Warforged"}
                or row.get("body_armor_cells") != ["Armor Bonus", "+6"]
                or row.get("race_exclusion_cells") != ["Race Absolutely Excluded", "Warforged"]
                or row.get("source_revision_url") != "https://ddowiki.com/index.php?title=" + path.removeprefix("/page/") + f"&oldid={epic_robe_revision}"
                or row["positions"] != [[i, i + 1] for i in range(6)]
                or item.get("affix_carrier_source") != "partial:item:armor"):
            raise ValueError(f"{row['name']}: changed exact robe body armor infobox")
        tail.insert(0, dict(name="Armor Class", type="Armor", value="6"))
    if row["name"] == "Legendary Robe of Dissonance":
        if (row["revision"] != 632780 or row["type"] != "Cloth armor"
                or row.get("body_infobox") != {"armor_bonus": 15, "race_absolutely_excluded": "Warforged"}):
            raise ValueError("Legendary Robe of Dissonance: changed body armor infobox")
        tail.insert(0, dict(name="Armor Class", type="Armor", value="15"))
    dethek = row["name"] == "Dethek Runestone"
    if dethek:
        if (row["revision"], row["ml"], row["type"], row.get("infobox_shield_bonus")) != (
                681142, 26, "Large shields", 23):
            raise ValueError("Dethek Runestone: changed shield infobox")
        tail.insert(0, dict(name="Armor Class", type="Shield", value="23"))
    phiarlan = row["name"] in PHIARLAN_SHIELD_REVISIONS
    if phiarlan:
        title = row["name"].replace(" ", "_")
        revision = PHIARLAN_SHIELD_REVISIONS[row["name"]]
        if (tail or item.get("affix_carrier_source") != "partial:item:armor"
                or (row["revision"], row["url"], row["ml"], row["slot"], row["type"], row["wiki_type"]) !=
                    (revision, "/page/Item:" + title, 4, "Offhand", "Large shields", "Large Shield")
                or row.get("source_revision_url") != f"https://ddowiki.com/index.php?title=Item:{title}&oldid={revision}"
                or row.get("infobox_shield_bonus") != 6
                or row["prefix"] != list(PHIARLAN_PRINTED_GRANTS)
                or row["tooltips"].get("Absorb Enchantment Spells") !=
                    "Absorbs most enchantment-based spells until absorbed energy dissipates. Five charges, five recharge daily. Activation unspecified."
                or row.get("absorb_receipt") != dict(position=3, charges=5, recharge_per_day=5, activation=None)
                or row["positions"] != [[0, 1], [1, 2], [2, 3], [3, 4]]):
            raise ValueError("Changed Battered Phiarlan shield receipt or coordinates")
        tail.insert(0, dict(name="Armor Class", type="Shield", value="6"))
    hammer = LEADEN_CLOUDS_VARIANTS.get(row["name"])
    if hammer:
        revision, suffix = hammer
        if (row["revision"] != revision or row["ml"] != 12 or row["type"] != "War Hammers"
                or row["prefix"] != ["Spellcasting Implement +12", "+4 Enhancement Bonus", "Sonic Lore V", *suffix]
                or row["positions"] != [[i, i] for i in range(5)]):
            raise ValueError("Changed Hammer of the Leaden Clouds variant or effect order")
    sacred = SACRED_TURNING_OCCURRENCES.get(row["name"])
    if sacred and sum(printed == sacred[1] for printed, _ in row["positions"]) != 1:
        raise ValueError(f"{item['name']}: missing Sacred occurrence")
    if row["name"] == "The Brass Admiral":
        if (row["revision"] != 635304 or row.get("artifact_tips") !=
                {"minor_artifact": True, "maximum_filigree_slots": 3} or tail):
            raise ValueError("The Brass Admiral: changed artifact capacity receipt")
        tail.append(dict(name="Max Filigree Slots", type="Untyped", value="3"))
    staff_metamagic = _STAFF_METAMAGIC.get(row["name"])
    if staff_metamagic:
        rev, ml, printed, exported, kept = staff_metamagic
        if (tail or (row["revision"], row["ml"], row["slot"], row["type"])
                != (rev, ml, "Weapon", "Quarterstaffs")
                or row["prefix"][printed:printed + 4] != list(_STAFF_RANK_II)
                or row["positions"] != sorted([*kept, *[[printed + i, exported + i] for i in range(4)]])
                or row.get("metamagic_receipt") != _STAFF_RULE):
            raise ValueError(f"{item['name']}: changed staff metamagic source or coordinates")
    noxious_enlarge = _NOXIOUS_ENLARGE.get(row["name"])
    if noxious_enlarge:
        rev, ml, printed, _ = noxious_enlarge
        heroic = printed == 2
        prefix = (["Lesser Maximize", "Combustion +78", "Efficient Metamagic - Enlarge I"]
                  if heroic else ["Lesser Maximize — 5 Charges", "Efficient Metamagic - Enlarge II"])
        residual = [] if heroic else [dict(name="Lesser Maximize clicky", type="Bool", value=1)]
        coords = [[0, 0], [2, 1]] if heroic else [[1, 1]]
        if ((row["revision"], row["ml"], row["slot"], row["type"])
                != (rev, ml, "Necklace", "Neck items") or row["prefix"] != prefix
                or row["positions"] != coords or tail != residual
                or row.get("metamagic_receipt") != _NOXIOUS_ENLARGE_RULE):
            raise ValueError(f"{item['name']}: changed Enlarge source, identity, or ownership")
    goristro = row["name"] == "Hide of the Goristro"
    if goristro and (
            (row["url"], row["revision"], row["ml"], row["slot"], row["type"], row["armor_bonus"])
            != ("/page/Item:Hide_of_the_Goristro", 708590, 22, "Armor", "Light armor", 14)
            or row["positions"] != [[2, 0], [3, 1]]
            or row["prefix"] != ["+6 Enhancement Bonus", "One of STR/DEX/CON +8 or Insightful +3",
                                 "Vitality +20", "Rough Hide +3"]
            or row.get("tooltips") != {"Vitality +20": "Passive: +20 Vitality bonus to Hit Points."}
            or tail != [{"name": "Upgrade", "type": "Bool", "value": 1}]):
        raise ValueError("Hide of the Goristro: changed fixed Vitality evidence or owner")

    last_printed = last_raw = -1
    for printed, raw in row["positions"]:
        if not (last_printed < printed < len(row["prefix"]) and last_raw < raw <= len(tail)):
            raise ValueError(f"{item['name']}: displaced armor effect")
        last_printed = printed
        label = row["prefix"][printed]
        if steady_seeker and printed == 1:
            # Engraved intake alias only; #697 already normalizes to tooltip Insight.
            grants = [("Seeker", "Exceptional", str(steady_seeker[2]))]
        elif goristro and printed == 2:
            grants = [("False Life", "Vitality", "20")]
        elif shadow_health and printed == 2:
            # Preserve the existing optimizer stacking bucket, not a bonus type
            # asserted by the printed item tooltip.
            grants = [("False Life", "Enhancement", "5")]
        elif shadow8 and printed == 3:
            # Previously established internal competition bucket; no printed type.
            grants = [("False Life", "Enhancement", "10")]
        elif shadow12 and printed == 3:
            # Previously established internal competition bucket; no printed type.
            grants = [("False Life", "Enhancement", "20")]
        elif shadow16 and printed == 3:
            # Previously established internal competition bucket; no printed type.
            grants = [("False Life", "Enhancement", "30")]
        elif shadow20 and printed == 3:
            # Previously established internal competition bucket; no printed type.
            grants = [("False Life", "Enhancement", "40")]
        elif shadow24 and printed == 3:
            # Previously established internal competition bucket; no printed type.
            grants = [("False Life", "Enhancement", "40")]
        elif shadow28 and printed == 3:
            # Existing competition bucket, not a Wiki-stated type.
            grants = [("False Life", "Enhancement", "40")]
        elif shadow32 and printed == 3:
            # Existing competition bucket, not a Wiki-stated type.
            grants = [("False Life", "Enhancement", "40")]
        elif shadow36 and printed == 3:
            # Existing competition bucket, not a Wiki-stated type.
            grants = [("False Life", "Enhancement", "40")]
        elif noxious_enlarge and printed == noxious_enlarge[2]:
            # Preserve the existing optimizer rank and internal competition
            # bucket; the Wiki prints no bonus type.
            grants = [("Efficient Metamagic - Enlarge", "Enhancement", noxious_enlarge[3])]
        elif sacred and printed == sacred[1]:
            revision, _, rank = sacred
            if (row["revision"] != revision or label != f"Sacred +{rank}"
                    or row["tooltips"].get(label) != f"Wearers able to turn undead: +{rank} Enhancement to effective turning level."):
                raise ValueError(f"{item['name']}: changed Sacred effective turning level occurrence")
            grants = [("Turn Undead", "Enhancement", str(rank))]
        elif row["name"] in ("Epic Staff of Arcane Power", "Legendary Staff of Arcane Power"):
            if label == "Arcane Augmentation IX":
                grants = [("Arcane Augmentation", "Untyped", "9")]
            elif label == "Staff of Arcane Power: Spell Selection":
                grants = [(label + " clicky", "Bool", 1)]
            elif staff_metamagic and label in _STAFF_RANK_II:
                # Rank input and existing item-competition bucket only. The
                # Wiki does not name a bonus type; Maximize's reviewed value
                # correction still doubles the spell-point reduction below.
                grants = [(label.removesuffix(" II"), "Enhancement", "2")]
            else:
                raise ValueError(f"Unsupported arcane staff occurrence {label!r}")
        elif row["name"] in ("Lolth's Protection", "Legendary Lolth's Protection"):
            amount, undying = ("7", "85") if row["revision"] == 699699 else ("16", "315")
            grants = [{
                f"Sacred +{amount}": ("Turn Undead", "Enhancement", amount),
                "Insightful Faith": ("Faith", "Bool", 1),
                f"Rough Hide +{amount}": ("Armor Class", "Primal Natural", amount),
                f"Undying +{undying}": ("Undying", "Enhancement", undying),
            }[label]]
        elif row["name"] == "Wind Howler Bracers":
            grants = [{
                "Cyclonic Blast": ("Cyclonic Blast clicky", "Bool", 1),
                "Proficiency: Longbow": ("Proficiency: Longbow", "Bool", 1),
                "Proficiency: Shortbow": ("Proficiency: Shortbow", "Bool", 1),
                "Deception +5": ("Deception", "Enhancement", "5"),
            }[label]]
        elif row["name"] == "Epic Seraphim" and label == "Deathblock VII":
            grants = printed_grants(label)
        elif row["name"] == "Disciple's Robe" and label == "Mage Armor":
            grants = [("Mage Armor clicky", "Bool", 1)]
        elif row["name"] == "Elocator's Habiliment" and label == "Displacement (5 charges, 2/day)":
            grants = [("Displacement clicky", "Bool", 1)]
        elif row["name"] in SCOPED_ITEM_GRANTS:
            grants = [SCOPED_ITEM_GRANTS[row["name"]][label]]
        elif row["name"] in UPDATED_EFFECT_REVISIONS:
            grants = [{
                "Dodge +6%": ("Dodge", "Enhancement", "6"),
                "Dodge +12%": ("Dodge", "Enhancement", "12"),
                "DR 10/Good": ("DR", "Good", "10"),
                "Roc's Strength": ("Roc's Strength clicky", "Bool", 1),
                "Feather Falling": ("Feather Falling", "Bool", 1),
                "Strength +9": ("Strength", "Enhancement", "9"),
                "Insightful Strength +4": ("Strength", "Insight", "4"),
                "Speed +30%": ("Speed", "Enhancement", "30"),
                "Displacement": ("Displacement clicky", "Bool", 1),
                "Physical Sheltering +24": ("Physical Sheltering", "Enhancement", "24"),
                "Reflex Save +9": ("Reflex Save", "Resistance", "9"),
                "Summon Monster IX": ("Summon Monster IX clicky", "Bool", 1),
                "+6 Enhancement Bonus": ("Enhancement Bonus (Armor)", "Enhancement", "+6"),
                "Intelligence +9": ("Intelligence", "Enhancement", "9"),
                "Charisma +9": ("Charisma", "Enhancement", "9"),
                "Conjuration Focus +6": ("Conjuration Focus", "Equipment", "6"),
                "Invisibility Guard": ("Invisibility Guard", "Bool", 1),
                "Ghostly": ("Ghostly", "Bool", 1),
                "Nightmare Guard": ("Nightmare Guard", "Bool", 1),
                "Dodge +2%": ("Dodge", "Enhancement", "2"),
                "Dodge +4%": ("Dodge", "Enhancement", "4"),
                "Fortification +56%": ("Fortification", "Enhancement", "56"),
                "Sheltering +8": ("Sheltering", "Enhancement", "8"),
                "DR 5/Good": ("DR", "Good", "5"),
                "Fortification +111%": ("Fortification", "Enhancement", "111"),
                "Sheltering +24": ("Sheltering", "Enhancement", "24"),
                "DR 15/Good": ("DR", "Good", "15"),
                "Spell Resistance +28": ("Spell Resistance", "Enhancement", "28"),
            }[label]]
        elif row["name"] in WHIRLING_BELT_VALUES:
            duration, doublestrike, deception, mastery = WHIRLING_BELT_VALUES[row["name"]]
            grants = [{
                f"Tendon Slice +{duration}": ("Tendon Slice", "Untyped", duration),
                f"Doublestrike +{doublestrike}%": ("Doublestrike", "Enhancement", doublestrike),
                f"Deception +{deception}": ("Deception", "Enhancement", deception),
                f"Insightful Combat Mastery +{mastery}": ("Combat Mastery", "Insight", mastery),
            }[label]]
        elif row["name"] == "Seeker Tap of Spellsight":
            grants = [SEEKER_TAP_GRANTS[label]]
        elif row["name"] in ("Alchemical Apprentice's Robe", "Disciple's Robe") and label == "Concentration +1":
            grants = [("Concentration", "Competence", "1")]
        elif row["name"] in FORGES_FLAME_VARIANTS:
            damage, rank, chance, focus = FORGES_FLAME_VARIANTS[row["name"]]
            grants = [{
                f"Fire Intensity +{damage}%": ("Fire Intensity", "Enhancement", damage),
                f"Insightful Spell Lore {rank}": ("Spell Lore", "Insight", chance),
                f"Insightful Rune Arm Focus +{focus}": ("Rune Arm Focus", "Insight", focus),
            }[label]]
        elif row["name"] in RESPLENDENCE_RADIANCE:
            power = RESPLENDENCE_RADIANCE[row["name"]]
            grants = [{
                f"Radiance +{power}": ("Radiance", "Equipment", power),
                "Ghostly": ("Ghostly", "Bool", 1),
                "Undead Guard": ("Undead Guard", "Bool", 1),
            }[label]]
        elif row["name"] in WAVE_STAFF_GRANTS:
            grants = [WAVE_STAFF_GRANTS[row["name"]][label]]
        elif row["name"] == "Ward Token":
            grants = [{
                "Protection +10": ("Armor Class", "Deflection", "10"),
                "Diehard": ("Diehard", "Bool", 1),
                "Holding On": ("Holding On", "Bool", 1),
            }[label]]
        elif row["name"] in ("Stone Wall", "Epic Stone Wall"):
            roman, rank, armor = ("V", "5", "1") if row["name"] == "Stone Wall" else ("VII", "7", "2")
            grants = [{
                f"Spearblock {roman}": ("Spearblock", "Untyped", rank),
                f"Axeblock {roman}": ("Axeblock", "Untyped", rank),
                f"Hardened Exterior {armor}": ("Hardened Exterior", "Profane", armor),
            }[label]]
        elif hammer:
            grants = [LEADEN_CLOUDS_GRANTS[label]]
        elif row["name"] == "Legendary Chaos in a Bottle":
            grants = [LEGENDARY_CHAOS_BOTTLE_GRANTS[label]]
        elif phiarlan:
            grants = [PHIARLAN_PRINTED_GRANTS[label]]
        elif row["name"] == "Chaos in a Bottle":
            grants = [CHAOS_BOTTLE_GRANTS[label]]
        elif dethek and label not in DETHEK_GRANTS:
            raise ValueError(f"Dethek Runestone: unsupported printed effect {label!r}")
        else:
            grants = [DETHEK_GRANTS[label]] if dethek else printed_grants(label, cloth_armor=row["type"] == "Cloth armor")
        for name, bonus, value in grants:
            affix = dict(name=name, value=value) if bonus is None else dict(name=name, type=bonus, value=value)
            if affix in tail:
                raise ValueError(f"{item['name']}: duplicate armor effect")
            tail.insert(raw, affix)
            last_raw = raw
            raw += 1
    return tail


def correct_palisade_absorption(records, receipts):
    """Verify the now-direct Curse Absorption occurrence, issue #1322."""
    name = "Palisade, the Ward of Karliath"
    host, = [item for item in records if item["name"] == name]
    receipt = receipts[name]
    identity = (name, "/page/Item:Palisade,_the_Ward_of_Karliath", 33, "Offhand", "Large shields")
    keys = ("name", "url", "ml", "slot", "type")
    if (tuple(receipt.get(k) for k in keys) != identity
            or tuple(host.get(k) for k in keys) != (*identity[:3], "Off Hand", identity[4])):
        raise ValueError("Palisade absorption host changed")
    if (receipt["revision"] != 633870 or receipt["prefix"][3] != "Curse Absorption"
            or receipt["tooltips"]["Curse Absorption"] !=
            "Absorbs curses targeting the wearer. Ten charges, ten recharged per day."):
        raise ValueError("Palisade absorption receipt changed")
    affix, = [a for a in host["affixes"] if a["name"] in ("Curse Absorption clicky", "Curse Absorption")]
    if (affix["name"], affix["type"], str(affix["value"])) != ("Curse Absorption", "Bool", "1"):
        raise ValueError("Palisade absorption projection changed")


# #1323 and #911 direct rendered observations, 2026-12-27 UTC:
# https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8132485653
# https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8132768385
# https://ddowiki.com/index.php?title=Item:Legendary_Shield_of_Reflecting&oldid=632848
# https://ddowiki.com/index.php?title=Absorb_Petrification&oldid=612627
# Printed 3: Absorb Petrification – 5 Charges (Recharged/Day: 5)
# “This effect absorbs most petrification spells. Only a few such spells can be
# absorbed before the item ceases to function and must have time to dissipate
# the absorbed energy.” Neither immunity nor a player-activated ability.
REFLECTING_SHIELDS = {
    "Shield of Reflecting": (634637, 10, "Stone Prison Guard"),
    "Legendary Shield of Reflecting": (632848, 31, "Legendary Stone Guard"),
}


def correct_reflecting_absorption(records, metadata):
    """Printed ordinal 3 follows the extra shield AC entry in the planner."""
    for name, (revision, ml, guard) in REFLECTING_SHIELDS.items():
        host, = [r for r in records if r["name"] == name]
        if (metadata[name]["revid"], host["url"], host["ml"], host["slot"], host["type"]) != (
                revision, "/page/Item:" + name.replace(" ", "_"), ml, "Off Hand", "Large shields"):
            raise ValueError(f"Recheck {name} identity and revision")
        affixes = host["affixes"]
        if ([a["name"] for a in affixes] != [
                "Armor Class", "Enhancement Bonus (Armor)", "Parrying", "Physical Sheltering",
                "Absorb Petrification clicky", guard]
                or affixes[4]["type"] != "Bool" or str(affixes[4]["value"]) != "1"):
            raise ValueError(f"Recheck {name} absorption occurrence")
        affixes[4]["name"] = "Absorb Petrification"
