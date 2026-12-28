"""Verified passive Spell Absorption and the separate Curse Absorption presence.

Direct rendered receipts on #911, 2026-12-27 UTC:
https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8112944601
https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8113247405
https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8113506473
https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8133342679

https://ddowiki.com/index.php?title=Spell_Absorption&oldid=599434
"This effect absorbs harmful spells targeted at the wearer." Passive. Cloaks
consume per spell, other items by spell level, with exceptions. Only presence
is ranked. Capacity and daily recharge describe each item independently.
https://ddowiki.com/index.php?title=Curse_Absorption&oldid=601294
Curses targeting the wearer. Activation and charge consumption unresolved.
"""
import json
from pathlib import Path


# raw position, host, ML, slot, retained revision, printed position, effect, capacity, daily, output index
_RECEIPTS = (
    (1577, "Dream of the Worldshaper", 11, "Cloak", 715859, 1, "Spell Absorption", 5, 1, 1),
    (4085, "Legendary Dream of the Worldshaper", 35, "Cloak", 715860, 1, "Spell Absorption", 20, 5, 1),
    (1179, "Crystalline Gauntlets", 29, "Gloves", 681172, 2, "Spell Absorption", 20, 10, 2),
    (1356, "Demogorgon's Reign", 35, "Trinket", 703543, 2, "Curse Absorption", 10, 10, 12),
)


# Additional direct observations are sparse, not a replacement for the earlier
# prefix evidence. Printed positions and expanded catalog indices differ.
_DIRECT_RECEIPTS = (
    (2163, "Epic Phiarlan Mirror Cloak", 20, "Cloak", 630272, 4, "Spell Absorption", 5, 1, 4),
    (4859, "Legendary Phiarlan Mirror Cloak", 30, "Cloak", 632696, 4, "Spell Absorption", 20, 5, 4),
    (3377, "Jeweled Cloak (level 13)", 13, "Cloak", 650022, 2, "Spell Absorption", 5, 5, 5),
    (3378, "Jeweled Cloak (level 14)", 14, "Cloak", 650017, 2, "Spell Absorption", 8, 8, 5),
    (7792, "The Two-Headed Platinum Piece", 29, "Trinket", 635447, 3, "Spell Absorption", 50, 10, 27),
    (5687, "Mantle of the Worldshaper", 5, "Cloak", 700356, 2, "Spell Absorption", 5, 1, 2),
)


# The original literal receipts sign the historical Bool carrier. Reconstruct
# it before resolving their independent resistance and chest-only placements.
_OWNED = (
    (3379, "Jeweled Cloak (level 23)", 23, "Cloak", 650027, 2, "Spell Absorption", 20, 10, 4),
    (3380, "Jeweled Cloak (level 24)", 24, "Cloak", 650021, 2, "Spell Absorption", 20, 10, 5),
    (3381, "Jeweled Cloak (level 25)", 25, "Cloak", 649321, 1, "Spell Absorption", 25, 10, 4),
)
# ML12 already exports neutral 5/5 on all three origins. Reconstruct only
# the signed intake here. Applying the epic export fix would add legacy credit.
_INTAKE_ONLY = (
    (3376, "Jeweled Cloak (level 12)", 12, "Cloak", 650013, 2, "Spell Absorption", 5, 5, 4),
)
OWNED_HOSTS = {row[1]: row for row in _OWNED + _INTAKE_ONLY}


# Unlike the epic cloaks, these items have signed partial carriers. Restore
# the single historical Bool before any independent occurrence is inserted.
_CARRIER_ROWS = {row[1]: row for row in _RECEIPTS + _DIRECT_RECEIPTS}
CARRIER_FILES = {
    **{row[1]: "passive_item_prefix_rows.json" for row in _RECEIPTS},
    **{row[1]: "charged_absorption_receipts.json" for row in _DIRECT_RECEIPTS},
}


def _label(revision, effect, charges, daily):
    dash = "—" if revision == 700356 else "-"
    return f"{effect} {dash} {charges} Charges (Recharged/Day: {daily})"


def restore_carrier(item, observation, typed):
    name = item["name"]
    _, _, ml, slot, rev, ordinal, effect, charges, daily, _ = _CARRIER_ROWS[name]
    url = "/page/Item:" + name.replace(" ", "_")
    # Compare only the two exact item paths. Never decode arbitrary URL escapes.
    paths = (url, url.replace("'", "%27"))
    label = _label(rev, effect, charges, daily)
    lines = observation["lines"]
    if (item["affixes"] != [] or typed["revid"] != rev or typed.get("unread")
            or observation["name"] != name or observation["item_revision"] != rev
            or observation["url"] not in paths or observation["ml"] != ml or observation["slot"] != slot
            or any(item.get(k, v) != v for k, v in (("ml", ml), ("slot", slot)))
            or item.get("url", url) not in paths
            or lines[ordinal:ordinal + 1] != [label] or lines.count(label) != 1
            or any(a[0] in (effect, effect + " clicky") for a in typed["affixes"])):
        raise ValueError(f"{name}: changed passive absorption carrier or duplicate ownership")
    return dict(item, affixes=[dict(name=effect + " clicky", type="Bool", value=1)])


def restore_presence(item, proof, observation, typed):
    name = item["name"]
    index, _, ml, slot, rev, ordinal, effect, charges, daily, _ = OWNED_HOSTS[name]
    label = f"{effect} - {charges} Charges (Recharged/Day: {daily})"
    if index == 3376:
        if (observation["url"] != "/page/Item:Jeweled_Cloak_(level_12)"
                or observation.get("tooltip") != label + "Spell Absorption: This effect absorbs harmful spells targeted at the wearer."
                or observation.get("category") != "Spell Absorption items"
                or observation.get("category_href") != "/page/Category:Spell_Absorption_items"
                or observation.get("source_revision_url") != "https://ddowiki.com/index.php?title=Item:Jeweled_Cloak_(level_12)&oldid=650013"
                or observation.get("receipt") != "https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8138182854"):
            raise ValueError(f"{name}: changed ML12 absorption source")
    if (item["affixes"] != [] or typed["revid"] != rev or proof["revision"] != rev
            or proof["url"] != observation["url"] or observation["name"] != name
            or observation["item_revision"] != rev or observation["ml"] != ml or observation["slot"] != slot
            or observation["lines"] != [None] * ordinal + [label]
            or any(a[0] in (effect, effect + " clicky") for a in typed["affixes"])):
        raise ValueError(f"{name}: changed passive absorption receipt or duplicate ownership")
    return dict(item, affixes=[dict(name=effect + " clicky", type="Bool", value=1)])


def correct_exports(items, raw_path, meta, typed):
    path = Path(raw_path)
    with path.open(encoding="utf-8") as stream:
        raw = json.load(stream)
    with (path.parent.parent / "passive_item_prefix_rows.json").open(encoding="utf-8") as stream:
        prefixes = json.load(stream)["records"]
    with (path.parent.parent / "charged_absorption_receipts.json").open(encoding="utf-8") as stream:
        observations = json.load(stream)["records"]
    apply_receipts(items, raw, meta, typed, prefixes, observations)


def apply_receipts(items, raw, meta, typed, prefixes, observations):
    if observations.keys() != {row[1] for row in _DIRECT_RECEIPTS} | OWNED_HOSTS.keys():
        raise ValueError("changed direct spell absorption host list")
    for index, name, ml, slot, revision, ordinal, effect, charges, daily, output in _RECEIPTS + _DIRECT_RECEIPTS + _OWNED:
        prefix = observations[name] if name in observations else prefixes[name]
        label = _label(revision, effect, charges, daily)
        old = effect + " clicky"
        expected = [] if name in OWNED_HOSTS or name in CARRIER_FILES else [dict(name=old, type="Bool", value=1)]
        if (raw[index]["name"] != name or raw[index]["affixes"] != expected
                or meta[name]["revid"] != revision or typed[name]["revid"] != revision
                or prefix["item_revision"] != revision or prefix["name"] != name
                or prefix["ml"] != ml or prefix["slot"] != slot
                or prefix["lines"][ordinal:ordinal + 1] != [label]):
            raise ValueError(f"{name}: changed absorption receipt or fallback")
        variants = {name: None}
        if index == 3379:
            variants = {name: "Unknown", name + " [End chest]": "End chest",
                        name + " [Chain end reward]": "Chain end reward"}
        hosts = [v for v in items if v["variant_id"] in variants or v.get("acquisition_base") == name]
        if len(hosts) != len(variants) or {v["variant_id"] for v in hosts} != variants.keys():
            raise ValueError(f"{name}: changed absorption variants")
        for host in hosts:
            variant = host["variant_id"]
            if index == 3379 and (host.get("acquisition_origin") != variants[variant]
                                  or host.get("acquisition_base", variant) != name):
                raise ValueError(f"{name}: changed absorption origin")
            affix, = [a for a in host["affixes"] if a["stat"] in (old, effect)]
            if output >= len(host["affixes"]) or host["affixes"][output] is not affix:
                raise ValueError(f"{name}: changed absorption export position")
            if (host["source_item"] != variant or host["wiki_url"] != "https://ddowiki.com" + prefix["url"]
                    or host["ml"] != ml or host["minimum_level"] != ml or host["slot"] != slot
                    or affix["bonus_type"] != "Bool" or affix["value"] != 1 or affix["stat"] != old
                    or affix["eligible"] is not True or affix["unit"] != "flat"):
                raise ValueError(f"{name}: changed absorption export")
            if any(k in affix and affix[k] != value for k, value in (("charges", charges), ("recharge_per_day", daily))):
                raise ValueError(f"{variant}: changed existing charge metadata")
            affix.update(stat=effect, charges=charges, recharge_per_day=daily, legacy_clicky=True,
                         activation="passive" if effect == "Spell Absorption" else "unspecified")
