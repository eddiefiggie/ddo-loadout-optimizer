"""Lower-tier standard augments from Augment Slot 717357 and Common augments 596231."""
from src import ml36_stones

LEVELS = (1, 4, 8, 12, 16, 20, 24, 28, 32)
POWER = (38, 55, 70, 84, 97, 111, 125, 139, 153)
ABILITY_SCALE = (1, 3, 5, 6, 8, 9, 11, 12, 14)
AMP = (3, 11, 18, 24, 31, 37, 44, 50, 57)
TACTICS = (2, 4, 6, 7, 9, 11, 12, 14, 16)
RESISTANCE = (1, 3, 4, 5, 6, 8, 9, 10, 11)
HUB = 717357
SAPPHIRES = (
    ("Accuracy", "Accuracy", "Competence", (2, 5, 8, 10, 12, 15, 17, 20, 22), 737974),
    ("Defense", "Sheltering", "Enhancement", (3, 8, 12, 16, 20, 24, 28, 32, 36), 737987),
    ("False Life", "False Life", "Enhancement", (4, 12, 18, 24, 30, 36, 42, 48, 54), 738007),
    ("Dodge", "Dodge", "Enhancement", ABILITY_SCALE, 737992),
    ("Natural Armor", "Armor Class", "Natural", ABILITY_SCALE, 738030),
    ("Healing Amplification", "Healing Amplification", "Competence", AMP, 738019),
    ("Negative Amplification", "Negative Amplification", "Profane", AMP, 738043),
    ("Repair Amplification", "Repair Amplification", "Enhancement", AMP, 738063),
    ("Resistance", "Resistance", "Resistance", RESISTANCE, 738070),
    ("Shatter", "Shatter", "Enhancement", TACTICS, 738086),
    ("Stunning", "Stunning", "Enhancement", TACTICS, 738100),
    ("Vertigo", "Vertigo", "Enhancement", TACTICS, 738110),
)
TOPAZES = (
    ("Damage", "Deadly", "Competence", LEVELS, RESISTANCE, 738363),
    ("Wizardry", "Wizardry", "Enhancement", LEVELS, (19, 60, 96, 129, 162, 195, 228, 261, 294), 738469),
    ("Melee Power", "Melee Power", "Enhancement", LEVELS[3:], (2, 4, 6, 8, 10, 12), 738413),
    ("Ranged Power", "Ranged Power", "Enhancement", LEVELS[3:], (2, 4, 6, 8, 10, 12), 738435),
    ("Spell Penetration", "Spell Penetration", "Equipment", (*LEVELS[:7], 32), (1, 2, 3, 4, 5, 6, 7, 9), 738449),
)
UTILITY = (
    ("Water Breathing", "Underwater Action", 4, 738466), ("Feather Falling", "Feather Falling", 4, 738389),
    ("Blindness Immunity", "Blindness Immunity", 8, 738350), ("Fear Immunity", "Immunity to Fear", 8, 738388),
    ("Deathblock", "Deathblock", 12, 738373),
)


def choices():
    def row(color, name, ml, stat, kind, value, revision=HUB):
        return color, {"name": name, "ml": ml, "wiki_url": f"https://ddowiki.com/?oldid={revision}",
                       "affixes": [{"name": stat, "type": kind, "value": value}]}

    red_examples = {"Impulse": 737888, "Radiance": 737922, "Reconstruction": 737932, "Nullification": 737910}
    for label, _, stat in ml36_stones.SPELL_RUBIES:
        for ml, value in zip(LEVELS, POWER, strict=True):
            rev = red_examples.get(label, HUB) if ml == 1 else HUB
            yield row("Red", f"Ruby of {label} {value}", ml, stat, "Equipment", str(value), rev)
    damage_examples = {"Acid": (1, 737803), "Flame": (2, 737851), "Frost": (3, 737863), "Shock": (4, 737951)}
    for label, _, stat in ml36_stones.DAMAGE_RUBIES:
        sample, revision = damage_examples[label]
        for dice, ml in enumerate(LEVELS, 1):
            yield row("Red", f"Ruby of {label} ({dice}d6)", ml, stat, "Bool", 1, revision if dice == sample else HUB)

    for label, stat, kind, values, rev in SAPPHIRES:
        for ml, value in zip(LEVELS, values, strict=True):
            amount = f"{value}%" if label == "Dodge" else str(value)
            yield row("Blue", f"Sapphire of {label} +{amount}", ml, stat, kind, amount, rev if ml == 1 else HUB)
    for label, ml, value in (("Light", 1, 25), ("Moderate", 4, 75), ("Heavy", 8, 100)):
        yield row("Blue", f"Sapphire of {label} Fortification", ml, "Fortification", "Enhancement",
                  f"{value}%", 738028 if ml == 1 else HUB)
    for ml, value in ((12, 1), (20, 2)):
        yield row("Blue", f"Sapphire of Good Luck +{value}", ml, "Good Luck", "Luck", str(value),
                  738012 if ml == 12 else HUB)
    for ml, value in ((12, 5), (16, 10), (20, 15)):
        yield row("Blue", f"Sapphire of Spell Agility +{value}%", ml, "Arcane Casting Dexterity",
                  "Enhancement", f"{value}%", 738094 if ml == 12 else HUB)

    for label, stat, kind, levels, values, rev in TOPAZES:
        for ml, value in zip(levels, values, strict=True):
            yield row("Yellow", f"Topaz of {label} +{value}", ml, stat, kind, str(value), rev if ml == levels[0] else HUB)
    for label, stat, ml, rev in UTILITY:
        yield row("Yellow", f"Topaz of {label}", ml, stat, "Bool", 1, rev)
    for ml, value in ((1, 10), (4, 20), (8, 30)):
        yield row("Yellow", f"Topaz of Striding {value}%", ml, "Speed", "Enhancement", str(value),
                  738458 if ml == 1 else HUB)
    for ml, value, rev in ((12, 5, 738463), (16, 10, 738461), (20, 15, 738462)):
        color, stone = row("Yellow", f"Topaz of Swiftness {value}%", ml, "Swiftness", "Enhancement", str(value), rev)
        if ml < 20:
            stone["affixes"].append({"name": "Melee Alacrity", "type": "Enhancement", "value": f"{value}%"})
        yield color, stone

    # Numeric effects from the standard table (717357). Protection (682708)
    # grants Deflection AC. Proof (706283/474480) affects disease/poison
    # saves; no immunity or flat damage resistance is derived here.
    hub_url = "https://ddowiki.com/page/Augment_Slot"
    for ml, value in zip((*LEVELS, 36), (*RESISTANCE, 12), strict=True):
        yield "Blue", {"name": f"Sapphire of Protection +{value}", "ml": ml, "wiki_url": hub_url,
                       "affixes": [{"name": "Armor Class", "type": "Deflection", "value": str(value)}]}
    for stat in ("Proof Against Disease", "Proof Against Poison"):
        for ml, value in zip((4, 8, 12, 16, 20), (3, 4, 5, 6, 8), strict=True):
            yield "Yellow", {"name": f"Topaz of {stat} +{value}", "ml": ml, "wiki_url": hub_url,
                             "affixes": [{"name": stat, "type": "Enhancement", "value": str(value)}]}
    yield from elemental_resistance_choices()


def elemental_resistance_choices():
    """Augment Slot 717357 and Elemental Resistance 705153, flat Enhancement points."""
    for element in ("Acid", "Cold", "Electric", "Fire", "Sonic"):
        stat = element + " Resistance"
        for ml, value in zip((*LEVELS, 36), range(5, 51, 5), strict=True):
            stone = {
                "name": f"Topaz of {stat} {value}", "ml": ml,
                "wiki_url": "https://ddowiki.com/page/Augment_Slot",
                "affixes": [{"name": stat, "type": "Enhancement", "value": str(value)}],
            }
            # Both ML36 infoboxes name this vendor (ml36-augment-tier.md).
            if ml == 36 and element in ("Fire", "Sonic"):
                stone["quests"] = ["Randall Lyric (Gravenhollow)"]
            yield "Yellow", stone


def apply(catalog, records=None):
    groups = {}
    for color, stone in choices() if records is None else records:
        groups.setdefault(color, {})[stone["name"]] = stone
    for color, owned in groups.items():
        menu = catalog.setdefault(color + " Augment Slot", {"*": []})
        by_name = {stone["name"]: stone for stone in menu["*"]}
        by_name.update(owned)
        menu["*"] = [by_name[name] for name in sorted(by_name)]
