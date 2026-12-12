"""Fixed main/off-hand inscriptions, Item:Null,_the_Darkness_Without revision 690666."""

NAME = "Null, the Darkness Without"


def bind_hands(variants, records):
    hosts = [v for v in variants if v["source_item"] == NAME]
    if len(hosts) != 1 or records.get(NAME, {}).get("revid") != 690666:
        raise ValueError("Review Null's host identity and revision")
    host = hosts[0]
    if (host["variant_id"], host["ml"], host["type"]) != (NAME, 28, "Sickles"):
        raise ValueError("Review Null's base variant")
    grants = host["affixes"]
    expected = [
        ("Nullification", "Equipment", "145"), ("Nullification", "Insight", "72"),
        ("Void Lore", "Equipment", "21"), ("Necromancy Focus", "Insight", "3"),
        ("Devotion", "Equipment", "145"), ("Devotion", "Insight", "72"),
        ("Healing Lore", "Equipment", "21"),
        ("Efficient Metamagic - Empower Healing", "Enhancement", "2"),
        ("Universal Spell Power", "Implement", "28"),
        ("Enhancement Bonus (Weapon)", "Enhancement", "15"),
    ]
    if [(a["stat"], a["bonus_type"], str(a["value"]).lstrip("+")) for a in grants] != expected:
        raise ValueError("Review Null's fixed effects and hand boundaries")
    host["hand_effects"] = {
        "main": ["Nullification", "Void Lore", "Necromancy Focus"],
        "off": ["Devotion", "Healing Lore"],
        "off_note": "Empower Healing II reduces the additional cost by 2 SP. Stacking type unspecified.",
        "scope": "Hand-specific bonuses assume no installed sentient jewel. A jewel locks the main-hand version until removed. Installed jewels are outside this model.",
    }
    host["affixes"] = grants[:7] + grants[8:]
