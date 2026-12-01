"""Individually verified Shadowfell and Gianthold one-of menus. See docs/wiki-evidence/shadowfell-and-gianthold-rolls.md."""

KIT = "One of the following bonuses"
MANACLES = "One of the following"
ABILITY = "One of the following ability bonuses"
SKILLS = ("Balance", "Disable Device", "Hide", "Jump", "Move Silently", "Open Lock",
          "Perform", "Repair", "Swim", "Tumble")


def option(stat, kind, value):
    return {"affixes": [{"name": stat, "type": kind, "value": str(value)}]}


def apply(catalog):
    for ml in (14, 15, 16, 25, 26, 27):
        heroic = ml < 20
        rating, skill, hp = (6, 13, 30) if heroic else (10, 20, 50)
        name = f"Skullduggery Kit (level {ml})"
        kit = [option("Armor Class", "Deflection", rating),
               option("Dodge", "Enhancement", f"{rating}%"),
               option("False Life", "Enhancement", hp), option("Seeker", "Enhancement", rating)]
        kit.extend(option(stat, "Competence", skill) for stat in SKILLS)
        kit.append({"roll_name": "Speed", "affixes": [
            {"name": stat, "type": "Enhancement", "value": f"{value}%"}
            for stat, value in (("Movement Speed", 30), ("Melee Alacrity", rating), ("Ranged Alacrity", rating))]})
        catalog.setdefault(KIT, {})[name] = sorted(kit, key=lambda row: row.get("roll_name") or row["affixes"][0]["name"])

        resistance, ac, ability, fort = (30, 8, 6, 105) if heroic else (45, 11, 9, 120)
        manacles = [option(f"{element} Resistance", "Enhancement", resistance)
                    for element in ("Acid", "Cold", "Electric", "Fire", "Sonic")]
        manacles.extend(option(stat, "Enhancement", ability) for stat in ("Constitution", "Dexterity", "Strength"))
        manacles.extend([option("Armor Class", "Armor", ac), option("Fortification", "Enhancement", f"{fort}%")])
        catalog[MANACLES][f"Prisoner's Manacles (level {ml})"] = sorted(manacles, key=lambda row: row["affixes"][0]["name"])

    for host, stats in (
        ("Helm of the Black Dragon", ("Constitution", "Dexterity", "Strength")),
        ("Helm of the White Dragon", ("Constitution", "Dexterity", "Strength")),
        ("Helm of the Blue Dragon", ("Charisma", "Intelligence", "Wisdom")),
        ("Intricate Field Optics", ("Charisma", "Intelligence", "Wisdom")),
    ):
        for ml in (23, 24, 25):
            catalog[ABILITY][f"{host} (level {ml})"] = [
                option(stat, kind, value) for stat in stats for kind, value in (("Enhancement", 8), ("Insight", 3))
            ]
    for label in (MANACLES, ABILITY):
        catalog[label] = dict(sorted(catalog[label].items()))
