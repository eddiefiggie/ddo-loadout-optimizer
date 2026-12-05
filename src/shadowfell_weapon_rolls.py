"""Source-backed single-effect weapon rolls; compound and ambiguous outcomes stay upstream."""

GENERAL = "One of the following"
EFFECTS = "One of the following effects"
ELEMENTS = ("Acid", "Flaming", "Frost", "Shock")
ALIGNED = ("Anarchic", "Axiomatic")
BASE = ELEMENTS + ALIGNED + ("Poison", "Shrieking")
BURSTS = ("Acid Burst", "Flaming Burst", "Icy Burst", "Shocking Burst")
MAGISTRATE = ("Feeding", "Ghostbane", "Humanoid Bane", "Natural Bane", "Ribcracker")


def verified_options(host, ml):
    epic = ml >= 20
    numeric = []
    if host == "Master's Riposte":
        effects = BASE + ("Eldritch", "Holy")
        if ml != 28:  # ML28 Solar tooltip has an unresolved template error.
            effects += ("Solar",)
        if epic:
            effects += ("Greater Banishing",)
        else:
            effects += ("Banishing", "Holy Burst", "Improved Roaring")
            numeric.append(("Seeker", "8"))
    elif host == "Prison Break":
        effects = BASE
        if epic:
            effects += ("Eldritch", "Holy", "Improved Banishing", "Solar")
        else:
            effects += BURSTS
            numeric.append(("Seeker", "4"))
    elif host == "Magistrate's Scepter":
        effects = MAGISTRATE + (("Greater Disruption", "Greater Smiting") if epic else ("Improved Destruction",))
        numeric.append(("Doublestrike", "8%" if epic else "5%"))
    else:
        raise ValueError(host)
    affixes = [{"name": name, "type": "Bool", "value": 1} for name in effects]
    affixes.extend({"name": stat, "type": "Enhancement", "value": value} for stat, value in numeric)
    return [{"affixes": [affix]} for affix in affixes]


def riposte(ac, saves, dice):
    return {"roll_name": "Riposte", "effect_detail": f"{dice}d4 retaliation when missed",
            "affixes": [{"name": stat, "type": "Insight", "value": str(value)}
                        for stat, value in (("Armor Class", ac), ("Fortitude Save", saves),
                                            ("Reflex Save", saves), ("Will Save", saves))]}


def apply(catalog):
    for host, label, levels in (
        ("Master's Riposte", EFFECTS, (17, 18, 19, 26, 27, 28)),
        ("Prison Break", GENERAL, (14, 15, 16, 25, 26, 27)),
        ("Magistrate's Scepter", GENERAL, (17, 18, 19, 26, 27, 28)),
    ):
        pool = catalog[label]
        for ml in levels:
            title = f"{host} (level {ml})"
            options = pool.get(title, []) + verified_options(host, ml)
            if host == "Magistrate's Scepter":
                epic = ml >= 20
                options.append(riposte(4 if epic else 3, 4 if epic else 2, 8 if epic else 5))
            pool[title] = sorted(options, key=lambda row: row.get("roll_name") or row["affixes"][0]["name"])
        catalog[label] = dict(sorted(pool.items()))
