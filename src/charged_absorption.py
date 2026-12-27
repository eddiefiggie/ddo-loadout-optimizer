"""#1432 — correct exported presence labels, retaining raw ownership.

Direct rendered receipts on #911, 2026-12-27 UTC:
https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8112944601
https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8113247405
https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-8113506473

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
    if observations.keys() != {row[1] for row in _DIRECT_RECEIPTS}:
        raise ValueError("changed direct spell absorption host list")
    for index, name, ml, slot, revision, ordinal, effect, charges, daily, output in _RECEIPTS + _DIRECT_RECEIPTS:
        prefix = observations[name] if name in observations else prefixes[name]
        # The Mantle receipt uses an em dash. Keep original prefix comparisons exact.
        dash = "—" if revision == 700356 else "-"
        label = f"{effect} {dash} {charges} Charges (Recharged/Day: {daily})"
        old = effect + " clicky"
        if (raw[index]["name"] != name or raw[index]["affixes"] != [dict(name=old, type="Bool", value=1)]
                or meta[name]["revid"] != revision or typed[name]["revid"] != revision
                or prefix["item_revision"] != revision or prefix["name"] != name
                or prefix["ml"] != ml or prefix["slot"] != slot
                or prefix["lines"][ordinal:ordinal + 1] != [label]):
            raise ValueError(f"{name}: changed absorption receipt or fallback")
        host, = [v for v in items if v["variant_id"] == name]
        affix, = [a for a in host["affixes"] if a["stat"] in (old, effect)]
        if output >= len(host["affixes"]) or host["affixes"][output] is not affix:
            raise ValueError(f"{name}: changed absorption export position")
        if (host["source_item"] != name or host["wiki_url"] != "https://ddowiki.com" + prefix["url"]
                or host["ml"] != ml or host["minimum_level"] != ml or host["slot"] != slot
                or affix["bonus_type"] != "Bool" or affix["value"] != 1 or affix["stat"] != old
                or affix["eligible"] is not True or affix["unit"] != "flat"):
            raise ValueError(f"{name}: changed absorption export")
        affix.update(stat=effect, charges=charges, recharge_per_day=daily, legacy_clicky=True,
                     activation="passive" if effect == "Spell Absorption" else "unspecified")
