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
        host = f"Fell Shiv (level {ml})"
        yield GENERAL, host, shiv + [option("Doublestrike", "Enhancement", "6%"), riposte(3, 3, 6)]
        tactics = [option(stat, "Enhancement", 10) for stat in ("Stunning", "Shatter", "Vertigo")]
        tactics.append({**option("Tendon Slice (on hit)", "Bool", 1), "choice_name": "Tendon Slice",
                        "effect_detail": "10% chance to Hamstring on damaging attacks."})
        yield "One of the following tactics bonuses", host, tactics

    for ml in (17, 18, 19, 26, 27, 28):
        # Canonical HP priority uses the False Life stat with the separate Vitality bucket.
        epic = ml >= 20
        shield = [option("False Life", "Vitality", 35 if epic else 20),
                  riposte(4 if epic else 2, 3 if epic else 2, 7 if epic else 4)]
        shield.append({"roll_name": "Deathblock", "affixes": [
            {"name": "Deathblock", "type": "Bool", "value": 1},
            {"name": "Negative Energy Absorption", "type": "Enhancement", "value": "21%" if epic else "12%"}]})
        for label, damage in (("Axeblock", "slashing"), ("Hammerblock", "bludgeoning"), ("Spearblock", "piercing")):
            shield.append({**option(f"{label} (Shield of Morning)", "Bool", 1), "choice_name": label, "effect_detail":
                           f"Reduces incoming {damage} damage by {14 if epic else 8}. "
                           "Ranks presence only. Numeric floors do not measure damage reduction."})
        if epic:
            shield.append(combat_mastery(4))
        yield GENERAL, f"Shield of Morning (level {ml})", shield

    yield GENERAL, "Stone Heart", [option(stat, "Enhancement", 8) for stat in
                                  ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom")]
    yield GENERAL, "Rahl's Might", presences(("Axiomatic", "Bleed", "Force", "Shock"))
    yield "One of the following effects", "Star of Day", [
        {**option(label, "Bool", 1), "effect_detail": detail}
        for label, detail in (
            ("Fiery Detonation", "Confirmed natural 20: 15d6 area fire damage, DC 39 for half."),
            ("Radiance (enchantment)", "On critical hit: +4d6 light damage and blinds."))]
    yield GENERAL, "Star of Day", presences(("Disruption", "Flaming Burst", "Greater Good", "Holy Burst"))
    yield GENERAL, "Sacrificial Dagger", presences(tuple(f"{stat} Poison, Virulent" for stat in
                                                         ("Constitution", "Dexterity", "Strength")))
    yield "One of the following ability bonuses", "The Changestone", [
        option(stat, "Enhancement", 13) for stat in
        ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom")]
    yield "One of the following bonuses", "The Changestone", [
        option("Doublestrike", "Enhancement", "15%"), option("Doubleshot", "Enhancement", "8%"),
        option("Accuracy", "Competence", 21)]
    yield "One of the following effects", "The Changestone", [
        option("Seeker", "Enhancement", 13), option("Deadly", "Competence", 11),
        {"roll_name": "Deception", "affixes": [
            {"name": "Deception", "type": "Enhancement", "value": "11"},
            {"name": "Sneak Attack Damage", "type": "Enhancement", "value": "17"}]}]
    speed = {"roll_name": "Speed", "affixes": [
        {"name": stat, "type": "Enhancement", "value": f"{value}%"}
        for stat, value in (("Movement Speed", 30), ("Melee Alacrity", 15), ("Ranged Alacrity", 15))]}
    yield GENERAL, "The Changestone", [speed, option("Accuracy", "Insight", 10), option("Deadly", "Insight", 5)]


def belashyrra_combinations(catalog, receipt):
    """One draw from five bundles, Item:Belashyrra%27s_Cleansed_Scepter revision 690948."""
    host = "Belashyrra's Cleansed Scepter"
    pool = catalog["One of the following combinations"]
    if (receipt.get("revid"), receipt.get("ml"), receipt.get("type"), receipt.get("slot")) != (
            690948, 16, "Light Hammers", "Weapon") or host in pool or "*" in pool:
        raise ValueError("Changed Belashyrra host receipt or duplicate combination pool")

    def grant(name, kind, value):
        return {"name": name, "type": kind, "value": value}

    implement = grant("Universal Spell Power", "Implement", "15")
    printed = [
        [implement.copy(), grant("Radiance", "Equipment", "84"), grant("Greater Regeneration", "Bool", 1)],
        [implement.copy(), grant("Fire Spell Power", "Equipment", "84"), grant("Fire Lore", "Equipment", "15")],
        [implement.copy(), grant("Cold Spell Power", "Equipment", "84"), grant("Cold Lore", "Equipment", "15")],
        [grant("Evocation Focus", "Equipment", "2"), grant("Kinetic Lore", "Equipment", "15")],
        [grant("Necromancy Focus", "Equipment", "2"), grant("Negative Lore", "Equipment", "15")],
    ]
    # Persisted choice indices put the two school-focus bundles first.
    pool[host] = [{"affixes": printed[i]} for i in (3, 4, 0, 1, 2)]


def apply(catalog):
    for label, host, options in menus():
        pool = catalog[label]
        pool[host] = sorted(pool.get(host, []) + options,
                            key=lambda row: (row.get("roll_name") or row["affixes"][0]["name"], row["affixes"][0].get("type", "")))
    catalog[GENERAL] = dict(sorted(catalog[GENERAL].items()))

def reviewed_presence_choices():
    """Exact item revisions for one selectable named effect in each base menu."""
    for family, pool, kind, slot, choices in (
        ("Fell Shiv", GENERAL, "Daggers", "Weapon",
         ((25, 671200, "Ghostbane"), (26, 671202, "Ghostbane"), (27, 671205, "Ghostbane"))),
        ("Master's Riposte", "One of the following effects", "Long Swords", "Weapon",
         ((17, 649562, "Vorpal"), (18, 649563, "Vorpal"), (19, 649559, "Vorpal"),
          (26, 649571, "Greater Vorpal"), (27, 649573, "Greater Vorpal"), (28, 650045, "Greater Vorpal"))),
        ("Shield of Morning", GENERAL, "Small shields", "Offhand",
         ((17, 649744, "Bashing"), (18, 649742, "Bashing"), (19, 649753, "Bashing"),
          (26, 649754, "Bashing"), (27, 649756, "Bashing"), (28, 649757, "Bashing"))),
        ("Prison Break", GENERAL, "Dwarven War Axes", "Weapon",
         ((25, 649591, "Improved Vorpal"), (26, 649597, "Improved Vorpal"), (27, 649592, "Improved Vorpal"))),
    ):
        for ml, revision, label in choices:
            yield pool, f"{family} (level {ml})", ml, kind, slot, revision, label
    yield GENERAL, "Rahl's Might", 18, "Quarterstaffs", "Weapon", 678008, "Impact"
    # Retain only the existing named presence; no weapon dice or proc is scored.
    yield RANDOM, "Dream Edge", 18, "Kamas", "Weapon", 722354, "Vorpal"


def apply_reviewed_presence_choices(catalog, items):
    for pool, host, ml, kind, slot, revision, label in reviewed_presence_choices():
        receipt = items.get(host, {})
        if tuple(receipt.get(k) for k in ("ml", "type", "slot", "revid")) != (ml, kind, slot, revision):
            raise ValueError(f"{host}: changed item receipt for {label}")
        if "*" in catalog[pool]:
            raise ValueError(f"{host}: wildcard conflicts with the verified item menu")
        options = catalog[pool].setdefault(host, [])
        if any(row.get("roll_name") == label or any(a.get("name") == label for a in row["affixes"])
               for row in options):
            raise ValueError(f"{host}: duplicate {label} choice")
        options.extend(presences([label]))
