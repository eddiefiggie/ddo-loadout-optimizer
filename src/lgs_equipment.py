"""Wiki-owned Material Dominion equipment Guards, one per focus and altar."""

from src.lgs_weapon import ALTARS

# Individual equipment augment tooltips, grouped by guard and altar tier.
GUARDS = {
    "Lightning Guard": ("electric", (737265, 737301, 737337)),
    "Acid Guard": ("acid", (737271, 737307, 737343)),
    "Fire Guard": ("fire", (737277, 737313, 737349)),
    "Ice Guard": ("cold", (737295, 737331, 737367)),
    "Evil Guard": ("evil", (737283, 737319, 737355)),
    "Good Guard": ("good", (737289, 737325, 737361)),
}


# Picker positions in .36, before the builder canonicalizes resistance labels.
# These offsets preserve application order and do not encode game mechanics.
PICKER_POSITIONS = {1: (0, 6, 10, 14, 16, 18), 2: (0, 2, 6, 9, 11, 18),
                    3: (0, 3, 7, 10, 12, 18)}


def guard_records(tier):
    index = tier - 1
    dice = (10, 14, 15)[index]
    return [{
        "name": name,
        "item_class": "accessory",
        "tier": tier,
        "tier_key": f"T{tier} (Equipment)",
        "ml": None,
        "affixes": [{"stat": name, "bonus_type": "Bool", "value": 1, "unit": "flat"}],
        "source_stations": ["Legendary Altar of " + (
            "Subjugation" if tier == 3 and name == "Good Guard" else ALTARS[tier])],
        "effect_detail": f"{name}: chance to deal {dice}d6 {damage} damage when hit",
        "wiki_url": f"https://ddowiki.com/?oldid={revisions[index]}",
    } for name, (damage, revisions) in GUARDS.items()]
