"""#1432 — correct four exported presence labels, retaining raw ownership.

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


# raw position, host, ML, slot, retained revision, printed position, effect, capacity, daily
_RECEIPTS = (
    (1577, "Dream of the Worldshaper", 11, "Cloak", 715859, 1, "Spell Absorption", 5, 1),
    (4085, "Legendary Dream of the Worldshaper", 35, "Cloak", 715860, 1, "Spell Absorption", 20, 5),
    (1179, "Crystalline Gauntlets", 29, "Gloves", 681172, 2, "Spell Absorption", 20, 10),
    (1356, "Demogorgon's Reign", 35, "Trinket", 703543, 2, "Curse Absorption", 10, 10),
)


def correct_exports(items, raw_path, meta, typed):
    path = Path(raw_path)
    with path.open(encoding="utf-8") as stream:
        raw = json.load(stream)
    with (path.parent.parent / "passive_item_prefix_rows.json").open(encoding="utf-8") as stream:
        prefixes = json.load(stream)["records"]
    apply_receipts(items, raw, meta, typed, prefixes)


def apply_receipts(items, raw, meta, typed, prefixes):
    for index, name, ml, slot, revision, ordinal, effect, charges, daily in _RECEIPTS:
        prefix = prefixes[name]
        label = f"{effect} - {charges} Charges (Recharged/Day: {daily})"
        old = effect + " clicky"
        if (raw[index]["name"] != name or raw[index]["affixes"] != [dict(name=old, type="Bool", value=1)]
                or meta[name]["revid"] != revision or typed[name]["revid"] != revision
                or prefix["item_revision"] != revision or prefix["name"] != name
                or prefix["ml"] != ml or prefix["slot"] != slot or prefix["lines"][ordinal] != label):
            raise ValueError(f"{name}: changed absorption receipt or fallback")
        host, = [v for v in items if v["variant_id"] == name]
        affix, = [a for a in host["affixes"] if a["stat"] in (old, effect)]
        if (host["source_item"] != name or host["wiki_url"] != "https://ddowiki.com" + prefix["url"]
                or host["ml"] != ml or host["minimum_level"] != ml or host["slot"] != slot
                or affix["bonus_type"] != "Bool" or affix["value"] != 1 or affix["stat"] != old
                or affix["eligible"] is not True or affix["unit"] != "flat"):
            raise ValueError(f"{name}: changed absorption export")
        affix.update(stat=effect, charges=charges, recharge_per_day=daily, legacy_clicky=True,
                     activation="passive" if effect == "Spell Absorption" else "unspecified")
