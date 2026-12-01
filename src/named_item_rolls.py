"""Verified projections of individual random drop effects, see named-item-rolls.md."""

from src.ability_defense_tactics_rolls import combat_mastery
from src.spell_focus import GOOD_LUCK_TARGETS, SAVES
from src.shadowfell_weapon_rolls import riposte
from src.shadowfell_gianthold_rolls import option

GENERAL = "One of the following"
RANDOM = "Random effect"


def presences(names):
    return [{"affixes": [{"name": name, "type": "Bool", "value": 1}]} for name in names]


def menus():
    dream = presences((
        "Banishing", "Cursespewing", "Destruction", "Elf Bane", "Feather Falling", "Gnoll Bane",
        "Greater Goblinoid Bane", "Greater Lawful Outsider Bane", "Greater Monstrous Humanoid Bane",
        "Lesser Dwarf Bane", "Lesser Evil Outsider Bane", "Lesser Goblinoid Bane", "Lesser Reptilian Bane",
        "Metalline", "Paralyzing", "Plant Slaying", "Shattermantle", "Smiting", "Telekinetic",
        "Underwater Action", "Vicious",
    ))
    dream.extend(option(f"{element} Absorption", "Enhancement", "20%")
                 for element in ("Acid", "Cold", "Electric", "Fire"))
    dream.extend((option("Armor Class", "Armor", 8), option("Armor Class", "Natural", 4),
                  option("Healing Amplification", "Competence", 60), option("Melee Alacrity", "Enhancement", "10%")))
    for name, targets, bonus_type, value in (
        ("Resistance", SAVES, "Resistance", 5),
        ("Good Luck", GOOD_LUCK_TARGETS, "Luck", 2),
        ("Parrying", ["Armor Class", *SAVES], "Insight", 1),
    ):
        dream.append({"roll_name": name, "affixes": [
            {"name": stat, "type": bonus_type, "value": str(value)} for stat in targets]})
    yield RANDOM, "Dream Edge", dream

    for ml in (25, 26, 27):
        shiv = presences(("Feeding", "Heartseeker", "Humanoid Bane", "Improved Disruption",
                          "Improved Smiting", "Natural Bane"))
        yield GENERAL, f"Fell Shiv (level {ml})", shiv + [option("Doublestrike", "Enhancement", "6%"), riposte(3, 3, 6)]

    for ml in (17, 18, 19, 26, 27, 28):
        # Canonical HP priority uses the False Life stat with the separate Vitality bucket.
        epic = ml >= 20
        shield = [option("False Life", "Vitality", 35 if epic else 20),
                  riposte(4 if epic else 2, 3 if epic else 2, 7 if epic else 4)]
        shield.append({"roll_name": "Deathblock", "affixes": [
            {"name": "Deathblock", "type": "Bool", "value": 1},
            {"name": "Negative Energy Absorption", "type": "Enhancement", "value": "21%" if epic else "12%"}]})
        if epic:
            shield.append(combat_mastery(4))
        yield GENERAL, f"Shield of Morning (level {ml})", shield

    yield GENERAL, "Stone Heart", [option(stat, "Enhancement", 8) for stat in
                                  ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom")]
    yield GENERAL, "Rahl's Might", presences(("Axiomatic", "Bleed", "Force", "Shock"))
    yield GENERAL, "Star of Day", presences(("Disruption", "Flaming Burst", "Greater Good", "Holy Burst"))
    yield GENERAL, "Sacrificial Dagger", presences(tuple(f"{stat} Poison, Virulent" for stat in
                                                         ("Constitution", "Dexterity", "Strength")))
    yield "One of the following ability bonuses", "The Changestone", [
        option(stat, "Enhancement", 13) for stat in
        ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom")]
    yield "One of the following bonuses", "The Changestone", [
        option("Doublestrike", "Enhancement", "15%"), option("Doubleshot", "Enhancement", "8%"),
        option("Accuracy", "Competence", 21)]
    yield GENERAL, "The Changestone", [option("Accuracy", "Insight", 10), option("Deadly", "Insight", 5)]


def apply(catalog):
    for label, host, options in menus():
        pool = catalog[label]
        pool[host] = sorted(pool.get(host, []) + options,
                            key=lambda row: (row.get("roll_name") or row["affixes"][0]["name"], row["affixes"][0].get("type", "")))
    catalog[GENERAL] = dict(sorted(catalog[GENERAL].items()))
