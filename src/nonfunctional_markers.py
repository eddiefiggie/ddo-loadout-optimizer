"""Reviewed nonfunctional sole markers on otherwise usable socket hosts."""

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
        "marker": "Cacophonic Guard, when all augments slots are filled.",
        "note": "Hidden Cacophonic Guard — no longer works since U48, even with all slots filled.",
    },
}
DISABLED_NAMES = frozenset(row["marker"] for row in MARKERS.values())


def separate_markers(variants, records):
    """Only retire unique picker labels and leave the socket host for verify."""
    for name, row in MARKERS.items():
        hosts = [v for v in variants if v["source_item"] == name]
        if len(hosts) != 1 or records.get(name, {}).get("revid") != row["retained_revision"]:
            raise ValueError(f"Recheck {name} identity and retained revision")
        host = hosts[0]
        if (host["variant_id"] != name or host.get("printed_effect_note")
                or any(host.get(k) != value for k, value in row["identity"].items())):
            raise ValueError(f"Recheck {name} variant, route and sockets")
        marker = row["marker"]
        if ([(a["stat"], a["bonus_type"], a["value"]) for a in host["affixes"]] != [(marker, "Bool", 1)]
                or any(a["stat"] == marker for v in variants if v is not host for a in v["affixes"])):
            raise ValueError(f"Recheck unique nonfunctional marker on {name}")
        host["affixes"] = []
        host["printed_effect_note"] = row["note"]
