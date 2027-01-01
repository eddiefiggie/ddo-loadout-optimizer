"""Reviewed fixed Wizardry suffixes whose imported value is the Roman rank (#1304, #1363, #1369).

Wizardry revision 617801: the ordinary Roman suffix gives 25 SP per rank
as an Enhancement bonus. Each entry pins an item revision, not a general
conversion for numeric Wizardry values or selectable spell rolls.
"""

# Item revision, ML, slot, Roman rank, previous fixed exported affix.
HOSTS = {
    # #1363: the ML13 tooltip independently states 175 SP. The raw carrier
    # retains VII for historical reconstruction. Correct the final grant here.
    "Ring of Thelis": (634268, 13, "Ring", 7, "Efficient Metamagic - Empower"),
    "Calitomes' Sash": (628848, 18, "Belt", 6, "Greater Spark clicky"),
    "Shadowmail (level 16)": (708483, 16, "Armor", 7, "Twilight"),
    "Mysterious Bauble": (633640, 18, "Trinket", 6, "Major Mnemonic Aid clicky"),
    "Amara's Belt": (628239, 18, "Belt", 6, "Greater Ardor clicky"),
    "Singed Belt": (634796, 18, "Belt", 6, "Greater Inferno clicky"),
    "Telvi's Sash": (635255, 18, "Belt", 6, "Greater Freeze clicky"),
    "Thamor's Belt": (635277, 18, "Belt", 6, "Greater Erosion clicky"),
    "Tokala's Belt": (635555, 18, "Belt", 6, "Greater Ardor clicky"),
    "Epic Eye of the Beholder": (684811, 27, "Ring", 10, "Intelligence"),
    "Shadowmail (level 25)": (708495, 25, "Armor", 10, "Greater Twilight"),
}


def correct_fixed_ranks(variants, records):
    pending = {}
    for item in variants:
        name = item["source_item"]
        if name not in HOSTS:
            continue
        revision, ml, slot, rank, previous = HOSTS[name]
        if (item["variant_id"] != name or name in pending or item["ml"] != ml
                or item["slot"] != slot or records.get(name, {}).get("revid") != revision):
            raise ValueError(f"Review Wizardry host or revision: {name}")
        affixes = item["affixes"]
        matches = [i for i, grant in enumerate(affixes) if grant["stat"] == "Wizardry"]
        if len(matches) != 1 or matches[0] == 0 or affixes[matches[0]-1]["stat"] != previous:
            raise ValueError(f"Review fixed Wizardry position: {name}")
        grant = affixes[matches[0]]
        if grant["bonus_type"] != "Enhancement" or str(grant["value"]) != str(rank):
            raise ValueError(f"Review fixed Wizardry type or rank: {name}")
        pending[name] = grant
    if pending.keys() != HOSTS.keys():
        raise ValueError("Missing a reviewed Wizardry host")
    for name, grant in pending.items():
        grant["value"] = str(25 * HOSTS[name][3])
