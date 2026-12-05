"""Single-stat drop rolls checked against the individual item tooltips, November 30."""

from src.spell_focus import TACTICS as TACTICAL_STATS
from src.shadowfell_gianthold_rolls import ABILITY, option

GENERAL = "One of the following"
TACTICS = "One of the following tactics bonuses"
ABILITIES = {
    "Embrace of the Spider Queen": ("Constitution", "Strength"),
    "Hide of the Goristro": ("Constitution", "Dexterity", "Strength"),
    "Planar Focus of Erudition": ("Charisma", "Intelligence", "Wisdom"),
    "Planar Focus of Prowess": ("Constitution", "Dexterity", "Strength"),
    "Planar Focus of Subterfuge": ("Dexterity", "Intelligence", "Wisdom"),
    "Seal of House Dun'Robar": ("Constitution", "Strength"),
    "Seal of House Szind": ("Charisma", "Intelligence"),
    "Seal of House Avithoul": ("Dexterity", "Wisdom"),
    "Spider-spun Caparison": ("Dexterity", "Wisdom"),
    "Spidersilk Robes": ("Charisma", "Intelligence"),
    "Terrorweb Chitin Breastplate": ("Constitution", "Strength", "Wisdom"),
}
WEAPON_NAMES = ("Drow Dagger", "Drow Greataxe", "Drow Khopesh", "Drow Light Mace",
                "Drow Longsword", "Drow Maul", "Drow Quarterstaff", "Drow Rapier",
                "Drow Scimitar", "Drow Shortsword", "Drow Warhammer", "Duergar Waraxe")


def combat_mastery(value):
    return {"roll_name": "Combat Mastery", "affixes": [
        {"name": stat, "type": "Insight", "value": str(value)} for stat in TACTICAL_STATS]}


def apply(catalog):
    ability_pool = catalog.setdefault(ABILITY, {})
    general = catalog[GENERAL]
    for name, stats in ABILITIES.items():
        pool = general if name == "Seal of House Avithoul" else ability_pool
        enhancement, insight = (7, 2) if name.startswith("Seal of House ") else (8, 3)
        pool[name] = [option(stat, kind, value) for stat in stats
                      for kind, value in (("Enhancement", enhancement), ("Insight", insight))]

    elements = ("Acid", "Cold", "Electric", "Fire", "Sonic")
    for ml, rating in ((14, 25), (15, 25), (16, 30), (25, 40), (26, 40), (27, 45)):
        general[f"Shade's Hood (level {ml})"] = [
            option(f"{element} Resistance", "Enhancement", rating) for element in elements]
    for ml in (26, 27, 28):
        boots = [option(f"{element} Resistance", "Enhancement", 40) for element in elements]
        boots.extend(option(stat, "Enhancement", 8) for stat in ("Constitution", "Dexterity", "Strength"))
        boots.extend((option("Armor Class", "Armor", 10), option("Fortification", "Enhancement", "115%")))
        general[f"Goatskin Boots (level {ml})"] = sorted(boots, key=lambda row: row["affixes"][0]["name"])

    hosts = [f"{weapon} of the Weapon Master" for weapon in WEAPON_NAMES]
    for name in [*hosts, "Seal of House Dun'Robar", "Hide of the Goristro"]:
        pool = catalog.setdefault(TACTICS, {}) if name == "Hide of the Goristro" else general
        options = [option(stat, "Enhancement", 10) for stat in ("Shatter", "Stunning", "Vertigo")]
        detail = ("Tendon Slice +10 (linked Hamstring effect; chance unverified)." if name == "Hide of the Goristro"
                  else "10% chance to Hamstring on damaging attacks.")
        options.append({**option("Tendon Slice (on hit)", "Bool", 1),
                        "choice_name": "Tendon Slice", "effect_detail": detail + " Ranks presence only. Adds no duration or stacked proc chance."})
        if name != "Hide of the Goristro":
            options.append(combat_mastery(5))
        pool[name] = sorted(options, key=lambda row: row.get("roll_name") or row["affixes"][0]["name"])
