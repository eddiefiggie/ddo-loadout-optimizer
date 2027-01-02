"""Set-definition catalog for enriched set-member gear.

Only the 67 hand-authored base-seed items carry a `set_bonus` field, so the
solver (which reads set membership from `set_bonus[].set`) ignores every enriched
set member. This module supplies the missing definitions from the gear-planner
`sets.json` catalog (ddowiki-derived, pre-structured `{set: [{affixes, threshold}]}`)
so `build_dataset` can attach `set_bonus` to enriched members.

Two hazards this module owns (both surfaced by plan doc-review):

  * **Name reconciliation (KTD4).** The same real set is spelled differently across
    sources: the gear-planner uses a `" Set"` infix (`Adherent of the Mists Set
    (Legendary)`) that the base seed omits (`Adherent of the Mists (Legendary)`).
    `canonical()` normalizes that one systematic divergence so base + enriched
    pieces count toward one threshold. Genuine tier variants (a heroic
    `Flamecleansed Fury` vs a legendary `Legendary Flamecleansed Fury`) keep
    distinct names and stay separate — canonicalization unifies spelling, never
    merges tiers. `reconciliation_audit()` fails loudly on any unhandled drift.

  * **Provenance gate (KTD5).** `affix_parser.parse_line` does NOT reject an
    unknown bonus type — it folds the type word into the stat and defaults to
    Enhancement, minting a junk stat. So this module validates each catalog affix's
    bonus type against `BONUS_TYPES` BEFORE synthesizing text; unknown-type or
    non-numeric affixes are flagged (quarantined, disclosed), never emitted.
"""
from __future__ import annotations

import copy
import json
import os
import re

from src.affix_parser import BONUS_TYPES
from src import natural_armor_sets

HERE = os.path.dirname(os.path.abspath(__file__))
CATALOG_PATH = os.path.join(HERE, "..", "data", "seed", "compendium", "raw", "gearplanner_sets.json")
WIKI_DEFINITIONS_PATH = os.path.join(HERE, "..", "data", "seed", "compendium", "wiki_set_definitions.json")
WIKI_URL = "https://ddowiki.com/page/Named_item_sets"

_SET_INFIX = re.compile(r" Set( \([^)]+\))$")  # "X Set (Legendary)" -> "X (Legendary)"
_SET_SUFFIX = re.compile(r" Set$")             # "X Set" -> "X"


def canonical(name: str) -> str:
    """Canonical set-name key. Normalizes only the gear-planner `" Set"` infix/suffix
    (the one systematic base-vs-enriched divergence); tier prefixes stay intact so
    genuine tiers remain distinct."""
    name = (name or "").strip()
    if name == "Legendary Cooking By the Book":
        return "Legendary Cooking by the Book"
    name = _SET_INFIX.sub(r"\1", name)
    name = _SET_SUFFIX.sub("", name)
    return name


# #953/#951 — only these four item memberships and the Quality Seeker lines are
# directly established by the Wiki. Values still come from the ONE catalog;
# these expectations reject drift, never supply replacement bonus definitions.
# docs/wiki-evidence/slice-dice-membership.md (item revisions + template 723530).
SLICE_DICE_PAIRS = {
    "Slice 'n Dice": ("Slice", "Dice"),
    "Epic Slice 'n Dice": ("Epic Slice", "Epic Dice"),
}
_SLICE_DICE_SEEKER = {"Slice 'n Dice": 1, "Epic Slice 'n Dice": 2}
SLICE_DICE_QUARANTINE = (
    "unverified set effect: the Wiki says Sneak Attack, without establishing "
    "the catalog's Deception accuracy-and-damage effect"
)


def correct_slice_dice_membership(item: dict) -> dict:
    """Correct four explicit Bool markers, without promoting arbitrary flags.

    Work on a copy; raw vendor and harvest inputs remain evidence, unchanged.
    Refuse changed/missing markers or an upstream membership repair for review.
    """
    name = item.get("name")
    for set_name, members in SLICE_DICE_PAIRS.items():
        if name not in members:
            continue
        marker = set_name + " Set"
        sets = item.get("sets") or []
        flags = [a for a in item.get("affixes") or [] if a.get("name") == marker]
        if (any(canonical(n) == set_name for n in sets)
                or len(flags) != 1 or flags[0].get("type") != "Bool"
                or str(flags[0].get("value")) != "1"):
            raise ValueError(f"Slice/Dice membership source changed for {name!r}; recheck Wiki and retire/update the correction")
        corrected = copy.deepcopy(item)
        corrected["sets"] = list(sets) + [marker]
        corrected["affixes"] = [a for a in corrected["affixes"] if a.get("name") != marker]
        return corrected
    return item


def check_slice_dice_members(records) -> None:
    """Fail on missing/duplicate members or unreviewed additions, including zero."""
    for set_name, expected in SLICE_DICE_PAIRS.items():
        actual = sorted(it.get("name") for it in records
                        if any(canonical(n) == set_name for n in it.get("sets") or []))
        if actual != sorted(expected):
            raise ValueError(f"Slice/Dice membership population changed for {set_name}: {actual!r}; expected {list(expected)!r}")


def _slice_dice_verified_tiers(name, tiers):
    """Validate the two catalog rows; keep Seeker, quarantine the disputed row."""
    amount = _SLICE_DICE_SEEKER[name]
    expected = sorted([("Seeker", "Quality", str(amount)), ("Deception", "Quality", str(amount))])
    actual = sorted((str(a.get("name")), str(a.get("type")), str(a.get("value")))
                    for t in tiers or [] for a in t.get("affixes") or [])
    if len(tiers or []) != 1 or tiers[0].get("threshold") != 2 or actual != expected:
        raise ValueError(f"Slice/Dice set source changed for {name!r}; recheck the Wiki before admitting bonuses")
    kept = copy.deepcopy(tiers)
    kept[0]["affixes"] = [a for a in kept[0]["affixes"] if a["name"] == "Seeker"]
    return kept, [{"threshold": 2, "raw": f"+{amount} Quality bonus to Sneak Attack",
                   "affix": next(copy.deepcopy(a) for a in tiers[0]["affixes"] if a["name"] == "Deception"),
                   "reason": SLICE_DICE_QUARANTINE}]


# #1279 — the heroic member list and reviewed non-critical bonuses. Keep the raw
# definition for comparison. Do not count it as a complete Wiki definition.
COOKING = "Cooking by the Book"


def _cooking_reviewed_tiers(tiers):
    # Named item sets r739434 and item receipts in #1279. A later change
    # must be reviewed before any additional clause reaches the parser.
    expected = [
        (3, [("Universal Spell Power", "Artifact", "20"), ("Universal Spell Lore", "Artifact", "2"),
             ("Imbue Dice", "Artifact", "1")]),
        (4, [("Melee Power", "Artifact", "5"), ("Ranged Power", "Artifact", "5"),
             ("Spell Critical Damage", "Legendary", "5")]),
    ]
    if [(t["threshold"], [(a["name"], a["type"], a["value"]) for a in t["affixes"]])
            for t in tiers] != expected:
        raise ValueError("Recheck heroic Cooking by the Book tiers against the Wiki")
    kept = copy.deepcopy(tiers)
    held = []
    for tier in kept:
        reviewed = []
        for a in tier["affixes"]:
            if a["name"] in ("Universal Spell Power", "Imbue Dice", "Melee Power", "Ranged Power"):
                reviewed.append(a)
            else:
                reason = ("Stacking with Artifact Universal Spell Lore is unresolved" if tier["threshold"] == 3
                          else "Wiki item tooltips say critical chance, named set table says damage")
                held.append({"threshold": tier["threshold"], "affix": a, "raw": a["name"], "reason": reason})
        tier["affixes"] = reviewed
    return kept, held


def _clause(affix: dict):
    """Render one catalog affix `{name,type,value}` to a value-first `piece_bonuses`
    clause, or return `(None, reason)` when it must be flagged (strict — never mint).
    Known bonus type (or untyped) + numeric value only."""
    name = (affix.get("name") or "").strip()
    ty = natural_armor_sets.canonical_type(name, affix.get("type"))
    val = affix.get("value")
    if ty == "Bool":
        return None, f"proc/flag, not a magnitude (Bool {name})"
    try:
        n = int(str(val))
    except (TypeError, ValueError):
        return None, f"non-numeric value ({ty} {name} = {val!r})"
    if not name:
        return None, "empty stat name"
    # Percent stats: the catalog marks them "Stat (%)". Render as "+N% Stat" (the
    # base-seed form) so the % survives and the stat matches a real target — else the
    # parser reads a flat bonus to a phantom "Stat (%)" that credits nothing.
    pct = ""
    if name.endswith("(%)"):
        name = name[:-3].strip()
        pct = "%"
    val_s = f"{n:+d}"                                    # signed; also normalizes "+5"-string values
    # "Untyped" is the catalog's explicit no-type marker (stacks like Enhancement to
    # the parser). Treat it as untyped rather than flagging it away.
    if ty in (None, "", "Enhancement", "Untyped"):
        return f"{val_s}{pct} bonus to {name}", None
    if ty in BONUS_TYPES:
        return f"{val_s}{pct} {ty} bonus to {name}", None
    return None, f"unknown bonus type {ty!r} (would fold into the stat)"


def _synthesize(tiers: list):
    """A set's tier list -> ({label: piece_bonuses text}, flagged[])."""
    piece_bonuses, flagged = {}, []
    for tier in tiers or []:
        threshold = tier.get("threshold")
        clauses = []
        for a in tier.get("affixes", []):
            text, reason = _clause(a)
            if text:
                clauses.append(text)
            else:
                flagged.append({"threshold": threshold, "affix": a, "reason": reason})
        if threshold and clauses:
            piece_bonuses[f"{threshold} Pieces"] = "; ".join(clauses)
    return piece_bonuses, flagged


def load_raw(path: str = CATALOG_PATH) -> dict:
    """Planner records still used by the production catalog and its vocabulary checks."""
    with open(path, encoding="utf-8") as fh:
        planner = json.load(fh)
    wiki = load_wiki_definitions()
    # Set Augment bonuses are served independently from this Wiki shard.
    # Keeping their planner duplicates in the ordinary catalog creates a
    # second, inactive definition of the same three-copy mechanic.
    with open(os.path.join(os.path.dirname(WIKI_DEFINITIONS_PATH), "augment_sets.json"), encoding="utf-8") as fh:
        augment_only = json.load(fh)["sets"]
    return {name: tiers for name, tiers in planner.items()
            if canonical(name) not in wiki and name not in augment_only}


def load_wiki_definitions():
    with open(WIKI_DEFINITIONS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def catalog_from_raw(raw: dict, *, require_complete=False) -> dict:
    """Synthesize the catalog from an already-loaded (and possibly corrected) raw."""
    wiki = load_wiki_definitions()
    natural_armor_sets.check_catalog({k: v for k, v in raw.items() if canonical(k) not in wiki},
                                    require_complete=require_complete, wiki_owned=wiki)
    out = {}
    for name, definition in wiki.items():
        flagged = []
        if "non_scoring_effects" in definition:
            if not definition["non_scoring_effects"]:
                raise ValueError(f"Invalid flag-only Wiki definition for {name}")
            for effect in definition["non_scoring_effects"]:
                affix = {"name": effect["text"], "type": "Bool", "value": 1}
                _, reason = _clause(affix)
                flagged.append({"threshold": effect["pieces"], "affix": affix, "reason": reason})
        entry = None
        if "piece_bonuses" in definition:
            scoring = {k: v for k, v in definition.items() if k != "non_scoring_effects"}
            entry = {"set": name, "type": "set", **scoring}
            # Preserve the published entry and diagnostics for these existing
            # tiers. The pinned source receipts live in the Wiki definition; the
            # parser exposes the shield condition and on-vorpal detail separately.
            if name in ("Epic Siren's Ward", "Legendary Siren's Ward",
                        "Vulkoor's Cunning", "Epic Vulkoor's Cunning", "Legendary Vulkoor's Cunning"):
                entry = {"set": name, "type": "set", "source": "gear-planner sets.json (ddowiki-derived)",
                         "piece_bonuses": definition["piece_bonuses"], "wiki_url": WIKI_URL}
                if name.endswith("Siren's Ward"):
                    detail = {"name": "Armor Class", "type": "Artifact Shield", "value": "3"}
                else:
                    detail = {"name": "You gain On Vorpal: You apply a Vulkoorim Constitution Poison",
                              "type": "Bool", "value": 1}
                _, reason = _clause(detail)
                flagged.append({"threshold": 2, "affix": detail, "reason": reason})
        out[name] = {"set_bonus": entry, "flagged": flagged}
    for name, tiers in raw.items():
        ckey = canonical(name)
        if ckey in wiki:
            continue
        quarantined = []
        if ckey in SLICE_DICE_PAIRS:
            tiers, quarantined = _slice_dice_verified_tiers(ckey, tiers)
        elif ckey == COOKING:
            tiers, quarantined = _cooking_reviewed_tiers(tiers)
        piece_bonuses, flagged = _synthesize(tiers)
        flagged.extend(quarantined)
        entry = None
        if piece_bonuses:
            entry = {
                "set": ckey,
                "type": "set",
                "source": "gear-planner sets.json (ddowiki-derived)",
                "piece_bonuses": piece_bonuses,
                "wiki_url": WIKI_URL,
            }
            if ckey == COOKING:
                entry["source"] = "DDO Wiki: Named item sets r739434, partial definition"
                entry["wiki_url"] = "https://ddowiki.com/index.php?title=Named_item_sets&oldid=739434"
                # Keep the comparison affix only in the catalog audit. Public
                # diagnostics are text, never a second (unexpanded) stat object.
                entry["quarantined"] = {
                    f"{n} Pieces": [{"raw": q["raw"], "reason": q["reason"]}
                                    for q in quarantined if q["threshold"] == n]
                    for n in (3, 4)
                }
                entry["verification_note"] = (
                    "Three pieces add 20 Artifact to each Spell Power and one Imbue Die. Four add 5 Melee and Ranged Power. "
                    "Three-piece spell critical stacking is unresolved. "
                    "The four-piece item tooltips say spell critical chance, but the set table says damage."
                )
            if ckey in SLICE_DICE_PAIRS:
                members = list(SLICE_DICE_PAIRS[ckey])
                entry["required_items"] = members
                entry["quarantined"] = {"2 Pieces": quarantined}
                entry["verification_note"] = (
                    f"Only {' + '.join(members)} activates the verified Seeker bonus here. "
                    "Two copies of one dagger and mixed Heroic/Epic pairs are unverified and receive no set credit. "
                    "The set's Sneak Attack bonus is excluded because its exact effect is unverified."
                )
        # A duplicate canonical key (rare) keeps the first non-empty definition.
        if ckey not in out or (out[ckey]["set_bonus"] is None and entry is not None):
            out[ckey] = {"set_bonus": entry, "flagged": flagged}
    return out


def load_catalog(path: str = CATALOG_PATH) -> dict:
    """Return `{canonical_set_name: {"set_bonus": <entry>, "flagged": [...]}}`.

    `set_bonus` is a base-seed-shaped entry ready to attach to a member's
    `set_bonus` list; a set whose every affix flagged yields `set_bonus=None`
    (membership-only, disclosed).
    """
    return catalog_from_raw(load_raw(path), require_complete=True)


def base_defs_from_seed(seed_items) -> dict:
    """`{canonical_set_name: base_set_bonus_entry}` from the hand-authored base seed.
    Base entries are authoritative and used verbatim (KTD3)."""
    defs = {}
    for it in seed_items:
        for s in it.get("set_bonus") or []:
            name = s.get("set")
            if name:
                defs.setdefault(canonical(name), s)
    return defs


def copy_def(d: dict) -> dict:
    """A true deep copy of a `set_bonus` definition entry. `definition_for` may
    return a shared def by reference; every attach site must copy through here so
    mutating one record's def can never leak into the catalog, the base seed, or
    a sibling record (one owner for the copy recipe)."""
    return copy.deepcopy(d)


def definition_for(name: str, base_defs: dict, catalog: dict):
    """The authoritative `set_bonus` entry for a set name: base-seed def wins, else
    the catalog def, else `None` (undefined set — membership only). Matching is on
    the canonical key so cross-source spelling drift resolves."""
    ckey = canonical(name)
    if ckey in base_defs:
        return base_defs[ckey]
    entry = catalog.get(ckey)
    return entry["set_bonus"] if entry else None


def reconciliation_audit(base_defs: dict, catalog: dict, enriched_names, known_undefined=()) -> list:
    """Fail-loud guard against silent name drift (KTD4). Every enriched set member's
    set must resolve to a definition — a base-seed def OR a catalog def OR the
    explicitly-known undefined novelty set(s). An enriched set name that resolves to
    NONE of those is the drift signature: a set we cannot define, which would let its
    members count toward a phantom threshold with no bonus (or split from a base set
    spelled differently). Returns a list of problems; empty means clean."""
    known = {canonical(n) for n in known_undefined}
    seen, problems = set(), []
    for n in enriched_names:
        ckey = canonical(n)
        if ckey in seen:
            continue
        seen.add(ckey)
        if ckey in base_defs or ckey in catalog:
            continue  # resolvable: base def, catalog def, or a known catalog set whose
                      # bonus is all-flagged (non-rankable procs) -> membership-only, disclosed
        if ckey in known:
            continue
        problems.append({
            "enriched_set": n,
            "canonical": ckey,
            "reason": "not in the base seed, the catalog, or the known-undefined list — "
                      "possible spelling drift or a missing catalog entry",
        })
    return problems


def parse_rate(catalog: dict, canonical_names) -> dict:
    """Applied-vs-flagged affix counts across the given canonical set names, for the
    coverage disclosure (so we report tiers with real bonuses vs membership-only)."""
    sets_total = sets_applied = affixes_applied = affixes_flagged = 0
    membership_only = []
    for ckey in set(canonical_names):
        entry = catalog.get(ckey)
        if entry is None:
            continue
        sets_total += 1
        definition = entry["set_bonus"] or {}
        applied = 0 if definition.get("companion_only") else sum(
            len(v.split(";")) for v in definition.get("piece_bonuses", {}).values())
        affixes_applied += applied
        affixes_flagged += len(entry["flagged"])
        if applied:
            sets_applied += 1
        elif not definition:
            membership_only.append(ckey)
    return {
        "sets_total": sets_total,
        "sets_with_applied_affixes": sets_applied,
        "affixes_applied": affixes_applied,
        "affixes_flagged": affixes_flagged,
        "membership_only_sets": sorted(membership_only),
    }
