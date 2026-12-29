"""#1467: reject placeholder stat names without adjudicating unknown item effects.

#911 receipts 8197095327 and 8197097878. Current quest-component observations
r743155 and r743154 differ from the first two retained revisions. These are
intake guards, not new Wiki ownership. Never match a location, material or type.
"""

LABELS = frozenset({"None", "", "TBD"})
# Raw index, host, retained revision, ML, slot, label, generated position.
# Each raw occurrence is the only intake grant at index 0.
HOSTS = (
    (271, "Aussiredar's Gem", 636564, 13, "Trinket", "None", 0),
    (3360, "Iskaryte's Gem", 636565, 13, "Trinket", "None", 0),
    (3503, "Leaves of the Forest", 714483, 1, "Armor", "TBD", None),
    (5548, "Lousy Chain Docent?", 652061, 1, "Armor", "", 0),
    (5549, "Lousy Chainshirt", 708285, 1, "Armor", "", 1),
    (5553, "Lucky Hat", 655452, 1, "Helm", "", 0),
    (5556, "Lump of Coal", 668170, 1, "Weapon", "None", 0),
    (6093, "Omaekrix's Gem", 636566, 13, "Trinket", "None", 0),
    (6362, "Pumpkin Head", 720752, 5, "Weapon", "None", 0),
    (7122, "Skull Head", 720702, 5, "Weapon", "None", 0),
    (7419, "Sventusk's Gem", 715533, 11, "Trinket", "None", 0),
    (7569, "Thadargix's Gem", 636567, 11, "Trinket", "None", 0),
    (8094, "Vuthesjing's Gem", 636568, 11, "Trinket", "None", 0),
)


def check_intake(items, shard):
    found = [(i, v["name"], v["ml"], v["slot"], v["affixes"])
             for i, v in enumerate(items) if any(a["name"] in LABELS for a in v["affixes"])]
    expected = []
    for i, name, revision, ml, slot, label, position in HOSTS:
        expected.append((i, name, ml, slot, [dict(name=label, type="Bool", value=1)]))
        meta = shard["records"].get(name)
        if position is None:
            if meta or name not in shard["excluded"]:
                raise ValueError("Recheck excluded placeholder index")
        elif not meta or meta["revid"] != revision:
            raise ValueError(f"Recheck placeholder revision for {name}")
    if found != expected:
        raise ValueError("Recheck placeholder intake identities, labels and positions")


def separate(variants):
    expected = {name: (label, pos) for _, name, _, _, _, label, pos in HOSTS}
    seen = set()
    for v in variants:
        name = v["source_item"]
        matches = [(a["stat"], i) for i, a in enumerate(v["affixes"]) if a["stat"] in LABELS]
        if not matches and name not in expected:
            continue
        if (name not in expected or name in seen or v["variant_id"] != name
                or matches != [expected[name]] or v.get("printed_effect_note")):
            raise ValueError(f"Recheck placeholder occurrence on {name}")
        label, pos = matches[0]
        grants = [(a["stat"], a["bonus_type"], a["value"]) for a in v["affixes"]]
        prior = [("Armor Class", "Armor", 4)] if pos else []
        if grants != prior + [(label, "Bool", 1)]:
            raise ValueError(f"Recheck placeholder and adjacent effects on {name}")
        seen.add(name)
        v["affixes"] = v["affixes"][:pos]
        marker = "“None”" if label else "blank"
        v["printed_effect_note"] = f"Unresolved {marker} placeholder. No bonus scored for this entry."
        # Preserve explicit pins and owned imports even without another stat.
        if not prior:
            v["_placeholder_host"] = True
    if seen != {name for name, (_, pos) in expected.items() if pos is not None}:
        raise ValueError("Recheck missing placeholder hosts")
