"""Revision-bound conditional caster-level inscription (#1308)."""

# Spell Augmentation rev710246: Improved gives +3; IX limits eligible spell
# levels. Item, wand and scroll casts are excluded. Highest per element applies;
# different elements coexist and stack with Arcane/Divine. The latest-equipped
# suppression for Arcane/Divine and schools does not establish a named type.
RECEIPTS = {
    "Epic Helm of the Red Dragon": (630161, 20, "Magma Surge Guard"),
    "Legendary Helm of the Red Dragon": (632461, 30, "Legendary Magma Surge Guard"),
    "Perfected Helm of the Red Dragon": (633922, 30, "Legendary Magma Surge Guard"),
}
STAT = "Improved Fire Augmentation"
NOTE = "Improved Fire Augmentation IX: +3 caster levels when casting spells of level 9 or lower that produce fire effects."


def separate_augmentation(variants, records):
    # All three item revisions print IX in position 3, immediately before Fortification.
    pending = {}
    for host in variants:
        name = host["source_item"]
        if name not in RECEIPTS:
            continue
        revision, ml, guard = RECEIPTS[name]
        if name in pending or records.get(name, {}).get("revid") != revision:
            raise ValueError(f"Review {name} identity or source revision")
        url = "https://ddowiki.com/page/Item:" + name.replace(" ", "_")
        if (host["variant_id"], host["ml"], host["slot"], host["type"], host["wiki_url"]) != (
            name, ml, "Helmet", "Head items", url
        ):
            raise ValueError(f"Review {name} variant")
        pending[name] = (host, _augmentation_index(host, guard))
    if pending.keys() != RECEIPTS.keys():
        raise ValueError("Missing reviewed red dragon helm")
    for host, index in pending.values():
        host["affixes"] = host["affixes"][:index] + host["affixes"][index+1:]
        host["printed_effect_note"] = NOTE


def _augmentation_index(host, guard):
    grants = host["affixes"]
    names = [a["stat"] for a in grants]
    if names.count(STAT) != 1 or host.get("printed_effect_note"):
        raise ValueError("Review red dragon helm augmentation inscription")
    index = names.index(STAT)
    prefix = ["Fire Shield (fire version) clicky", "Strength", guard, STAT, "Fortification"]
    if host["source_item"] == "Perfected Helm of the Red Dragon":
        prefix.insert(0, "Max Filigree Slots")
    if (names[:len(prefix)] != prefix
            or (grants[index]["bonus_type"], str(grants[index]["value"])) != ("Untyped", "9")):
        raise ValueError("Review red dragon helm augmentation position, type or rank")
    return index
