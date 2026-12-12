"""Fixed Power suffixes explicitly named by the Power table, revision 608588 (#1305)."""

# Host revision, minimum level, slot, fixed grant index, printed rank.
# The item roster retains ranks; optional upgrades and set grants have other owners.
HOSTS = {
    "Arcane Goggles": (628287, 1, "Goggles", 1, 1),
    "Archivist's Goggles": (628292, 1, "Goggles", 1, 1),
    "Crystallized Widow's Eye": (629265, 9, "Trinket", 0, 10),
    "Devoted Goggles": (629456, 1, "Goggles", 1, 1),
    "Discarded Ring": (629539, 1, "Ring", 0, 1),
    "Flicker": (699596, 3, "Off Hand", 4, 2),
    "Necromantic Robe": (708622, 2, "Armor", 3, 2),
    "Pearl of Power I": (633879, 1, "Trinket", 0, 1),
    "Pearl of Power II": (633880, 5, "Trinket", 0, 2),
    "Pearl of Power III": (633881, 5, "Trinket", 0, 3),
    "Pearl of Power IV": (633882, 7, "Trinket", 0, 4),
    "Pearl of Power IX": (633883, 9, "Trinket", 0, 9),
    "Pearl of Power V": (633884, 7, "Trinket", 0, 5),
    "Pearl of Power VI": (633885, 9, "Trinket", 0, 6),
    "Pearl of Power VII": (633886, 9, "Trinket", 0, 7),
    "Pearl of Power VIII": (633887, 9, "Trinket", 0, 8),
    "Pearl of Power X": (633888, 9, "Trinket", 0, 10),
    "Tattered Gloves": (635252, 2, "Gloves", 0, 2),
    "Vibrant Purple Ioun Stone": (635718, 2, "Trinket", 0, 3),
    "Witchdoctor's Mantle": (635841, 1, "Cloak", 1, 2),
}


def correct_power(variants, records):
    pending = {}
    for host in variants:
        name = host["variant_id"]
        if name not in HOSTS:
            continue
        revision, ml, slot, index, rank = HOSTS[name]
        meta = records.get(name, {})
        if (name in pending or host["source_item"] != name or host["ml"] != ml
                or host["slot"] != slot or meta.get("revid") != revision
                or host["type"] != meta.get("type")):
            raise ValueError(f"Review fixed Power host identity: {name}")
        grants = host["affixes"]
        if [i for i, grant in enumerate(grants) if grant["stat"] == "Power"] != [index]:
            raise ValueError(f"Review fixed Power position: {name}")
        grant = grants[index]
        if grant["bonus_type"] != "Enhancement" or str(grant["value"]) != str(rank):
            raise ValueError(f"Review fixed Power type or rank: {name}")
        pending[name] = grant
    if pending.keys() != HOSTS.keys():
        raise ValueError("Missing a reviewed fixed Power host")
    for name, grant in pending.items():
        grant["value"] = str(10 * HOSTS[name][-1])
