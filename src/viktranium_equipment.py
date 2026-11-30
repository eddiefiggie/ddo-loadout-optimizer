"""Recipe-table revision 720728. Emit native menu shapes for the existing atomic builder."""
from collections import defaultdict

from src.viktranium_recipes import CHANNELS, RECIPE, insert_source

STAFF_MENUS = ("Dolorous (Weapon) (quarterstaff)", "Melancholic (Weapon) (quarterstaff)")


def recipe_menus():
    menus = defaultdict(dict)

    def put(key, name, tier, grants, wicked=False, source=RECIPE):
        menus[key][name] = dict(name=name, ml=(8, 34)[tier], wiki_url=source,
                                quests=["Wicked Viktranium Experiment Crafting"] if wicked else [],
                                affixes=[dict(name=stat, type=bonus, value=value)
                                         for stat, bonus, value in grants])

    def pair(key, name, rows, *, shared=False):
        for tier, label in enumerate(("heroic", "legendary")):
            title = f"{name} ({label})"
            grants = [(stat, bonus, values[tier]) for stat, bonus, *values in rows]
            put(key, title, tier, grants)
            if shared:
                put(key + " (quarterstaff)", title, tier, grants)

    def presence(stat):
        return stat, "Bool", 1, 1

    mel, dol = "Melancholic (Armor)", "Dolorous (Armor)"
    pair(mel, "Melancholic Device", [presence("Deathblock"), presence("Ghostly")])
    pair(mel, "Melancholic Booster", [("Universal Spell Lore", "Exceptional", "3%", "5%")])
    pair(mel, "Melancholic Plating", [("Fortification", "Enhancement", "70%", "160%")])
    pair(mel, "Melancholic Converter", [(stat, bonus, 19, 61) for stat, bonus in
         (("Healing Amplification", "Competence"), ("Repair Amplification", "Enhancement"),
          ("Negative Amplification", "Profane"))])
    pair(dol, "Dolorous Invigorator", [(s, "Profane", 1, 2) for s in
         ("Spell Focus Mastery", "Combat Mastery", "Assassinate")])
    pair(dol, "Dolorous Silencer", [("Sneak Attack Dice", "Profane", 1, 2)])
    pair(dol, "Dolorous Voidwheel", [("Universal Spell Power", "Exceptional", 5, 15)])
    mel, dol = "Melancholic (Weapon)", "Dolorous (Weapon)"
    for effect, grants in (("Flames", ["Adamantine", "Fiery"]), ("Chill", ["Cold Iron", "Chilling"]),
                           ("Sparks", ["Silver", "Electrifying"]), ("Acid", ["Byeshk", "Crystal", "Acidic"])):
        pair(mel, "Melancholic " + effect, [presence(s) for s in grants], shared=True)
    pair(mel, "Melancholic Arcana", [("Potency", "Equipment", 41, 111)])
    pair(mel, "Melancholic Shadows", [("Magical Efficiency", "Enhancement", "5%", "10%")])
    pair(mel, "Melancholic Dimlight", [("Spell Penetration", "Equipment", 5, 9)])
    pair(dol, "Dolorous Focus", [("Spell Focus Mastery", "Equipment", 2, 5)])
    for element, channel in (("Acid", "Corrosion"), ("Cold", "Glaciation"), ("Electric", "Magnetism"),
                             ("Fire", "Combustion"), ("Force", "Impulse"), ("Light", "Radiance"),
                             ("Negative", "Nullification"), ("Positive", "Devotion"),
                             ("Repair", "Reconstruction"), ("Sonic", "Resonance")):
        pair(dol, "Dolorous Arcana: " + element, [(channel, "Insight", 35, 79)], shared=True)
    for name, alignment, proc, attune in (("Acid", "Evil", "Corroding", "Earth"),
                                          ("Chill", "Chaotic", "Freezing", "Water"),
                                          ("Flames", "Good", "Flaming", "Fire"),
                                          ("Sparks", "Lawful", "Jolting", "Air")):
        for key in (dol, dol + " (quarterstaff)"):
            put(key, f"Dolorous {name} (legendary)", 1,
                [(alignment + " Aligned", "Bool", 1), ("Alchemical " + attune + " Attunement", "Bool", 1)])
            # Corroding ranks its on-crit dice count only when explicitly targeted.
            heroic_proc = (proc, "Untyped", 6) if name == "Acid" else (proc, "Bool", 1)
            put(key, f"Dolorous {name} (heroic)", 0, [(alignment + " Aligned", "Bool", 1), heroic_proc],
                source=insert_source(737122) if name == "Acid" else RECIPE)
    for key, effect, tier, revision in ((mel, "Arcana", 0, 737644), (mel, "Arcana", 1, 737645),
                                        (mel, "Dimlight", 0, 737662), (mel, "Dimlight", 1, 737663),
                                        (dol, "Focus", 0, 737161)):
        name = f"{key.split()[0]} {effect} ({('heroic', 'legendary')[tier]})"
        base = menus[key][name]
        extra = ("Universal Spell Lore", "Exceptional", "2%") if key == dol else (
            "Spell Focus Mastery", "Exceptional", (1, 2)[tier])
        grants = [extra, ("Universal Spell Power", "Implement", (4, 15)[tier])]
        put(key + " (quarterstaff)", name, tier, grants + [
            (a["name"], a["type"], a["value"]) for a in base["affixes"]], source=insert_source(revision))
    for key in (dol, dol + " (quarterstaff)"):
        put(key, "Dolorous Dimlight", 1, [("Legendary Steam", "Bool", 1)])
        curse = "Your attacks and offensive spells have a chance to apply a Curse that deals significant Untyped damage over time."
        put(key, "Dolorous Shadows", 1, [(curse, "Bool", 1)])
    acc, weapon = "Woeful (Accessory)", "Woeful (Weapon)"
    for name, stat, bonus, h, l in (("Resistance", "Resistance", "Resistance", 4, 12),
                                     ("Wizardry", "Wizardry", "Enhancement", 96, 310),
                                     ("Armor Piercing", "Armor-Piercing", "Enhancement", "8%", "23%"),
                                     ("Profane DCs", "Spell Focus Mastery", "Profane", 1, 2),
                                     ("Sacred DCs", "Spell Focus Mastery", "Sacred", 1, 2)):
        pair(acc, "Woeful " + name, [(stat, bonus, h, l)])
    for tier, label, revision in ((0, "heroic", 738489), (1, "legendary", 738490)):
        put(acc, f"Woeful Enhanced Ghostly ({label})", tier, [
            ("Enhanced Ghostly", "Bool", 1), ("Hide", "Enhancement", 5),
            ("Move Silently", "Enhancement", 5)], source=insert_source(revision))
    pair(acc, "Woeful Relentless Fury", [presence("Relentless Fury")])
    for element, channel in CHANNELS.items():
        put(acc, f"Woeful: {element} Spell Crit Chance", 1,
                [(channel + " Lore", "Equipment", "23%")], wicked=True,
                source=insert_source(738515) if element == "Force" else RECIPE)
    put(acc, "Woeful: Quality Seeker", 1, [("Seeker", "Quality", 3)], wicked=True)
    put(acc, "Woeful: Quality Spell Focus Mastery", 1, [("Spell Focus Mastery", "Quality", 2)], wicked=True)
    for name, proc, revision in (("Acid", "Legendary Dust", 738481), ("Chill", "Legendary Ice", 738485),
                       ("Dimlight", "Legendary Affirmation", 738486), ("Flames", "Legendary Ash", 738491),
                       ("Sparks", "Legendary Vacuum", 738506), ("Shadows",
                        "Your attacks and offensive spells have a chance to reduce enemy Physical and Magical Resistance Rating.", 738505)):
        put(weapon, "Woeful " + name, 1, [(proc, "Bool", 1)], source=insert_source(revision))
    put(weapon, "Woeful: Exceptional Spell Focus Mastery", 1, [("Spell Focus Mastery", "Exceptional", 2)], wicked=True)
    put(weapon, "Woeful Shadow", 1, [("Doublestrike", "Profane", "3%"), ("Doubleshot", "Profane", "3%"),
        ("Melee Alacrity", "Enhancement", "15%"), ("Ranged Alacrity", "Enhancement", "20%")], wicked=True)
    for effect, proc in (("Salt", "Legendary Salt"), ("Magma", "Dripping with Magma"), ("Frostbite", "Bitter Frostbite"),
                         ("Lightning", "Lightning Lash"), ("Acidburn", "Lingering Acidic Burn"),
                         ("Echoes", "Rupturing Echo"), ("Venom", "Grip of Venom"), ("Energy", "Rippling Energy")):
        put(weapon, "Woeful " + effect, 1, [(proc, "Bool", 1)], wicked=True)
    return menus


def with_wiki_menus(catalog):
    """Merge by identity before quarterstaff deduplication; never mutate the source catalog."""
    result = dict(catalog)
    menus = recipe_menus()
    for key, owned in menus.items():
        combined = {o["name"]: o for o in catalog.get(key, {}).get("*", [])}
        if key in STAFF_MENUS:
            # Only the Implement magnitude still comes from the historical option.
            # Its presence and all other grants are explicit in the recipe table.
            base = menus[key.removesuffix(" (quarterstaff)")]
            for name in base.keys() - owned.keys():
                if name not in combined:
                    raise ValueError(f"Missing historical Implement grant for {key}: {name}")
                option = combined[name]
                tier = int(option["ml"] >= 30)
                implement, = [a for a in option["affixes"] if a["type"] == "Implement"]
                if key.startswith("Dolorous"):
                    extra = dict(name="Universal Spell Lore", type="Exceptional", value=("2%", "5%")[tier])
                else:
                    extra = dict(name="Spell Focus Mastery", type="Exceptional", value=(1, 2)[tier])
                combined[name] = dict(option, affixes=[extra, implement, *base[name]["affixes"]])
        combined.update(owned)
        # Historic relocation appended these two entries after the ordinary menu.
        tail = ("Woeful: Quality Spell Focus Mastery", "Woeful: Strength of Purpose")
        order = sorted(combined, key=lambda name: (name in tail, name))
        result[key] = {"*": [combined[n] for n in order]}
    return result
