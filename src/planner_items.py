"""gear-planner raw-dump reader (native schema — the single source of truth).

Reads `data/seed/compendium/raw/gearplanner_items.json` (the gear-planner catalog)
and maps each item onto a pipeline record carrying the **native** affix block —
`{name, type, value}` taken straight from the dump's typed `affixes[]`, VERBATIM
(no free-text re-parse, no type remap, no quarantine). gear-planner is the sole
authority for item data; the legacy internal-schema remap was purged in U7.

Key mappings (the dump keeps these in *separate* keys):
  * `affixes[] {name,type,value}` -> native `affixes` (verbatim)
  * `crafting[]` markers -> the native host choice-slot markers:
      - `"<Color> Augment Slot"`              -> `augment_slots`
      - `"Sealed in X"`                        -> `seal_slots`      (gated)
      - `"<Dolorous|Melancholic|Miserable|Woeful> (<Category>)"` -> `lamordia_slots`
      - `"Nearly Complete: <category>"`        -> `nearly_complete`
      - `"Nearly Finished" / "Almost There"`   -> `nc_per_item_slots` (gated)
      - `"Lost Purpose" / "Legendary Lost Purpose"` -> `lost_purpose`
      - `"T<n> (Equipment)"` / `"T<n> (Weapon)"`   -> `legendary_green_steel_tiers`
        (#194 — Legendary Green Steel altar tiers; #687 — one marker carrying the
        blank's item class, `accessory` or `weapon`)
    Each host marker is surfaced NATIVELY (the plan's native host-marker
    surfacing) so the crafting families activate from the authority, not from the
    retired wiki-enriched shards.
  * `sets[]` -> `enhancements ["<Set> (set)"]` markers (resolved against
    gearplanner_sets.json by build_dataset)
  * `slot` / `ml` / `url` -> canonical slot / minimum_level / wiki_url

Roster membership: every dump item is emitted; the build's name-keyed dedup
collapses intra-dump same-name collisions (first wins), disclosed in coverage.
"""
from __future__ import annotations

import json
import os
import re

from src.seal import normalize_seal_type
from src import slavers as slavers_mod
from src.nearly_complete import ABILITY_MENUS
from src import essence_pool
from src import set_catalog

RAW_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "seed",
                        "compendium", "raw", "gearplanner_items.json")
# #871 — wiki-stated minimum levels (and quests) upstream lost in a parse
# regression. See the shard's `_why`; every entry asserts the upstream value it
# replaces, so a correction can neither go stale nor land on a changed record
# silently.
ML_CORRECTIONS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "seed",
                                   "compendium", "item_ml_corrections.json")


def load_ml_corrections(path=ML_CORRECTIONS_PATH):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh).get("corrections") or {}


def apply_ml_correction(it, corr):
    """Return a corrected COPY of raw item `it`, or raise when the correction no
    longer matches what upstream ships (changed again, or already fixed)."""
    name = it.get("name")
    # #906 — a QUEST-ONLY entry: the level half retired once our own wiki harvest
    # read the same level (it is overlaid before this runs), but the quest the
    # entry carries is one no current source states any more. Stale the moment the
    # record ships a quest of its own.
    if "ml" not in corr:
        if it.get("quests"):
            raise ValueError(
                f"item_ml_corrections: {name!r} now ships quests {it['quests']!r} — the "
                "quest-only correction is stale; delete it")
        return dict(it, quests=list(corr["quests"]))
    if it.get("ml") == corr["ml"]:
        raise ValueError(
            f"item_ml_corrections: {name!r} already ships ml {corr['ml']} upstream — "
            "the correction is stale; delete it")
    if it.get("ml") != corr["from_ml"]:
        raise ValueError(
            f"item_ml_corrections: {name!r} ships ml {it.get('ml')!r}, not the "
            f"{corr['from_ml']!r} this correction was written against — re-read the wiki")
    fixed = dict(it, ml=corr["ml"])
    if corr.get("quests") and not it.get("quests"):
        fixed["quests"] = list(corr["quests"])
    return fixed


# Raw-dump slot names -> canonical pipeline slot names (the retired shard applied
# the same normalization; the rest of the pipeline expects "Helmet" / "Off Hand").
_SLOT_MAP = {"Helm": "Helmet", "Offhand": "Off Hand"}

_WIKI_BASE = "https://ddowiki.com"

# Viktranium ("Lamordia", Chill of Ravenloft) typed slots and the crafting-marker
# grammar `"<Type> (<Category>)"` (an optional "(quarterstaff)" tail is ignored).
_LAMORDIA_RE = re.compile(r"^(Dolorous|Melancholic|Miserable|Woeful) \((Armor|Accessory|Weapon)\)")
_NEARLY_PREFIX = "Nearly Complete: "
# The per-item Nearly Complete pools (#371). A DISTINCT mechanism from the
# `Nearly Complete: <category>` menu above: these are keyed by HOST NAME, so the
# options one item can craft are its own, not a shared menu's.
_NC_PER_ITEM_POOLS = ("Nearly Finished", "Almost There")
# #194 — Legendary Green Steel altar tiers. A host declares `"T1 (Equipment)"`,
# `"T2 (Equipment)"`, `"T3 (Equipment)"` (the 8 accessory blanks) or the same
# three `(Weapon)` labels (the 40 weapon blanks). Each label is one Legendary
# Altar — Invasion / Subjugation / Devastation — and each altar takes ONE effect,
# so a host exposes one single-pick slot PER declared tier, never one in total.
# The label names the menu the option pool is keyed by (`crafting_catalog`
# GREEN_STEEL_KEYS / THUNDER_FORGED_KEYS), which is the same structural link
# `essence_slots` reads for the Gem of Many Facets: the item's own `crafting[]`
# says which menus it has, so nothing here is inferred from the item's name.
_LGS_TIER_RE = re.compile(r"^T([123]) \((Equipment|Weapon)\)$")


def _slot(raw_slot):
    return _SLOT_MAP.get(raw_slot, raw_slot)


def _category(slot):
    # The retired shard used "weapon" for weapons and "item" for everything else
    # (including Armor). Mirror that so downstream category logic is unchanged.
    return "weapon" if slot == "Weapon" else "item"


def _native_affixes(affixes):
    return [{"name": a.get("name"), "type": a.get("type"), "value": a.get("value"),
             **({"via": a["via"]} if "via" in a else {})}
            for a in affixes or []]


# #871 — gear-planner c36b45e encodes an Epic item's upgrade slots as
# `Upgradeable - Primary Augment` / `Upgradeable - Secondary Augment` crafting
# keys, with the colors the player may CHOOSE in the record's `augmentUpgrades`
# map. The wiki states the same thing per item ("Upgradeable - Primary Augment
# (Yellow Augment Slot or Blue Augment Slot)"). An upgrade becomes ONE slot of
# the chosen color, so the older dump's flat Blue + Green + Yellow listing
# over-credited every one of these items.
UPGRADE_AUGMENT_KEYS = ("Upgradeable - Primary Augment", "Upgradeable - Secondary Augment")


def _augment_slots(crafting, upgrades=None):
    """Extract augment-slot colors from the crafting[] list ("Yellow Augment Slot"
    -> "Yellow"). Non-augment crafting entries are left for their own handlers.

    An upgrade slot with ONE permitted color is that color. With several it is
    one slot the player picks a color for, emitted as "Yellow or Blue": the
    choice-slot shape `colors.normalize_color` keeps as a slot kind of its own
    (#878), never a slot of every listed color."""
    out = []
    for c in crafting or []:
        if isinstance(c, str) and c.endswith(" Augment Slot"):
            out.append(c[: -len(" Augment Slot")].strip())
        elif c in UPGRADE_AUGMENT_KEYS:
            choices = list((upgrades or {}).get(c) or [])
            out.append(choices[0] if len(choices) == 1 else " or ".join(choices) or c)
    return out


def _seal_slots(crafting, slot, verified_seal_types):
    """Recover "Sealed in X" seal-slot host markers from the crafting[] list.
    Gated on `verified_seal_types` (seal types with a non-empty pool) so
    Mist/Gloom — present in the dump but not yet sourced — stay excluded."""
    out = []
    for c in crafting or []:
        if not (isinstance(c, str) and c.lower().startswith("sealed in ")):
            continue
        st = normalize_seal_type(c)
        if st and st in verified_seal_types:
            out.append({"seal_type": st, "category": slot})
    return out


def _lamordia_slots(crafting):
    """Viktranium ("Lamordia") typed host slots from the crafting[] list. Each
    `"<Type> (<Category>)"` marker becomes `{type, category}`; deduped by
    (type, category) so the "(quarterstaff)" variant does not double a slot."""
    out, seen = [], set()
    for c in crafting or []:
        if not isinstance(c, str):
            continue
        m = _LAMORDIA_RE.match(c)
        if not m:
            continue
        key = (m.group(1), m.group(2))
        if key not in seen:
            seen.add(key)
            out.append({"type": m.group(1), "category": m.group(2)})
    return out


def _essence_slots(crafting):
    """Essence Crafting Trinket menus from the crafting[] list (#193/#599).

    Surfaced from the same labels the compendium shows, so the slots the solver
    fills are exactly the slots the item is documented to have. The
    verification gate is applied later, in build_dataset, where a record's
    verification is known.
    """
    return essence_pool.essence_slots(crafting)


def _nearly_complete(crafting):
    """U81 Nearly-Complete host category from `"Nearly Complete: <category>"`
    (the parametric single-affix choice slot). First marker wins; None if absent."""
    for c in crafting or []:
        if isinstance(c, str) and c.startswith(_NEARLY_PREFIX):
            return c[len(_NEARLY_PREFIX):].strip()
    return None


def _nc_per_item_slots(crafting, name, per_item_hosts):
    """Per-item Nearly Complete host markers (#371) from the crafting[] list.

    Gated on `per_item_hosts` (`{pool: {host name}}`, from
    `nearly_complete.per_item_hosts`) exactly as `_seal_slots` is gated on the
    verified seal types: a declared label whose pool has no entry for THIS item
    gets no marker, so the solver is never handed a slot it cannot fill. The 22
    such items are disclosed by name by the crafting-coverage gate rather than
    silently marked — see `src/crafting_coverage.py`.
    """
    out = []
    for c in crafting or []:
        if not (isinstance(c, str) and c in _NC_PER_ITEM_POOLS):
            continue
        if name in ((per_item_hosts or {}).get(c) or ()):
            out.append({"pool": c})
    return out


_LGS_CLASS_OF = {"Equipment": "accessory", "Weapon": "weapon"}


def _lgs_tiers(crafting):
    """The Legendary Green Steel tier slots a host declares, as
    `[{tier, item_class}, ...]` in (class, tier) order, deduped — one marker for
    both blank classes (#687): `T<n> (Equipment)` -> `accessory`, `T<n> (Weapon)`
    -> `weapon`. Only the tiers the item actually declares — a blank declaring
    two altars gets two slots. A real Thunder-Forged item declares no such label
    and gets nothing (#653)."""
    slots = set()
    for c in crafting or []:
        if not isinstance(c, str):
            continue
        m = _LGS_TIER_RE.match(c.strip())
        if m and m.group(2) in _LGS_CLASS_OF:
            slots.add((_LGS_CLASS_OF[m.group(2)], int(m.group(1))))
    return [{"tier": t, "item_class": k} for k, t in sorted(slots)]


def _slavers_slots(crafting):
    """#766 — Slaver's crafting typed host slots from the crafting[] list. Each
    `"(Legendary )Slaver's <Prefix|Suffix|Extra|Bonus> Slot"` label becomes
    `{slot, tier}` — the tier read from the LABEL, because `Legendary Chains` is
    ML 28 and an ML-derived tier would file it under the heroic pool. Deduped by
    (slot, tier); emitted in the catalog's slot order, heroic before legendary."""
    found = {}
    for c in crafting or []:
        parsed = slavers_mod.parse_label(c) if isinstance(c, str) else None
        if parsed:
            found[parsed] = None
    order = {s: i for i, s in enumerate(slavers_mod.SLOTS)}
    return [{"slot": s, "tier": t}
            for (s, t) in sorted(found, key=lambda k: (slavers_mod.TIERS.index(k[1]), order[k[0]]))]


def _slavers_set_bonus(crafting):
    """#766 — the Slaver's Set Bonus tier marker: `"Legendary Slaver's Set Bonus"`
    -> 'legendary', `"Slaver's Set Bonus"` -> 'heroic'. None if absent. The build
    turns it into a chosen-membership slot (membership.attach_slavers_set_bonus_slots)."""
    tiers = [t for t in (slavers_mod.parse_set_bonus_label(c) for c in crafting or []
                         if isinstance(c, str)) if t]
    if not tiers:
        return None
    return "legendary" if "legendary" in tiers else "heroic"


def _lost_purpose(crafting):
    """Vecna "Lost Purpose" tier marker: `"Legendary Lost Purpose"` -> 'legendary',
    `"Lost Purpose"` -> 'heroic'. None if absent."""
    for c in crafting or []:
        if c == "Legendary Lost Purpose":
            return "legendary"
    for c in crafting or []:
        if c == "Lost Purpose":
            return "heroic"
    return None


def _record(it, verified_seal_types, nc_per_item_hosts=None):
    it = set_catalog.correct_slice_dice_membership(it)
    slot = _slot(it.get("slot"))
    quests = it.get("quests") or []
    rec = {
        "name": it.get("name"),
        # --- native gear-planner block (canonical schema at rest) --------------
        "type": it.get("type"),
        "ml": it.get("ml"),
        "url": it.get("url"),
        "quests": list(quests),
        "affixes": _native_affixes(it.get("affixes")),
        "crafting": list(it.get("crafting") or []),
        "sets": list(it.get("sets") or []),
        "artifact": bool(it.get("artifact")),
        # --- derived-from-native fields the rest of the pipeline reads ---------
        "category": _category(slot),
        "slot": slot,
        "minimum_level": it.get("ml"),
        "binding": None,
        "location_quest": "; ".join(q for q in quests if isinstance(q, str)),
        "wiki_url": _WIKI_BASE + it.get("url", "") if it.get("url") else "",
        "augment_slots": _augment_slots(it.get("crafting"), it.get("augmentUpgrades")),
        # set membership -> "(set)" markers; the build resolves them against the
        # gear-planner set catalog (single source of truth).
        "enhancements": [f"{s} (set)" for s in (it.get("sets") or [])],
        "_source": "gear-planner",
        "_enriched": True,
    }
    seals = _seal_slots(it.get("crafting"), slot, verified_seal_types)
    if seals:
        rec["seal_slots"] = seals
    lam = _lamordia_slots(it.get("crafting"))
    if lam:
        rec["lamordia_slots"] = lam
    ess = _essence_slots(it.get("crafting"))
    if ess:
        rec["essence_slots"] = ess
    nc = _nearly_complete(it.get("crafting"))
    if nc:
        rec["nearly_complete"] = nc
        if nc == "Ability Score" and it.get("name") in ABILITY_MENUS:
            rec["nearly_complete"] = ABILITY_MENUS[it["name"]][0]
    ncp = _nc_per_item_slots(it.get("crafting"), it.get("name"), nc_per_item_hosts)
    if ncp:
        rec["nc_per_item_slots"] = ncp
    lp = _lost_purpose(it.get("crafting"))
    if lp:
        rec["lost_purpose"] = lp
    # #194/#687 — the Legendary Green Steel altar slots, one marker for both blank
    # classes; each slot names its tier AND the class of blank that takes it. The
    # registry asserts the pool's station (#653). Real Thunder-Forged items declare
    # no `T<n> (Weapon)` label, so they cannot pick this up.
    lgs = _lgs_tiers(it.get("crafting"))
    if lgs:
        rec["legendary_green_steel_tiers"] = lgs
    # #766 — Slaver's crafting: the four typed slots and the Set Bonus tier, both
    # read structurally from `crafting[]` (the label carries the tier).
    slv = _slavers_slots(it.get("crafting"))
    if slv:
        rec["slavers_slots"] = slv
    slv_set = _slavers_set_bonus(it.get("crafting"))
    if slv_set:
        rec["slavers_set_bonus"] = slv_set
    # #879 — an `[Upgraded]` twin names its base, its upgrader, and what the
    # wiki lists for the upgrade that nothing credits (the Mythic boosts).
    if it.get("upgraded_from"):
        rec["upgraded_from"] = it["upgraded_from"]
    # #915 — a dual-slot item (Chains, Five Rings, Shackles) is worn in either of
    # the two slots its wiki tips state; `slot` is the infobox one, `alt_slots` the
    # other. Read from the harvest (src/wiki_item_meta.py), never derived.
    worn = it.get("worn_slots")
    if worn:
        worn = [_slot(s) for s in worn]
        if slot not in worn:
            raise SystemExit(f"{it.get('name')!r}: worn_slots {worn!r} does not include its slot "
                             f"{slot!r} (#915) — the metadata overlay and the tips disagree")
        rec["alt_slots"] = [s for s in worn if s != slot]
    return rec


def _gp_dual_slot_pairs(raw):
    """#915 — names gear-planner ships as one record PER SLOT: two same-name,
    non-weapon records that differ in slot. The name dedup keeps one of them, so
    this is the other source's account of which items are dual-slot."""
    by = {}
    for it in raw:
        s = _slot(it.get("slot"))
        if s == "Weapon":
            continue
        by.setdefault(it.get("name"), set()).add(s)
    return {n: ss for n, ss in by.items() if len(ss) > 1}


def load_planner_items(path: str = RAW_PATH, verified_seal_types=None,
                       exclude_names=None, nc_per_item_hosts=None,
                       ml_corrections=None, extra_raw=None, harvest_meta=None, harvest_affixes=None):
    """Load and map the gear-planner raw dump into native pipeline records.
    `verified_seal_types` (seal types with a non-empty pool) gates which "Sealed
    in X" crafting entries become seal-slot hosts; default empty -> none.

    `exclude_names` are names owned by a host-pipeline seed that generates its own
    synthetic bodies *after* the build's name-keyed dedup (the Dinosaur Bone
    hosts). Such records are dropped here — the host seed owns the body.

    `extra_raw` are records the build derives in the dump's own shape — the
    `[Upgraded]` twins (#879) — mapped through the same `_record` so every
    downstream stage treats them exactly as it treats a native record.

    `harvest_affixes` is the enchantment shard from `src/harvest_affixes.py` (#907):
    the switched families' affixes as their own wiki pages state them, overlaid
    after the metadata so a correction they make redundant fails its stale guard.

    `harvest_meta` is `(shard, rulings)` from `src/harvest_meta.py` (#906): the
    item metadata our own wiki harvest read — minimum level, slot, type, quests —
    laid over the vendored records BEFORE the ML corrections run, so a correction
    the harvest has made redundant fails its own stale guard instead of applying
    twice. Its per-field coverage lands in `stats["harvest_meta"]`.

    Returns `(records, stats)` where `stats` reports intra-dump name collisions
    collapsed (name-keyed, first wins) and native host-marker counts, for coverage
    disclosure."""
    seal_types = set(verified_seal_types or ())
    excluded = set(exclude_names or ())
    nc_hosts = nc_per_item_hosts or {}
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    # Read BEFORE the overlay, which rewrites both records of a pair to the wiki slot.
    gp_dual = _gp_dual_slot_pairs(raw)
    harvest_stats = None
    if harvest_meta is not None:
        from src import harvest_meta as harvest_meta_mod
        raw, harvest_stats = harvest_meta_mod.apply(raw, harvest_meta[0], harvest_meta[1])
        if harvest_stats["problems"]:
            raise SystemExit("harvested item metadata no longer describes the vendored dump (#906):\n  "
                             + "\n  ".join(harvest_stats["problems"]))
    affix_stats = None
    if harvest_affixes is not None:
        from src import harvest_affixes as harvest_affixes_mod
        raw, affix_stats = harvest_affixes_mod.apply(raw, harvest_affixes)
        if affix_stats["problems"]:
            raise SystemExit("harvested enchantments no longer describe the vendored dump (#907):\n  "
                             + "\n  ".join(affix_stats["problems"][:10]))
    raw = raw + list(extra_raw or [])

    records, seen = [], set()
    collapsed = host_owned = 0
    seal_hosts = lamordia_hosts = nearly_hosts = lost_purpose_hosts = 0
    lgs_hosts = {"accessory": 0, "weapon": 0}
    slavers_hosts = {t: 0 for t in slavers_mod.TIERS}
    slavers_set_bonus_hosts = {t: 0 for t in slavers_mod.TIERS}
    nc_per_item_hosts_marked = 0
    ml_corr = load_ml_corrections() if ml_corrections is None else ml_corrections
    ml_corrected = set()
    for it in raw:
        name = it.get("name")
        if name in ml_corr and name not in seen:
            it = apply_ml_correction(it, ml_corr[name])
            ml_corrected.add(name)
        if name in excluded:
            host_owned += 1
            continue
        if name in seen:
            collapsed += 1
            continue
        seen.add(name)
        rec = _record(it, seal_types, nc_hosts)
        if rec.get("seal_slots"):
            seal_hosts += 1
        if rec.get("lamordia_slots"):
            lamordia_hosts += 1
        if rec.get("nearly_complete"):
            nearly_hosts += 1
        if rec.get("nc_per_item_slots"):
            nc_per_item_hosts_marked += 1
        if rec.get("lost_purpose"):
            lost_purpose_hosts += 1
        for _cls in {sl["item_class"] for sl in rec.get("legendary_green_steel_tiers") or []}:
            lgs_hosts[_cls] += 1
        for _t in {sl["tier"] for sl in rec.get("slavers_slots") or []}:
            slavers_hosts[_t] += 1
        if rec.get("slavers_set_bonus"):
            slavers_set_bonus_hosts[rec["slavers_set_bonus"]] += 1
        records.append(rec)

    # #915 — the two sources must agree on every dual-slot item: the wiki tips the
    # harvest read, and gear-planner's one-record-per-slot pairs. A pair the tips do
    # not state (or tips naming a different slot) fails the build rather than
    # shipping an item in one slot, or in a slot only one source claims.
    dual = {r["name"]: {r["slot"], *r["alt_slots"]} for r in records if r.get("alt_slots")}
    if harvest_meta is not None:
        # A wiki pair gear-planner ships as one record is not a disagreement: it is
        # what every item looks like once gear-planner's file is retired (#910).
        bad = sorted(n for n in gp_dual if dual.get(n) != gp_dual[n])
        if bad:
            raise SystemExit("dual-slot items disagree between the wiki tips and gear-planner (#915): "
                             + "; ".join(f"{n!r} wiki {sorted(dual.get(n) or [])} gp {sorted(gp_dual[n])}"
                                         for n in bad))

    stats = {
        "planner_records": len(records),
        "planner_dual_slot_items": len(dual),
        "planner_name_collisions_collapsed": collapsed,
        "planner_host_pipeline_names_excluded": host_owned,
        "planner_seal_hosts": seal_hosts,
        "planner_lamordia_hosts": lamordia_hosts,
        "planner_nearly_complete_hosts": nearly_hosts,
        "planner_nc_per_item_hosts": nc_per_item_hosts_marked,
        "planner_lost_purpose_hosts": lost_purpose_hosts,
        # #194/#687 — Legendary Green Steel blanks, by class: 8 accessory, 40 weapon.
        "planner_legendary_green_steel_hosts": dict(lgs_hosts),
        # #766 — Slaver's crafting: 3 typed-slot hosts per tier; 18 Set Bonus
        # carriers per tier (the 3 hosts plus 15 named items).
        "planner_slavers_hosts": dict(slavers_hosts),
        "planner_slavers_set_bonus_hosts": dict(slavers_set_bonus_hosts),
        "planner_ml_corrections_applied": len(ml_corrected),
    }
    if harvest_stats is not None:
        stats["harvest_meta"] = {k: v for k, v in harvest_stats.items() if k != "problems"}
    if affix_stats is not None:
        stats["harvest_affixes"] = {k: v for k, v in affix_stats.items() if k != "problems"}
    unmatched = sorted(set(ml_corr) - ml_corrected)
    if unmatched:
        raise ValueError(
            f"item_ml_corrections: {unmatched} match no gear-planner record — renamed "
            "or removed upstream; re-read the wiki before re-pointing")
    return records, stats
