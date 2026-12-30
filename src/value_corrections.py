"""#207 — wiki-sourced corrections to a gear-planner affix VALUE.

gear-planner is the single source of truth for *which* affixes an item has, read
structurally. The DDO Wiki is the source of truth for the *value*. When they
disagree and the wiki's rendered tooltip is unambiguous, the wiki wins.

This is a second, narrower exception to gear-planner sole-authority than
`gap_corrections`, and it is deliberately a separate mechanism rather than a
widening of that one. `gap_corrections` is ADDITIVE: it appends affixes
gear-planner is missing and SKIPS any `(name, type)` the item already carries, so
that removed Insightful/Insight double-counts can never creep back. Teaching it to
overwrite would put that guard at risk for the sake of one value. This module
overwrites and nothing else does.

**The stale guard is the point.** Each entry records `from` — the value
gear-planner carries today — and the build FAILS when it no longer matches. The
alternative is a correction that silently pins a number over a source that has
since changed, which is how the value being corrected here went wrong in the
first place. A correction file that cannot go stale unnoticed is the only kind
worth having.
"""
from __future__ import annotations

import json
import os


def load(path: str) -> dict:
    """`{item_name: [correction, …]}` with `_*` meta keys stripped.

    A missing file yields `{}` — the overlay is optional and the build stays
    deterministic without it.
    """
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {k: v for k, v in raw.items() if not str(k).startswith("_")}


def apply(records: list, corrections: dict) -> dict:
    """Overwrite corrected affix values in place. Returns a coverage dict.

    Raises `SystemExit` when an entry's `from` no longer matches what the record
    carries, or when it targets an affix the record does not have. Both mean the
    upstream data moved and the correction must be re-verified against the wiki
    rather than reapplied on faith.

    An entry naming an item absent from the roster is a silent no-op — the roster
    varies with the harvest, and an augment is absent from the item channel by
    design (#861 applies this to both). `assert_all_reached` is the guard that an
    entry reached SOME channel; `hit_names` in the coverage feeds it.
    """
    by_name = {}
    for r in records:
        by_name.setdefault(r.get("name"), r)   # first wins, matching loader dedup

    problems = []
    hit_names = set()
    items_corrected = 0
    values_changed = 0

    for item_name in sorted(corrections):
        rec = by_name.get(item_name)
        if rec is None:
            continue
        hit_names.add(item_name)
        affixes = rec.get("affixes") or []
        touched = False
        for corr in corrections[item_name]:
            key = (corr.get("name"), corr.get("type"))
            matches = [a for a in affixes
                       if (a.get("name"), a.get("type")) == key]
            if not matches:
                problems.append(
                    f"{item_name}: no {key[0]!r}/{key[1]!r} affix to correct — "
                    "gear-planner's parse changed; re-verify against the wiki")
                continue
            for a in matches:
                current = str(a.get("value"))
                expected = str(corr.get("from"))
                if current != expected:
                    problems.append(
                        f"{item_name}: {key[0]!r}/{key[1]!r} now reads {current!r} "
                        f"upstream, but the correction was recorded against "
                        f"{expected!r} — re-verify against the wiki before "
                        "reapplying")
                    continue
                a["value"] = str(corr.get("to"))
                values_changed += 1
                touched = True
        if touched:
            items_corrected += 1

    if problems:
        raise SystemExit(
            "item value corrections are stale — the upstream data moved:\n  "
            + "\n  ".join(problems))

    return {"items_corrected": items_corrected, "values_changed": values_changed,
            "hit_names": sorted(hit_names)}


def assert_all_reached(corrections: dict, *coverages) -> None:
    """#861 — fail the build when an entry reached no record in ANY channel.

    The per-channel no-op is correct, but an entry absent from every channel was
    renamed or dropped upstream, and would otherwise pin nothing in silence. The
    same guard `type_corrections` has carried since #259 found its augment entries
    were a silent no-op on the item channel. Called once, after every channel.
    """
    reached = set()
    for cov in coverages:
        reached.update((cov or {}).get("hit_names") or [])
    missing = set(corrections) - reached
    if missing:
        raise SystemExit(
            "item value correction(s) reached no record in any channel: "
            + ", ".join(sorted(repr(m) for m in missing))
            + " — renamed or dropped upstream; re-verify against the wiki")


def correct_legendary_madness(records):
    """Item revision 730992 and Great Swords revision 671062 both print +16 (#1249)."""
    name = "Legendary Madness of the Demon Lords"
    path = os.path.join(os.path.dirname(__file__), "../data/seed/compendium/legendary_madness_enhancement.json")
    with open(path, encoding="utf-8") as source:
        evidence = json.load(source)
    magnitude = evidence["damage_row_enhancement"]
    if ((evidence["item_revision"], evidence["category_revision"]) != (730992, 671062)
            or evidence["first_enchantment"] != f"+{magnitude} Enhancement Bonus" or magnitude != 16):
        raise ValueError(f"{name}: changed enhancement evidence")
    hosts = [r for r in records if r.get("name") == name]
    if len(hosts) != 1:
        raise ValueError(f"{name}: expected one verified item")
    host = hosts[0]
    if (host["url"], host["ml"], host["type"], host["slot"]) != (
            evidence["path"], evidence["ml"], evidence["type"], evidence["slot"]):
        raise ValueError(f"{name}: changed item identity")
    stat = "Enhancement Bonus (Weapon)"
    readings = [a for a in host["affixes"] if a["name"] == stat]
    # The armor receipt now restores this exact Wiki value directly. Retain
    # the historical correction evidence as an independent verification gate;
    # no legacy +5 input is required; only strip a printed plus sign.
    if len(readings) != 1 or readings[0]["type"] != "Enhancement" or str(readings[0]["value"]) not in (str(magnitude), "+" + str(magnitude)):
        raise ValueError(f"{name}: recheck enhancement against the individual item and damage row")
    readings[0]["value"] = str(magnitude)


def correct_legendary_null_blade(records):
    """Item:Legendary_Null_Blade, revision 739958, first enchantment (#1297).

    The +16 enhancement applies to this weapon's attack and damage rolls.
    https://ddowiki.com/index.php?title=Item:Legendary_Null_Blade&oldid=739958
    """
    name = "Legendary Null Blade"
    hosts = [record for record in records if record["name"] == name]
    if len(hosts) != 1:
        raise ValueError(f"{name}: expected one verified item")
    host = hosts[0]
    if (host["url"], host["ml"], host["type"], host["slot"]) != (
            "/page/Item:Legendary_Null_Blade", 35, "Short Swords", "Weapon"):
        raise ValueError(f"{name}: changed item identity")
    affixes = host["affixes"]
    matches = [a for a in affixes if a["name"] == "Enhancement Bonus (Weapon)"]
    if (len(matches) != 1 or matches[0] is not affixes[0]
            or matches[0]["type"] != "Enhancement" or str(matches[0]["value"]) not in ("16", "+16")):
        raise ValueError(f"{name}: recheck first enchantment against item revision 743666")
    matches[0]["value"] = "16"


def restore_quiver_sneak_damage(records, item_meta):
    """#1300: Insightful Sneak Attack Bonus +4 grants +4 attack and +6 damage
    on qualifying sneak attacks, including those made by non-Rogues.
    https://ddowiki.com/index.php?title=Item:Epic_Quiver_of_Alacrity&oldid=717902
    """
    name = "Epic Quiver of Alacrity"
    hosts = [row for row in records if row["name"] == name]
    if len(hosts) != 1 or item_meta.get(name, {}).get("revid") != 717902:
        raise ValueError(f"{name}: recheck the unique host and source revision")
    host = hosts[0]
    if (host["url"], host["ml"], host["type"], host["slot"]) != (
            "/page/Item:Epic_Quiver_of_Alacrity", 20, "Quiver items", "Quiver"):
        raise ValueError(f"{name}: changed item identity")
    affixes = host["affixes"]
    if ([affix["name"] for affix in affixes] !=
            ["Concentration", "Speed", "Stealth Strike", "Deception", "Doubleshot"]
            or (affixes[3]["type"], str(affixes[3]["value"])) != ("Insight", "4")):
        raise ValueError(f"{name}: recheck the printed qualifying bonus and existing grants")
    affixes.insert(4, {"name": "Sneak Attack Damage", "type": "Insight", "value": "6",
                       "via": "Insightful Sneak Attack Bonus +4"})


# #1375. Direct fixed percentage tooltips, distinct from charges and clickies.
# https://ddowiki.com/index.php?title=Negative_Energy_Absorption&oldid=591676
# Item revision, ML, planner slot, category, zero-based planner position, percent.
# The existing Enhancement bucket is a compatibility check, not a source claim.
_FIXED_NEGATIVE_PERCENT = {
    # #1375 comments 7861667178 and 7862420833
    "Fleshshaper's Brigandine": (708282, 14, "Armor", "Medium armor", 2, "20"),
    "Fleshshaper's Docent": (630955, 14, "Armor", "Docents", 1, "20"),
    "Carved Bone Shield": (628888, 12, "Off Hand", "Large shields", 3, "20"),
    # #1375 comments 7875867795 and 7876279040
    "First Light (level 10)": (672550, 10, "Weapon", "Light Hammers", 1, "20"),
    "Ir'Kesslan's Most Prescient Lens": (636033, 29, "Goggles", "Eye items", 4, "37"),
    "Belt of Thoughtful Rememberance": (628525, 13, "Belt", "Waist items", 2, "20"),
}


def correct_fixed_negative_units(records, item_meta):
    """Correct the display unit after signed roster and neighbor reconstruction."""
    stat = "Negative Energy Absorption"
    pending = {}
    for host in records:
        name = host["name"]
        if name not in _FIXED_NEGATIVE_PERCENT:
            continue
        revision, ml, slot, category, pos, amount = _FIXED_NEGATIVE_PERCENT[name]
        path = "/page/Item:" + name.replace(" ", "_").replace("'", "%27")
        if (name in pending or item_meta.get(name, {}).get("revid") != revision
                or (host["url"], host["ml"], host["slot"], host["type"]) != (path, ml, slot, category)):
            raise ValueError(f"{name}: recheck fixed absorption identity or revision")
        affixes = host["affixes"]
        if ([i for i, a in enumerate(affixes) if a["name"] == stat] != [pos]
                or affixes[pos] != dict(name=stat, type="Enhancement", value=amount)):
            raise ValueError(f"{name}: recheck fixed absorption position, value or bucket")
        pending[name] = affixes[pos]
    missing = _FIXED_NEGATIVE_PERCENT.keys() - pending.keys()
    if missing:
        raise ValueError(f"Missing fixed absorption hosts: {sorted(missing)}")
    for affix in pending.values():
        affix["value"] += "%"


# #1474. Retained item revision, weapon enhancement, absorption %, resistance,
# Blazing and Coruscating ranks. Newer #911 observations (8187782586,
# 8188578928, 8189409486) corroborate the unit only. Do not replace the
# original owners or infer absorption's bonus type from Negative Resistance.
_FIRST_LIGHT_UNITS = {
    5: (672555, 2, 16, 14, 5, 2),
    15: (672551, 5, 24, 29, 9, 4),
    20: (672552, 6, 27, 36, 10, 4),
    25: (672553, 7, 31, 44, 12, 5),
    30: (672554, 14, 35, 51, 14, 6),
}


def correct_first_light_units(records, item_meta, prefixes):
    """Restore the signed printed unit only after the original flat grant is checked."""
    levels = {f"First Light (level {ml})": ml for ml in _FIRST_LIGHT_UNITS}
    pending = {}
    for host in records:
        name = host["name"]
        if name not in levels:
            continue
        ml = levels[name]
        revision, enhancement, amount, resistance, blazing, coruscating = _FIRST_LIGHT_UNITS[ml]
        path = f"/page/Item:First_Light_(level_{ml})"
        row = prefixes.get(name, {})
        identity = (name, path, ml, "Weapon", "Light Hammers")
        keys = ("name", "url", "ml", "slot", "type")
        if (name in pending or tuple(host.get(k) for k in keys) != identity
                or tuple(row.get(k) for k in keys) != identity
                or item_meta.get(name, {}).get("revid") != revision
                or row.get("item_revision") != revision or row.get("category_revision") != 670922
                or host["quests"] != ["Anniversary Party"]
                or host["crafting"] != ["Purple Augment Slot"] or host["augment_slots"] != ["Purple"]):
            raise ValueError(f"{name}: recheck First Light host, revision, event or socket")
        if row.get("lines") != [
            f"+{enhancement} Enhancement Bonus", f"Negative Energy Absorption +{amount}%",
            f"Negative Resistance +{resistance}", f"Blazing {blazing}", f"Coruscating {coruscating}",
        ] or host["affixes"] != [
            dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value=f"+{enhancement}"),
            dict(name="Negative Energy Absorption", type="Enhancement", value=str(amount)),
            dict(name="Negative Resistance", type="Enhancement", value=str(resistance)),
            dict(name="Blazing", type="Bool", value=1),
            dict(name="Coruscating", type="Bool", value=1),
        ]:
            raise ValueError(f"{name}: recheck First Light printed labels and ordered grants")
        pending[name] = host["affixes"][1]
    if missing := levels.keys() - pending.keys():
        raise ValueError(f"Missing First Light hosts: {sorted(missing)}")
    for grant in pending.values():
        grant["value"] += "%"
