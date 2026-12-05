"""Colorless menu from Augment Slot rev 717357, Common augments rev 596231 and named receipts."""
from src import ml36_stones


ABILITY_TIERS = ((1, 1), (4, 3), (8, 5), (12, 6), (16, 8), (20, 9), (24, 11), (28, 12), (32, 14))
SKILL_TIERS = ((4, 5), (8, 10), (12, 13), (16, 15), (20, 17), (24, 18), (28, 19), (32, 20))
DIAMOND_RECEIPTS = {
    "Diamond of Balance +5": 736867,
    "Diamond of Spot +20": 737076,
    "Diamond of Intelligence +14": 736982,
    "Diamond of Exceptional Intelligence +1": 736937,
    "Diamond of Insightful Intelligence +5": 736976,
}
FESTIVE = {
    "Charisma": 736940, "Constitution": 736941, "Dexterity": 736942,
    "Intelligence": 736943, "Strength": 736944, "Wisdom": 736945,
}
NAMED = (
    ("Clearwater Diamond", 1, 736855, "1 Positive Healing every minute", "Bool", 1),
    ("The Master's Gift", 1, 736621, "Heroic Inspiration", "Bool", 1),
    ("Diamond of Vitality +20", 11, 735367, "False Life", "Vitality", "20"),
    ("Globe of Imperial Blood", 14, 737260, "Well Rounded", "Enhancement", "3"),
    ("Globe of True Imperial Blood", 25, 737261, "Well Rounded", "Exceptional", "1"),
    ("Globe of Cursed Blood", 30, 737259, "Well Rounded", "Enhancement", "8"),
    ("Essence of the Epic Litany of the Dead", 30, 737227, "Well Rounded", "Profane", "2"),
    ("Ravil's Book of Recipes", 18, 737801, "False Life", "Vitality", "29"),
    ("Ravil's Book of Legendary Recipes", 32, 737800, "False Life", "Vitality", "48"),
)


def choices():
    from src.membership import build_augment_set_defs

    def stone(name, ml, rev, stat, kind, value):
        return {"name": name, "ml": ml, "wiki_url": f"https://ddowiki.com/?oldid={rev}",
                "affixes": [{"name": stat, "type": kind, "value": value}]}

    for stat in ml36_stones.DIAMONDS:
        ability = stat in ml36_stones.ABILITIES
        for ml, value in ABILITY_TIERS if ability else SKILL_TIERS:
            name = f"Diamond of {stat} +{value}"
            yield stone(name, ml, DIAMOND_RECEIPTS.get(name, 717357), stat,
                        "Enhancement" if ability else "Competence", str(value))
        if ability:
            for label, ml, value, kind in (("Exceptional", 20, 1, "Exceptional"), ("Insightful", 24, 5, "Insight")):
                name = f"Diamond of {label} {stat} +{value}"
                yield stone(name, ml, DIAMOND_RECEIPTS.get(name, 717357), stat, kind, str(value))
            yield stone(f"Diamond of Festive {stat} +2", 22, FESTIVE[stat], stat, "Festive", "2")

    for record in NAMED:
        yield stone(*record)
    for name in build_augment_set_defs():
        yield {"name": f"Set Augment: {name}", "set": name, "ml": 30,
               "quests": ["Cauldron of Cadence"], "wiki_url": "https://ddowiki.com/page/Augment_Slot/Set_Augment"}


def apply(catalog):
    menu = catalog.setdefault("Colorless Augment Slot", {"*": []})
    owned = {row["name"]: row for row in choices()}
    combined = {row["name"]: row for row in menu["*"]}
    combined.update(owned)
    menu["*"] = [combined[name] for name in sorted(combined)]
