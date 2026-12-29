"""Separate reviewed effect warnings from beneficial grants at build time."""

# #1460, https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8186093712
# https://ddowiki.com/index.php?title=Item:Broken_Music_Box&oldid=741854
# Tips supersede the all-slots-filled tooltip. Keep the older intake revision
# distinct from this bug report. No raw grant or source ownership is changed.
MARKERS = {
    "Broken Music Box": {
        "retained_revision": 628796,
        "identity": {"ml": 24, "slot": "Trinket", "type": "Trinket items",
                     "wiki_url": "https://ddowiki.com/page/Item:Broken_Music_Box",
                     "location_quest": "Precious Cargo",
                     "augment_slots": ["Yellow", "Blue", "Colorless"]},
        "affixes": [("Cacophonic Guard, when all augments slots are filled.", "Bool", 1)],
        "position": 0,
        "unique_label": True,
        "note": "Hidden Cacophonic Guard — no longer works since U48, even with all slots filled.",
    },
    # #1462, https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8189869633
    # https://ddowiki.com/index.php?title=Item:Legendary_Conduit_of_the_Soul&oldid=631977
    # Printed +2 caster levels for Divine spells 1–9 conflicts with Tips.
    # 9 is the legacy rank. No penalty amount or current game status is inferred.
    "Legendary Conduit of the Soul": {
        "retained_revision": 631977,
        "identity": {"ml": 29, "slot": "Necklace", "type": "Neck items",
                     "wiki_url": "https://ddowiki.com/page/Item:Legendary_Conduit_of_the_Soul",
                     "location_quest": "House of Pain", "augment_slots": ["Yellow"]},
        "affixes": [("Divine Augmentation", "Untyped", 9), ("Wizardry", "Enhancement", 269),
                    ("Healing Lore", "Equipment", 21), ("Devotion", "Quality", 35)],
        "position": 0,
        "unique_label": False,
        "note": "Divine Augmentation IX — the Wiki reports a caster level reduction on this item. Effect not scored.",
    },
}
DISABLED_NAMES = frozenset(row["affixes"][row["position"]][0] for row in MARKERS.values()
                           if row["unique_label"])


def separate_markers(variants, records):
    """Only remove a reviewed occurrence. Keep shared labels in the picker."""
    for name in MARKERS:
        separate_marker(variants, records, name)


def separate_marker(variants, records, name):
    row = MARKERS[name]
    hosts = [v for v in variants if v["source_item"] == name]
    if len(hosts) != 1 or records.get(name, {}).get("revid") != row["retained_revision"]:
        raise ValueError(f"Recheck {name} identity and retained revision")
    host = hosts[0]
    if (host["variant_id"] != name or host.get("printed_effect_note")
            or any(host.get(k) != value for k, value in row["identity"].items())):
        raise ValueError(f"Recheck {name} variant, route and sockets")
    index = row["position"]
    marker = row["affixes"][index][0]
    if [(a["stat"], a["bonus_type"], a["value"]) for a in host["affixes"]] != row["affixes"]:
        raise ValueError(f"Recheck printed effect and adjacent grants on {name}")
    if row["unique_label"] and any(a["stat"] == marker for v in variants if v is not host
                                   for a in v["affixes"]):
        raise ValueError(f"Recheck unique nonfunctional marker on {name}")
    host["affixes"] = host["affixes"][:index] + host["affixes"][index + 1:]
    host["printed_effect_note"] = row["note"]
