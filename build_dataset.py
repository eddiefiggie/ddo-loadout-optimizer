#!/usr/bin/env python3
"""Dataset build pipeline for ddo-loadout-optimizer.

gear-planner is the sole item-data authority (the legacy base seed + wiki shards
were purged in U7). Reads the gear-planner raw mirror
(`data/seed/compendium/raw/gearplanner_{items,crafting,sets}.json`) and produces
`web/data/items.json`, the static dataset the web app fetches.

Pipeline: native gear-planner records (verbatim affix block) -> expand variants
(src.variants) -> per-affix verification gate + coverage (src.verify); crafting
families + augment pool sourced natively from the crafting catalog
(src.crafting_catalog).

Run:  python3 build_dataset.py
Output path is __file__-relative, so it works from any directory.
"""
from __future__ import annotations

import hashlib
import json
import os
import re

from src.variants import expand_dataset
from src import locus_manslayer, nonfunctional_markers, placeholder_labels
from src import wizardry_ranks
from src import fixed_power
from src import null_sickle
from src import perfected_helm
from src import cold_of_night
from src import qualifying_damage
from src import avithoul_bluff
from src import verify as verify_mod
from src import hunting_horn, skybreaker, rahl_bluff, wiki_armor_effects
from src import acquisition_origins
from src import colors as colors_mod
from src import set_parser as set_mod
from src import dino as dino_mod
from src import acquisition_filters
from src import adventure_packs as packs_mod
from src import wiki_links as wiki_links_mod
from src import crafting_lineage as lineage_mod
from src import dino_parser as dino_parser_mod
from src import nearly_complete as nc_mod
from src import viktranium as vik_mod
from src import seal as seal_mod
from src import legendary_green_steel as lgs_mod
from src import slavers as slavers_mod
from src import essence_pool as essence_mod
from src import essence_combined as essence_combined_mod
from src import essence_placements as essence_placements_mod
from src import essence_source as essence_source_mod
from src import roll_groups as roll_groups_mod
from src import membership as membership_mod
from src import augment_sets as augment_sets_mod
from src import compendium as compendium_mod
from src import band_frontier as band_mod
from src import set_catalog as set_catalog_mod
from src import harvest as harvest_mod
from src import material as material_mod
from src import race_requirement as race_req_mod
from src import speed_split as speed_split_mod
from src import parrying_split as parrying_split_mod
from src import riposte_split as riposte_split_mod
from src import dragons_edge_split as dragons_edge_split_mod
from src import heightened_awareness as heightened_awareness_mod
from src import command_split as command_split_mod
from src import affix_tooltip as affix_tooltip_mod
from src import tier_rename as tier_rename_mod
from src import absorption_split as absorption_split_mod
from src import elemental_resistance_split as er_split_mod
from src import enchantment_split as enchantment_split_mod
from src import umbrella as umbrella_mod
from src import spell_focus as spell_focus_mod
from src import compound_spell_evidence as compound_spell_evidence_mod
from src import cross_add as cross_add_mod
from src import provenance as provenance_mod
from src import value_corrections as value_corrections_mod
from src import name_corrections as name_corrections_mod
from src import set_tier_folds as set_tier_folds_mod
from src import split_mechanics as split_mechanics_mod
from src import untyped_rankable as untyped_rankable_mod
from src import utility_procs as utility_procs_mod
from src import dr_qualifiers as dr_qualifiers_mod
from src import type_corrections as type_corrections_mod
from src import augment_acquirability as acquirability_mod
from src import conditional_quarantine as cond_quarantine_mod
from src import legendary_fold as legendary_fold_mod
from src import viktranium_pool_corrections as vik_pool_mod
from src import no_drop_source as no_drop_source_mod
from src import planner_items as planner_mod
from src import variants as variants_mod
from src import vocabulary as vocabulary_mod
from src import crafting_catalog as crafting_catalog_mod
from src import dino_native as dino_native_mod
from src import container_registry as container_registry_mod
from src import craft_identity as craft_identity_mod
from src import crafting_coverage as crafting_coverage_mod
from src import crafted_twins as crafted_twins_mod
from src import upgraded_items as upgraded_items_mod
from src import dual_slot as dual_slot_mod
from src import roman_lore as roman_lore_mod
from src import wiki_supplement as wiki_supplement_mod
from src import ring_exclusivity as ring_exclusivity_mod
from src import weapon_exclusivity as weapon_exclusivity_mod
from src import harvest_meta as harvest_meta_mod
from src import harvest_affixes as harvest_affixes_mod
import re as _re

import collections

HERE = os.path.dirname(os.path.abspath(__file__))
COMPENDIUM_DIR = os.path.join(HERE, "data", "seed", "compendium")
# Wildcard set-piece pools (Gem of Many Facets family) — a small wiki-sourced seed,
# since gear-planner carries 0 sets for the Gem (docs/wiki-evidence/gem-of-many-facets.md).
JOKER_SEED_PATH = os.path.join(HERE, "data", "seed", "joker_sets.json")
# Output lands inside web/ so that directory is a self-contained, deployable
# site root (GitHub Pages serves web/ as the root; the app fetches data/ relatively).
OUT_PATH = os.path.join(HERE, "web", "data", "items.json")

# Rankable-affix vocabulary constants (formerly src/vocab.py, purged in U7). The
# STAT_ALIASES canonicalization moved to the web picker (affix_aliases.json, U6.5);
# these two closed sets only gate which native affix NAMES surface as picker
# suggestions and are not a schema remap.
CORE_STATS = {
    "Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma",
    "Deadly", "Seeker", "Accuracy", "Dodge", "PRR", "MRR",
    "Physical Sheltering", "Magical Sheltering", "Fortification",
    "Melee Power", "Ranged Power", "Doublestrike", "Doubleshot",
    "Sheltering", "Well Rounded", "False Life", "Healing Amplification",
    "Armor-Piercing", "Devotion", "Nullification", "Potency",
    # NOT here, deliberately — both were offered in the picker and could never score:
    #
    #   "Spell Power" — no item carries a bare "Spell Power"; the catalog stores the
    #     CONCRETE spell powers, and the ones worth ranking (Devotion, Nullification,
    #     Potency) are listed above. Do NOT "fix" this by adding the name to
    #     src/umbrella.py's _UMBRELLA — that set drives _expand_affix, so it would
    #     rewrite every matching affix into the six ability scores.
    #   "Vitality" — a bonus TYPE, not a stat name. It appears ~149 times as
    #     affixes[].type (the Vitality-typed False Life family) and zero times as an
    #     affix NAME, so ranking it was guaranteed zero. This is the collision
    #     documented in docs/solutions/logic-errors/bonus-type-vocabulary-collides-
    #     with-bare-stat.md. It stays on the curated `distinct` list so it is still
    #     never merged into False Life — that ruling is unchanged; it simply is not
    #     a rankable target.
    # U5 (#140) — minted by boolean-composite decomposition. `Concealment` appears
    # on no item affix directly; it is written onto items carrying Blurry / Lesser
    # Displacement at the web/dataset.js normalize seam (see
    # docs/wiki-evidence/boolean-composites.md). Without it here the components
    # would be written and still be unrankable, so the player could not ask for it.
    "Concealment",
    # Augment-only magnitude stats. `rankable_affixes` counts WORN items only, so a
    # real stat that happens to ship exclusively on augments reads to the heuristic
    # like a one-off weapon proc and is filtered out. Eldritch Blast Dice is the
    # clearest case: it is the Warlock damage stat (wiki: "Each additional 'Blast
    # Die' improves your base Eldritch Blast damage by 1d8"), it carries real
    # magnitudes and bonus types (Profane 1/3 on the Lunar gems, Artifact 1/3 on the
    # Solar), and it appears on four augments and zero worn items. Without this the
    # solver scores those gems at nothing, leaves the Sun slot empty, and still
    # reports the loadout as optimal — because no priority the player can express
    # maps to what the gem grants.
    #
    # This is one instance of a class: 36 magnitude stats are currently invisible for
    # the same reason. The rest are deliberately NOT added here — widening the gate
    # to count augment sources is the general fix and wants its own review.
    "Eldritch Blast Dice",
    # The rest of the same class — each ships on a purpose-built named gem whose
    # entire identity is granting that stat ("Solar Gem of Strikethrough", "Solar
    # Gem of Sneak Attack Dice"), in Heroic/Epic/Legendary tiers. That is the
    # opposite of the one-off weapon proc the two-item filter exists to reject; the
    # filter misses them because it counts WORN items and these reach gear by
    # other routes -- mostly augments, though Sneak Attack Dice also ships on
    # worn armor via the Dolorous/Fang crafting families, so widening the gate
    # to count augment sources alone would not cover every entry here.
    "Imbue Dice",                    # Ranger/Inquisitive analogue of Blast Dice
    "Strikethrough",
    "Sneak Attack Dice",
    "Sneak Attack Damage",
    "Missile Deflection",
    "Rune Arm DCs",
    # `Spell Critical Damage` (#672) left this list at #876: U81.4 makes it
    # per-element, so it expands into the ten Intensities and has no carrier left
    # to rank (src/spell_focus.py; docs/wiki-evidence/set-bonus-universal-per-element.md).
    "Damage to helpless enemies",
    "Dodge Cap",
    "Magical Sheltering Cap",
    "Max Dex Bonus",
    # DELIBERATELY EXCLUDED — `Armor Class (%)`, `False Life (%)`, and
    # `Maximum Spell Points (%)`. Each carries `unit: None`, so the solver would
    # score a percentage as a flat magnitude, and each shadows a flat sibling under
    # a different affix name — so a player ranking both `Armor Class` and
    # `Armor Class (%)` gets two independent buckets that never compose, and a
    # reported total whose meaning the model does not carry. `Maximum Spell
    # Points (%)` is worse: its flat base has zero sources and is not tracked at
    # all. Ranking them needs percentage-unit support first.
}
# Recognized-but-not-rankable bonus types: present on items but kept out of the
# picker vocabulary (a user never ranks a weapon-damage/penalty descriptor).
NON_RANKABLE_TYPES = {
    "Penalty", "Sneak Attack", "Bludgeoning", "Piercing", "Slashing",
    "Good", "Evil", "Lawful", "Chaotic",
}


GEARPLANNER_ITEMS_PATH = os.path.join(HERE, "data", "seed", "compendium", "raw", "gearplanner_items.json")
VOCAB_REGISTRIES_PATH = os.path.join(HERE, "data", "seed", "compendium", "vocab_registries.json")


# U2 (#136 batch) — upstream gear-planner passthrough noise: an affix NAME that
# carries no information (a wiki filler placeholder, or a bare enhancement "plus"
# the planner stored as its own name). Mirrors `isNoiseAffix` in web/dataset.js
# EXACTLY — that filter drops these from item affixes at load, and this one keeps
# them out of the EMITTED registry, which is the last surface still offering them
# to the picker's free-typed `known` set. Keep the two rules in sync: if they
# drift, a name the client strips can still be typed as a priority.
NOISE_AFFIX_NAMES = frozenset({"See the item description page for details."})
_BARE_NUMBER_NAME = re.compile(r"^[+-]?\d+%?$")


def is_noise_affix_name(name: str) -> bool:
    """True for an affix NAME that is passthrough noise rather than a stat."""
    n = (name or "").strip()
    return n in NOISE_AFFIX_NAMES or bool(_BARE_NUMBER_NAME.match(n))


def load_affix_vocabulary(path=None) -> tuple:
    """U5 — the affix-name registry + the variant->canonical alias table the web
    priority-picker consumes. The registry is the frozen checked-in affix-name
    vocabulary (``vocab_registries.json``); the alias map is the curated
    ``affix_aliases.json`` (``load_affix_aliases``). Emitting them to the dataset
    lets the picker canonicalize a typed/selected target to the ONE name gear,
    augments, and crafting all carry — so a single target matches every source.
    Deterministic (sorted list from a checked-in file; dict order from the file).

    #374/KTD5 — the frozen section is UNIONED with the curated
    ``local_affix_names`` section (``vocabulary.local_affix_names``, which
    validates each entry back to a rename or a local fold). This registry is the
    vocabulary ``cross_add_map`` bounds its targets to (``:1529``), and that
    family fails in two different ways when one of our canon names leaves raw:
    an absent ``spell_focus.SPELLPOWERS`` entry raises ``SystemExit``, while an
    absent ``LORE_ROSTER`` entry is dropped SILENTLY. The union is a no-op until
    upstream's refreshed vocabulary lands — every minted name is still in
    ``affix_names`` today."""
    table = vocabulary_mod._load(path or VOCAB_REGISTRIES_PATH)
    registry = sorted(set(table.get("affix_names", []))
                      | set(vocabulary_mod.local_affix_names(table)))
    # U2 — filter noise names HERE, at the emit site, not in generate_registries().
    # `check_referential_integrity()` validates every raw affix name against the
    # frozen checked-in registry as its baseline, so removing names at generation
    # would make that baseline reject data it must accept. Filtering on the way out
    # keeps the frozen file intact as the integrity baseline while keeping the
    # noise out of the picker's free-typed `known` set.
    # Keep the new Palisade source label out of the emitted registry for catalog parity.
    registry = [n for n in registry if not is_noise_affix_name(n)
                and n not in nonfunctional_markers.DISABLED_NAMES and n not in placeholder_labels.LABELS
                and n not in (hunting_horn.MARKER, skybreaker.MARKER, "Curse Absorption")]
    alias_map, _distinct = vocabulary_mod.load_affix_aliases()
    return registry, alias_map


def assert_crafting_vocab() -> int:
    """Referential-integrity gate for the crafting-slot + augment vocabularies
    (U2/R14/R12), against the FROZEN checked-in registries. Every gear-planner
    item `crafting[]` marker must resolve to the crafting-slot registry, and every
    augment stone in the `<Color> Augment Slot` pools to the augment registry — an
    unknown reference fails the build (new-slot/new-augment event). Non-mutating;
    returns the count of references validated."""
    items = harvest_meta_mod.load_structural_roster(GEARPLANNER_ITEMS_PATH)
    for item in items:
        item["crafting"] = slavers_mod.crafting_labels(item)
    crafting = crafting_catalog_mod.load_catalog()
    slot_reg = vocabulary_mod._load(vocabulary_mod.CRAFTING_SLOT_REGISTRY_PATH)
    aug_reg = vocabulary_mod._load(vocabulary_mod.AUGMENT_REGISTRY_PATH)
    return vocabulary_mod.check_crafting_integrity(items, crafting, slot_reg, aug_reg)


def _raw_planner_items():
    """#364 — the raw gear-planner item dump, for carrying native item-quality
    fields onto synthetic bodies that replace a same-named record."""
    return harvest_meta_mod.load_structural_roster(GEARPLANNER_ITEMS_PATH)


def assert_affix_synonyms() -> int:
    """Referential-integrity gate for upstream's affix-synonym table (U6), against
    the FROZEN checked-in registry. Upstream folds distinct game mechanics under one
    affix name — `Speed` <- `Striding` is the fold that produced #154 — so a changed
    fold is a data-semantics event that must not land silently. Any added, removed,
    or re-pointed mapping fails the build. Non-mutating; returns the count validated."""
    return vocabulary_mod.check_affix_synonyms(
        vocabulary_mod.load_live_affix_synonyms(),
        vocabulary_mod._load(vocabulary_mod.AFFIX_SYNONYMS_REGISTRY_PATH))


def _local_synonym_corpus():
    """`(exact_names, free_text)` — every place a `local_affix_synonyms` fold can bite.

    `exact_names` are structured affix `name` / `stat` values: the three raw
    gear-planner sources plus the curated augment-set seed. `free_text` is the
    verbatim wiki tier text the Dino seam parses, where a spelling is embedded in
    a sentence rather than stored as a name. Split because the two need different
    match modes — see `vocabulary.check_local_synonym_staleness`.
    """
    exact = set()
    for src in vocabulary_mod._sources():
        for a in name_corrections_mod._iter_affix_dicts(src):
            if isinstance(a.get("name"), str):
                exact.add(a["name"])
    _aug_sets = vocabulary_mod._load(membership_mod.AUGMENT_SETS_PATH).get("sets") or {}
    for spec in _aug_sets.values():
        if not isinstance(spec, dict):
            continue
        for a in spec.get("affixes") or []:
            if isinstance(a, dict) and isinstance(a.get("stat"), str):
                exact.add(a["stat"])
    free_text = [sa.get("tier_text") for sa
                 in dino_native_mod.native_dino_seed().get("set_augments") or []]
    for definition in set_catalog_mod.load_wiki_definitions().values():
        if "piece_bonuses" in definition:
            free_text.extend(definition["piece_bonuses"].values())
    return exact, [t for t in free_text if isinstance(t, str)]


def assert_local_affix_synonyms() -> int:
    """#374 — the staleness guard `local_affix_synonyms` never had.

    `assert_affix_synonyms` above diffs the UPSTREAM section against the frozen
    registry, so it says nothing about the repo-reviewed local section. A local
    fold whose spelling has left the corpus is a silent no-op, and upstream's
    consolidation of the helpless family retires most of the #305 spellings in one
    refresh. Non-mutating; returns the count of declared synonyms validated."""
    exact, free_text = _local_synonym_corpus()
    return vocabulary_mod.check_local_synonym_staleness(
        vocabulary_mod._load(vocabulary_mod.AFFIX_SYNONYMS_REGISTRY_PATH),
        exact, free_text)


GAP_CORRECTIONS_PATH = os.path.join(HERE, "data", "seed", "gap_corrections.json")
CANNITH_TIERS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "cannith_challenge_tiers.json")
VALUE_CORRECTIONS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "item_value_corrections.json")
NAME_CORRECTIONS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "affix_name_corrections.json")
SPLIT_MECHANICS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "split_mechanic_disclosures.json")
TYPE_CORRECTIONS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "affix_type_corrections.json")
ACQUIRABILITY_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "augment_acquirability.json")
COND_QUARANTINE_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "conditional_affix_quarantine.json")
# #365 — curated wiki-sourced Viktranium pool relocations (misfiled options).
VIK_POOL_CORRECTIONS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "viktranium_pool_corrections.json")
# #262 — per-item wiki verdicts for the "no known live drop source" disclosure.
NO_DROP_SOURCE_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "no_drop_source.json")
UNTYPED_RANKABLE_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "untyped_rankable.json")
# #91 (Utility tier) — adjudication of untyped weapon/off-hand proc names, the
# population untyped_rankable's worn-slot rule deliberately excludes.
UTILITY_PROCS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "utility_procs.json")
SPEED_SHARD_PATH = os.path.join(HERE, "data", "seed", "compendium", "speed_enchantment.json")
PARRYING_SHARD_PATH = os.path.join(HERE, "data", "seed", "compendium", "parrying_version.json")
RIPOSTE_SHARD_PATH = os.path.join(HERE, "data", "seed", "compendium", "riposte_version.json")
DRAGONS_EDGE_SHARD_PATH = os.path.join(HERE, "data", "seed", "compendium", "dragons_edge_version.json")
RING_EXCLUSIVITY_SHARD_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "ring_exclusivity.json")
#: #442's retired allowlist, read ONLY as corroboration for the blocklist that
#: replaced it — never to decide duplicability. See src/ring_exclusivity.check.
DUPLICABLE_RINGS_CORROBORATION_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "duplicable_rings.json")
HEIGHTENED_AWARENESS_SHARD_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "heightened_awareness.json")
SPEED_AUGMENT_SHARD_PATH = os.path.join(HERE, "data", "seed", "compendium", "speed_augment.json")
# #199 — wiki-sourced intrinsic in-game stat ceilings (Doublestrike 100). Emitted
# to metadata so the solver can merge them into cappedStats as a third source
# beside the armor dodge cap and the player's own caps, tighter-of-the-three.
# The shard also records the stats whose ceiling the wiki REFUSES to state, which
# is most of them; see docs/wiki-evidence/intrinsic-stat-caps.md for why that half
# matters as much as the confirmed one.
INTRINSIC_STAT_CAPS_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "intrinsic_stat_caps.json")
# #249 — per-item Sonic flag for `Elemental Absorption`, which names four elements
# on some carriers and five on others behind an identical visible cell.
ABSORPTION_SHARD_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "elemental_absorption.json")
# #191 — per-affix element sets for `Elemental Resistance`, the resistance twin
# of the absorption compound: four elements on most carriers, five behind the
# template's `4=` switch, and per-TYPE readings because two carriers bear both.
ER_SHARD_PATH = os.path.join(
    HERE, "data", "seed", "compendium", "elemental_resistance.json")
MATERIAL_SHARD_PATH = os.path.join(HERE, "data", "seed", "compendium", "item_material.json")
MATERIAL_CLASS_PATH = os.path.join(HERE, "data", "seed", "compendium", "material_classification.json")
# R18 (#740) — the race gate's two evidence layers: the wiki's verbatim string
# (#749's harvest) and the curated reading of each value. Separate on purpose, so a
# refreshed harvest carrying a new value fails the build instead of falling through.
RACE_SHARD_PATH = os.path.join(HERE, "data", "seed", "compendium", "race_requirement.json")
RACE_VOCAB_PATH = os.path.join(HERE, "data", "seed", "compendium", "race_vocabulary.json")
# The slots the material gate covers (#162). Docents are the Forged body slot and
# the oath is moot for Forged, so they stay out.
SHIELD_TYPES = {"Bucklers", "Small shields", "Large shields", "Tower shields"}
BODY_ARMOR_TYPES = {"Cloth armor", "Light armor", "Medium armor", "Heavy armor"}


def load_cannith_tiers(path: str = CANNITH_TIERS_PATH) -> dict:
    """#313 — the Cannith Challenge upgrade-tier overlay.

    gear-planner emits NO enchantments for a Vaults of the Artificers item whose wiki
    page uses the `Upgradeable - Tier N` layout — only a marker affix (`VotAU` on worn
    gear, `Upgradeable - Tier` on weapons). 97 of the 140 Vaults variants reach the
    solver carrying nothing scorable; this overlay covers the 33 WORN ones.

    This is the SECOND sanctioned additive overlay, and it is a different case from
    `gap_corrections`: that one restores affixes gear-planner under-parsed on items it
    otherwise read, this one supplies affixes for items it read as empty. Neither ever
    overwrites a native affix.

    #591 — the same entries carry the item's tier-granted AUGMENT SLOTS as
    `crafting[]` labels (`slots`). A slot is host capacity, not an affix: it has no
    bonus type to source and no value to verify, and the solver already bounds each
    colour's augment placements by the slots the equipped items carry. The overlay
    appends them to the record's own `crafting[]` so `planner_items` lifts and
    `colors` normalizes them exactly as it does a natively-parsed slot.

    Returns `{item_name: {"affixes": [{name,type,value}, …], "slots": [label, …]}}`,
    keeping an entry that has either. Missing file -> {}."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return _cannith_overlay(raw.get("items") or {})


def _cannith_overlay(items):
    out = {}
    for name, entry in items.items():
        rows = [{"name": a["name"], "type": a["type"], "value": str(a["value"])}
                for a in entry.get("final") or []]
        for grant in entry.get("direct_final", []):
            row = {k: grant[k] for k in ("name", "type")}
            row["value"] = str(grant["value"])
            if "via" in grant:
                row["via"] = grant["via"]
            rows.append(row)
        slots = [str(x) for x in entry.get("slots") or []]
        if rows or slots:
            out[name] = {"affixes": rows, "slots": slots}
    return out


def apply_cannith_tiers(records: list, overlay: dict, known_slots=None) -> dict:
    """Apply the #313 overlay ADDITIVELY, with the same anti-double-count guard.

    An overlay affix is SKIPPED when the record already carries that `(name, type)`,
    so a future upstream refresh that starts parsing these tiers cannot produce a
    doubled value — the overlay simply goes quiet, item by item, and the coverage
    numbers in `metadata` say so.

    #591 — augment slots are appended to the record's `crafting[]` under the same
    rule, per item rather than per label: a record that ALREADY carries any
    `"<Color> Augment Slot"` marker is one upstream has started parsing, and the
    overlay's slots are skipped wholesale rather than counted against it one by one
    (two Green slots on one item would be a real fact the wiki could state, so a
    per-label dedupe is not a double-count guard, it is a guess). `known_slots`, when
    given, is the frozen crafting-slot registry: a label outside it fails the build,
    because the overlay runs AFTER `assert_crafting_vocab` validates the native
    markers and must not become the one path a new slot vocabulary skips."""
    by_name = {}
    for r in records:
        by_name.setdefault(r.get("name"), r)
    items_filled = affixes_added = affixes_skipped = 0
    items_slotted = slots_added = slots_skipped = 0
    for name in sorted(overlay):
        rec = by_name.get(name)
        if rec is None:
            continue
        entry = overlay[name]
        existing = {(a.get("name"), a.get("type")) for a in rec.get("affixes") or []}
        added = 0
        for aff in entry["affixes"]:
            key = (aff["name"], aff["type"])
            if key in existing:
                affixes_skipped += 1
                continue
            rec.setdefault("affixes", []).append(dict(aff))
            existing.add(key)
            added += 1
        if added:
            items_filled += 1
            affixes_added += added
        slots = entry.get("slots") or []
        if slots:
            for label in slots:
                if known_slots is not None and label not in known_slots:
                    raise ValueError(
                        f"cannith tier overlay: {name!r} grants {label!r}, which is not in "
                        "the frozen crafting-slot registry (new-slot event)")
            native = [c for c in rec.get("crafting") or []
                      if isinstance(c, str) and c.endswith(" Augment Slot")]
            if native:
                slots_skipped += len(slots)
            else:
                rec.setdefault("crafting", []).extend(slots)
                # The planner record lifted `augment_slots` from `crafting[]` when it
                # was built, before this overlay ran. Re-run the SAME lift rather
                # than extending the list by hand, so there is one derivation rule
                # and this path cannot drift from it.
                rec["augment_slots"] = planner_mod._augment_slots(rec["crafting"], rec.get("augmentUpgrades"))
                items_slotted += 1
                slots_added += len(slots)
    return {
        "items_filled": items_filled,
        "affixes_added": affixes_added,
        "affixes_skipped_already_present": affixes_skipped,
        # #591 — the augment-slot half: how many items gained their tier slots, and
        # how many labels went on. `slots_skipped_already_present` counts labels an
        # upstream-parsed record made redundant; nonzero means the wiki half and
        # gear-planner now disagree about who owns these slots, and is worth a look.
        "items_slotted": items_slotted,
        "slots_added": slots_added,
        "slots_skipped_already_present": slots_skipped,
        "overlay_items": sorted(overlay),
        "missing_from_roster": sorted(n for n in overlay if by_name.get(n) is None),
    }


def load_gap_corrections(path: str = GAP_CORRECTIONS_PATH) -> dict:
    """U7.5 — the sanctioned minimal exception to gear-planner sole-authority (U7).

    gear-planner's parser UNDER-parses a small number of collision items — it
    genuinely LACKS affixes those items really have (spot-validated against the
    live DDO wiki, e.g. Ophael's Cincture's all-ability-scores block). This overlay
    restores ONLY those genuinely-missing affixes, sourced from the retired
    hand-verified base seed. It does NOT restore affixes gear-planner already
    carries under a different type/synonym name — those "downgrades" were the
    correct removal of Insightful/Insight-class double-counts (U4b) and must stay.

    Returns `{item_name: [{name,type,value}, …]}` (the `_*` meta keys stripped).
    Missing file -> {} (the overlay is optional; the build stays deterministic)."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {k: v for k, v in raw.items() if not k.startswith("_")}


def apply_gap_corrections(records: list, corrections: dict) -> dict:
    """Apply the U7.5 gap-correction overlay ADDITIVELY and DETERMINISTICALLY.

    For each native record whose name is a correction key, APPEND the gap affixes
    to that record's native `affixes` — never overwrite an existing gear-planner
    affix. Anti-double-count guard: an overlay affix is SKIPPED when the record
    already carries that exact `(name, type)` (guards against re-introducing the
    double-counts U4b/U7 removed). Mutates `records` in place; returns a coverage
    dict (items corrected, affixes added, per-ML distribution, skipped count)."""
    by_name = {}
    for r in records:
        by_name.setdefault(r.get("name"), r)  # first wins (matches loader dedup)
    items_corrected = affixes_added = affixes_skipped = 0
    ml_distribution = collections.Counter()
    # Deterministic iteration: sorted by item name.
    for name in sorted(corrections):
        rec = by_name.get(name)
        if rec is None:
            continue  # correction targets an item not in the roster — no-op
        existing = {(a.get("name"), a.get("type"))
                    for a in rec.get("affixes") or []}
        added_here = 0
        for aff in corrections[name]:
            key = (aff.get("name"), aff.get("type"))
            if key in existing:
                affixes_skipped += 1  # anti-double-count: gear-planner already has it
                continue
            rec.setdefault("affixes", []).append(
                {"name": aff.get("name"), "type": aff.get("type"), "value": aff.get("value")})
            existing.add(key)
            added_here += 1
        if added_here:
            items_corrected += 1
            affixes_added += added_here
            ml_distribution[rec.get("ml")] += added_here
    return {
        "items_corrected": items_corrected,
        "affixes_added": affixes_added,
        "affixes_skipped_already_present": affixes_skipped,
        "ml_distribution": {str(k): v for k, v in sorted(
            ml_distribution.items(), key=lambda kv: (kv[0] is None, kv[0]))},
        "corrected_items": sorted(
            n for n in corrections if by_name.get(n) is not None),
    }


SOURCE_PROVENANCE_PATH = os.path.join(HERE, "data", "seed", "compendium", "raw", "SOURCE.json")


def load_source_provenance(path: str = SOURCE_PROVENANCE_PATH) -> dict:
    """Provenance of the gear-planner raw seeds: upstream repo + commit/date, import
    date, and the DDO official update the snapshot reflects. Surfaced into
    `metadata.provenance` so the dataset declares its freshness and game-version
    (a static snapshot goes stale ~1 day/day until re-imported). Missing -> {}."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return {k: v for k, v in raw.items() if not k.startswith("_")}


def _is_numeric(v) -> bool:
    if isinstance(v, (int, float)):
        return True
    if isinstance(v, str):
        try:
            float(v.strip().rstrip("%"))
            return True
        except ValueError:
            return False
    return False


def _well_formed_stat(name: str) -> bool:
    """Reject names that are obviously leaked partial effect text rather than a
    stat: unbalanced parentheses/brackets (e.g. "Invisibility (Protection")."""
    return name.count("(") == name.count(")") and name.count("[") == name.count("]")


def rankable_affixes(planner_records, untyped_allow=frozenset(), variants=None) -> list:
    """Rankable-affix vocabulary: the affix names a user meaningfully ranks as a
    priority, read from the NATIVE gear-planner affix block. Filters: a magnitude
    bonus type (not Bool/boolean presence, not a non-rankable weapon/penalty
    descriptor), a numeric value, a well-formed name, and presence on at least two
    distinct items (a real stat is shared across gear; a one-off named proc is not).
    CORE_STATS are always included regardless of item count.

    `untyped_allow` (#227) is the adjudicated exception to the untyped skip below —
    names verified against the wiki as real worn-gear magnitudes. They still have to
    clear every other filter; the allow-list only buys them past the type check.

    `variants` (#675) adds the SET-BONUS half this list has always claimed to carry.
    The docstring at `web/dataset.js` calls this the "curated item/scaling/set-bonus
    vocabulary", but only item affix blocks were ever counted, so a stat carried by
    named sets alone reached `known` (via `_itemAffixTriples`) and never
    `suggestions` — 16 of them, including `Melee Diversion` at ten sets and
    `Sneak Attack` at five. A player had to already know the name to rank it.

    Set occurrences are counted by DISTINCT SET, never per item. A set grants its
    bonus on every piece, so per-item counting would let a single set clear the
    two-source bar three times over on its own pieces and re-admit exactly the
    one-off names the bar exists to keep out."""
    counts = collections.Counter()
    for r in planner_records or []:
        seen = set()
        for a in r.get("affixes") or []:
            bt = a.get("type")
            # Skip presence (Bool), non-rankable descriptors, and NULL/empty-typed
            # affixes — the latter are overwhelmingly weapon procs/banes (Holy,
            # Vampirism, ...), not rankable magnitude stats, so they stay out of the
            # picker suggestions (a user never ranks a proc).
            #
            # #227 — the premise holds in aggregate but has exceptions: `Enhanced Ki`
            # is a genuine worn magnitude on 19 variants that no player could rank
            # because it happens to arrive untyped. An adjudicated, wiki-verified name
            # is admitted; everything else untyped still goes. Membership is checked
            # against the affix NAME, so the exception cannot widen to a whole type.
            # #374 — the 2026-08-18 refresh re-encoded the type field: upstream used
            # to OMIT `type` for an untyped affix and now emits the literal string
            # "Untyped" (key-less affixes 5709 -> 90, "Untyped" 148 -> 886). Both
            # spellings mean the same thing, so both must read as untyped here —
            # otherwise 886 affix occurrences stop being filtered and arrive as
            # rankable stats typed "Untyped", turning procs and flags into stackable
            # bonuses. src/set_catalog.py and src/membership.py already treat the
            # literal marker this way; these two sites simply predate the change.
            untyped = bt in (None, "", "Untyped")
            if untyped and a.get("name") in untyped_allow:
                pass
            elif untyped or bt in ("boolean", "Bool") or bt in NON_RANKABLE_TYPES:
                continue
            if not _is_numeric(a.get("value")):
                continue
            stat = a.get("name")
            if stat and _well_formed_stat(stat):
                seen.add(stat)
        counts.update(seen)
    # #675 — the set-bonus half, counted by distinct SET name so a set's own pieces
    # cannot vote more than once. Same filters as the item pass above: these tiers
    # are legacy-shaped ({stat, bonus_type}), so read that shape rather than the
    # native one. Deliberately no untyped_allow branch here: that exception was
    # adjudicated against worn-gear affix blocks, and widening it to a channel it
    # was never reviewed for is exactly the silent scope creep it guards against.
    sets_by_stat = collections.defaultdict(set)
    for v in variants or []:
        for tier in v.get("parsed_set_bonuses") or []:
            set_name = tier.get("set")
            if not set_name:
                continue
            for a in tier.get("affixes") or []:
                bt = a.get("bonus_type")
                if bt in (None, "", "Untyped") or bt in ("boolean", "Bool") or bt in NON_RANKABLE_TYPES:
                    continue
                if not _is_numeric(a.get("value")):
                    continue
                stat = a.get("stat")
                if stat and _well_formed_stat(stat):
                    sets_by_stat[stat].add(set_name)
    for stat, set_names in sets_by_stat.items():
        counts[stat] += len(set_names)
    names = {s for s, c in counts.items() if c >= 2}
    names |= set(CORE_STATS)
    # U1 (#136) — drop umbrella names. `src/umbrella.py` expands them into the six
    # concrete abilities at build time, so NO item can ever carry one; offering the
    # name gives the player a priority guaranteed to score zero. The picker
    # redirects to the abilities instead (metadata.expanded_away_names).
    names = {s for s in names if not umbrella_mod.is_umbrella(s)}
    # #205 — same rule for the universal spell-DC names, expanded into the seven
    # schools by src/spell_focus.py.
    names = {s for s in names if not spell_focus_mod.is_universal(s)}
    return sorted(names)


def _expand_war_wizard_sp(variants, records):
    # #1337: preserve the two Bool priorities. The authenticated tooltips
    # give a stacking exception by name, without supplying a bonus type.
    from src import wiki_literal_grants as literal

    receipts = literal._rows(literal.RECEIPTS)
    for name, slot, revision, marker, amount in (
        ("War Wizard's Amulet", "Necklace", 690579, "Greater Elemental Spell Power", 100),
        ("War Wizard's Bracers", "Bracers", 635768, "Elemental Spell Power", 50),
    ):
        hosts = [v for v in variants if v["source_item"] == name]
        proof = receipts[name]
        occurrence = proof["occurrences"][0]
        tooltip = (f"{marker}{marker}: Harnessing a small amount of the power and potential of the raw "
                   f"elements, this item gives you a +{amount} bonus to your maximum spell points. "
                   f"This stacks with all other bonuses except {marker}.")
        if (len(hosts) != 1 or records[name]["revid"] != revision or proof["revision"] != revision
                or (occurrence["position"], occurrence["raw"], occurrence["printed"]) != (2, 0, marker)
                or occurrence["tooltip"].replace("except  ", "except ") != tooltip):
            raise ValueError(f"{name}: review maximum spell point source and stacking")
        host = hosts[0]
        grants = host["affixes"]
        if ((host["variant_id"], host["ml"], host["slot"]) != (name, 20, slot)
                or [(a["stat"], a["bonus_type"], a["value"]) for a in grants
                    if a["stat"] in (marker, "Wizardry")] != [(marker, "Bool", 1)]):
            raise ValueError(f"{name}: review maximum spell point host and grants")
        grants.append(dict(stat="Wizardry", bonus_type=None, value=amount, unit="flat", stack_group=marker))


def _expand_murderous_edge(variants, records):
    # #1332: the authenticated printed occurrence explicitly names Metalline.
    # A shared marker name on a different weapon is insufficient evidence.
    from src import wiki_literal_grants as literal

    receipts = literal._rows(literal.RECEIPTS)
    marker = "Murderous Edge"
    tooltip = ("Murderous EdgeMurderous Edge: On hit: 16d6 Slashing Damage. "
               "This item is considered Metalline, bypassing all kinds of material damage resistance.")
    for name, revision, weapon_type in (
        ("The Cleaving Claw", 678377, "Kamas"),
        ("The Reaper of Lives", 700887, "Sickles"),
    ):
        hosts = [v for v in variants if v["source_item"] == name]
        proof = receipts[name]
        if (len(hosts) != 1 or records[name]["revid"] != revision or proof["revision"] != revision
                or [(o["position"], o["raw"], o["printed"], o["tooltip"]) for o in proof["occurrences"]]
                != [(1, 0, marker, tooltip)]):
            raise ValueError(f"{name}: review Murderous Edge source and position")
        host = hosts[0]
        grants = host["affixes"]
        if ((host["variant_id"], host["ml"], host["slot"], host["type"]) != (name, 34, "Weapon", weapon_type)
                or [(a["stat"], a["bonus_type"], a["value"]) for a in grants] != [
                    ("Enhancement Bonus (Weapon)", "Enhancement", 15),
                    (marker, "Bool", 1), ("Revel in Blood (Slashing)", "Bool", 1)]):
            raise ValueError(f"{name}: review Murderous Edge weapon and adjacent grants")
        grants.append(dict(grants[1], stat="Metalline", via=marker))


def _expand_legendary_mineral(variants, records):
    # #1340: wiki_literal_grants.restore authenticates r744106's exact tooltip
    # and raw marker. Expand only its four distinct materials on that weapon.
    name = "Reflection of the Warblade"
    hosts = [v for v in variants if v["source_item"] == name]
    if len(hosts) != 1 or records.get(name, {}).get("revid") != 744106:
        raise ValueError("Review Legendary Mineral host and revision")
    host = hosts[0]
    grants = host["affixes"]
    marker = "Legendary Mineral"
    materials = ("Adamantine", "Byeshk", "Cold Iron", "Mithral")
    if ((host["variant_id"], host["ml"], host["slot"], host["type"]) != (name, 33, "Weapon", "Long Swords")
            or [a["stat"] for a in grants] != ["Enhancement Bonus (Weapon)", marker, "The Warblade's Wrath",
                                               "Legendary Electric Storm", "Dripping with Magma"]
            or (grants[1]["bonus_type"], grants[1]["value"]) != ("Bool", 1)):
        raise ValueError("Review Warblade identity and ordered Legendary Mineral grants")
    grants.extend(dict(grants[1], stat=material, via=marker) for material in materials)


def build() -> dict:
    """Transform the gear-planner authority into the optimizer dataset.

    gear-planner is the sole item-data source (legacy purged in U7). Pipeline:
    native gear-planner records -> expand variants (native affix block, verbatim)
    -> per-affix verification gate + coverage. The output `items` are variant
    records; each carries `affixes`, `verification`, and flags.
    `metadata.coverage` records per-slot verified/quarantined counts.
    """
    # U2/R14/R12 — crafting-slot + augment referential-integrity gate. Validate the
    # native item crafting[] markers + augment pools against the FROZEN checked-in
    # registries BEFORE assembling the dataset; an unknown slot/augment fails the
    # build (new-slot/new-augment event forcing a reviewed regenerate). Non-mutating.
    _crafting_vocab_checked = assert_crafting_vocab()
    # U6 — affix-synonym collision gate. Upstream folds distinct game mechanics under
    # one affix name; a CHANGED fold silently merges or splits two stats, which is
    # exactly how #154 (Speed <- Striding) went unnoticed. Diff the vendored upstream
    # table against the frozen registry before anything reads an affix. Non-mutating.
    _affix_synonyms_checked = assert_affix_synonyms()
    # #374 — the LOCAL half of the same gate. `assert_affix_synonyms` diffs only
    # upstream's section, so a repo-reviewed fold whose spelling has left the
    # corpus is invisible. Non-mutating; runs beside its upstream sibling.
    _local_synonyms_checked = assert_local_affix_synonyms()
    # #227/#374 — wiki-sourced NAME corrections, loaded ONCE and applied at each
    # catalog's single load point (KTD2): crafting here, sets below, the item
    # roster further down, the augment pool last. gear-planner remains the sole
    # authority for WHICH affixes an item has; the wiki is the authority for what
    # the enchantment is CALLED, and upstream's vocabulary generalization
    # (`Combustion` -> `Fire Spell Power`) does not move our canon.
    _name_corrections = name_corrections_mod.load(NAME_CORRECTIONS_PATH)
    # KTD3 — what the raw snapshot has ARMED must equal what the shard declares
    # live, derived by the direct Rule A predicate rather than hand-listed. Runs
    # against the raw files, so it is deliberately upstream of every rename.
    name_corrections_mod.assert_canon_defense(
        _name_corrections, vocabulary_mod.armed_canon_variants())
    # The active crafting families source their option pools NATIVELY from
    # gearplanner_crafting.json (the gear-planner crafting catalog). Load once and
    # thread it into each family builder.
    crafting = crafting_catalog_mod.load_catalog()
    # #374/KTD2 — the crafting channel of the name corrections. ONE call at the
    # catalog's single load point covers every pool derived from it: augment,
    # seal, dino, viktranium, nearly-complete, green-steel, thunder-forged. The
    # 244 protected-name occurrences in gearplanner_crafting.json are unreachable
    # from the item-roster call further down.
    _name_coverage_crafting = name_corrections_mod.apply(crafting, _name_corrections)
    # #260 RETIRED at the 397c673 (2026-09-23) refresh. The shard injected a
    # wiki-sourced ML36 augment tier because gear-planner stopped at ML32; upstream
    # now carries all 63 natively in every color pool, which is the exact condition
    # the shard's own staleness guard named as its retirement trigger. The harvested
    # tooltips are preserved as evidence in
    # docs/wiki-evidence/ml36-augment-tier-harvest.json, and the adjudication — 63/63
    # present upstream, 59 byte-identical once our canon rename above has run, and 4
    # elemental-dice entries resolved in upstream's favour — is recorded in
    # docs/wiki-evidence/ml36-augment-tier.md.
    # Seal types with a non-empty verified pool gate which "Sealed in X" hosts the
    # reader recovers from the raw dump (Undeath sourced; Mist/Gloom pending).
    sl = seal_mod.build_seal()
    _verified_seal_types = set(sl["coverage"]["seal_types_sourced"])
    # #371 — the same pool-backed gate for the per-item Nearly Complete pools
    # ("Nearly Finished" / "Almost There"): only a host the pool actually covers
    # becomes a host, so a declared label upstream never sourced grows no slot the
    # solver cannot fill. The uncovered declarers are disclosed BY NAME by
    # src/crafting_coverage.py rather than hidden behind a slot-level allowlist.
    _nc_per_item_hosts = nc_mod.per_item_hosts()
    # Dinosaur Bone hosts are synthetic bodies generated post-verify (dino_blanks
    # below); they never pass through the name dedup, so a same-name gear-planner
    # record would double-list with an identical variant_id (KTD8 trap). Build the
    # blanks now (from the native Dino host layout — src.dino_native, KTD8) and
    # exclude their names from the reader so the synthetic body is the sole host.
    dino_seed = dino_native_mod.native_dino_seed()
    # The set catalog is loaded ONCE here (gearplanner_sets.json parsed a single
    # time) and threaded to BOTH consumers: the blanks' intrinsic-set stamp inside
    # build_dino and the native set-bonus attach further down, so the two read the
    # same catalog state.
    #
    # #374/KTD2 — the sets channel of the name corrections. Applied to the RAW
    # catalog, before `catalog_from_raw` synthesizes it: `load_catalog` returns
    # `piece_bonuses` TEXT, so a rename applied to its output would find no
    # `affixes` list and be a permanent silent no-op. The 121 protected-name
    # occurrences in gearplanner_sets.json are reachable only here.
    _sets_raw = set_catalog_mod.load_raw()
    _name_coverage_sets = name_corrections_mod.apply(_sets_raw, _name_corrections)
    # #287/#376 — the sets channel of the Legendary fold, and it has to run HERE,
    # right after the rename and before `catalog_from_raw` synthesizes the tier
    # text. The correction above rewrites upstream's `False Life (%)` to the
    # ENGRAVED name `Legendary Conditioning`; the item and augment channels then
    # fold that into `Conditioning` + bonus type `Legendary` (the wiki's model:
    # `{{Conditioning|15|Legendary}}`). Without the same fold here, four set tiers
    # credit a stat name no item affix carries — a bucket disjoint from the 36
    # worn carriers, which is the two-names-one-mechanic split #376 exists to
    # close — and the engraved name becomes NATIVE, which deletes its provenance
    # label and leaves a player who ranks what the item prints scoring nothing.
    _legendary_fold_cov_sets = legendary_fold_mod.apply(
        [t for tiers in _sets_raw.values() for t in tiers])
    _set_catalog = set_catalog_mod.catalog_from_raw(_sets_raw, require_complete=True)
    # #541 — the raw dump is read ONCE here and threaded to both consumers below:
    # build_dino derives each blank's intrinsic set membership from the native
    # records it shadows, and the artifact carry-over reads the same list.
    _raw_items = _raw_planner_items()
    placeholder_labels.check_intake(_raw_items, harvest_meta_mod.load())
    # #906/#907 — the harvested metadata and enchantments are part of what a raw record
    # IS from here on: the [Upgraded] twins and the wiki supplement are derived from
    # these records below, and must inherit the harvest exactly as they used to inherit
    # the corrections it retired. (load_planner_items applies the same overlays to its
    # own read; both are idempotent.)
    _raw_items, _ = harvest_meta_mod.apply(_raw_items, harvest_meta_mod.load(), harvest_meta_mod.load_rulings())
    _wiki_affixes = harvest_affixes_mod.load()
    _raw_items, _ = harvest_affixes_mod.apply(_raw_items, _wiki_affixes)
    dino_blanks, dino_inserts, dino_sets, dino_cov = dino_mod.build_dino(
        dino_seed, crafting, sets_catalog=_set_catalog, planner_items=_raw_items)
    _host_pipeline_names = {b.get("source_item") for b in dino_blanks}
    # 397c673 — upstream's placeholder for the `Leaves of the Forest` FAMILY INDEX
    # page, dropped rather than shipped. It is not an item: ML 1, a single `TBD`
    # affix (the only `TBD` in the whole dump), and a url pointing at
    # /page/Item:Leaves_of_the_Forest, which renders a TABLE of the real
    # `(level 15|16|17|22|23|24)` variants instead of an infobox — the material
    # harvest hit the same thing, where the page's `material` param is a DPL query
    # rather than a value. Shipping it breaks owned-item import concretely: the
    # importer strips `(level N)` to match an in-game name that carries no level, so
    # a player owning any real tier would match this ML 1 shell as well, and
    # `web/import.js` has no rule to choose between two records of the same name.
    # That invariant is asserted by tests/test_level_suffix_is_redundant.py.
    # Retire this line if upstream turns the record into a real item or drops it.
    _UPSTREAM_PLACEHOLDERS = {"Leaves of the Forest"}
    _host_pipeline_names |= _UPSTREAM_PLACEHOLDERS
    # #364 — the blank REPLACES the same-named gear-planner record (its name is
    # excluded from the reader just below), so it must inherit that record's
    # item-quality fields or they are silently lost. `artifact` was: the six
    # native Dinosaur Bone accessory blanks are flagged `artifact: true` upstream,
    # our synthetic bodies were not, and the built catalog shipped 95 Artifacts
    # where the dump has 101. An unflagged Artifact is invisible to the one-
    # Artifact constraint, so the solver could equip it alongside a real one —
    # which is exactly what a player reported.
    #
    # Carried, never inferred. The wiki draws the same line the dump does
    # (Dinosaur_Bone_crafting: "Minor Artifact accessory blanks are available
    # from the raid ..." while "armors and shields are only available as loot"),
    # so the Armor/Helmet/Cloak bodies stay unflagged rather than being extended
    # to on a family resemblance. Same field-chain rule `_stamp_set_membership`
    # already enforces for `sets` — a synthesized record needs the full chain.
    _native_artifact_names = {
        it.get("name") for it in _raw_items
        if it.get("artifact") and it.get("name") in _host_pipeline_names
    }
    for _b in dino_blanks:
        if _b.get("source_item") in _native_artifact_names:
            _b["artifact"] = True
    # Native gear-planner records — the sole item roster. The loader already
    # dedups intra-dump same-name collisions (first wins) and surfaces every host
    # choice-slot marker (augment/seal/lamordia/nearly-complete/lost-purpose)
    # NATIVELY from crafting[], so no cross-source graft is needed.
    # #879 — the `[Upgraded]` twins of the Stormreaver / Black Abbot raid items,
    # built from the retained per-item Wiki upgrade blocks and the marked base items.
    # #874 — interim wiki-harvested items (gear-planner's updater is down, #223),
    # built in upstream's own shape from an existing sibling. Fails the build the
    # moment upstream carries one of them, so it can never shadow the real parse.
    _supplement = wiki_supplement_mod.expand(_raw_items, wiki_supplement_mod.load())
    if _supplement["problems"]:
        raise SystemExit("wiki supplement failed (#874):\n  " + "\n  ".join(_supplement["problems"]))
    with open(os.path.join(HERE, "data/seed/compendium/wiki_crystal_cove_legacy.json"), encoding="utf-8") as source:
        cove_tiers = json.load(source)
    cove_sources = {row["name"]: {"quests": row["quests"]} for row in cove_tiers}
    if set(cove_sources).intersection(row["name"] for row in _raw_items):
        raise ValueError("Duplicate Crystal Cove legacy tier in raw roster")
    # The crafting catalog above has already undergone name normalization.
    # Twin replacements match the transcription's original engraving names.
    _upgrade_shard = upgraded_items_mod.load_shard()
    _upgraded = upgraded_items_mod.expand(
        _raw_items, upgraded_items_mod.fixed_pools(_upgrade_shard), _upgrade_shard)
    if _upgraded["problems"]:
        raise SystemExit(
            "upgraded-item twins failed (#879) — upstream and the wiki transcription "
            "disagree:\n  " + "\n  ".join(_upgraded["problems"]))
    planner_records, planner_stats = planner_mod.load_planner_items(
        verified_seal_types=_verified_seal_types,
        exclude_names=_host_pipeline_names,
        nc_per_item_hosts=_nc_per_item_hosts,
        extra_raw=_upgraded["records"] + _supplement["records"] + cove_tiers,
        # #906 — minimum level, slot, type and quests from our own wiki harvest
        # (own item harvest, #911), laid over the vendored records.
        harvest_meta=(harvest_meta_mod.load(), harvest_meta_mod.load_rulings()),
        # #907 — the switched families' enchantments from our own wiki harvest.
        harvest_affixes=_wiki_affixes)
    set_catalog_mod.check_slice_dice_members(planner_records)
    # #262 — the "no known live drop source" evidence shard. check() runs HERE,
    # against the planner records pre-variant-expansion, because the staleness
    # guard keys off the raw `quests` array (KTD8: the list, not the derived
    # location_quest string) — which lives only on these records. An entry whose
    # item's quests filled in upstream fails the build for review; an empty or
    # absent shard is the labeled inert no-op (fail-safe-absent disclosure).
    # Stamping happens once the variants are final, just before assembly below.
    _no_drop_entries = no_drop_source_mod.load(NO_DROP_SOURCE_PATH)
    _no_drop_checked = no_drop_source_mod.check(_no_drop_entries, planner_records)
    # U7.5 — apply the wiki-validated gap-corrections overlay ADDITIVELY, in place,
    # BEFORE variant expansion so the restored affixes flow through verify/coverage
    # like any native affix. Sole sanctioned exception to gear-planner sole-authority
    # (restores only affixes gear-planner genuinely LACKS; anti-double-count guarded).
    _gap_corrections = load_gap_corrections()
    _gap_coverage = apply_gap_corrections(planner_records, _gap_corrections)
    # #313 — applied AFTER the gap overlay so its anti-double-count guard sees any
    # affix that one restored, and before every downstream normalization stage so a
    # tier affix travels the identical path a natively-parsed one does.
    # #591 — the same overlay carries the tier-granted augment slots, validated
    # against the frozen crafting-slot registry that `assert_crafting_vocab` above
    # checked the native markers against, so the overlay cannot admit a label it
    # would have rejected.
    armor_path = os.path.join(os.path.dirname(CANNITH_TIERS_PATH), "cannith_armor_tiers.json")
    with open(armor_path, encoding="utf-8") as fh:
        armor_tiers = json.load(fh)["items"]
    # The Tunics print a replacement for the existing armor-type AC value.
    # An additive overlay would skip that key and leave the base tier equipped.
    value_corrections_mod.apply(planner_records, {
        name: [entry["tier_ac"]] for name, entry in armor_tiers.items() if "tier_ac" in entry
    })
    _cannith_coverage = apply_cannith_tiers(
        planner_records, {**load_cannith_tiers(), **_cannith_overlay(armor_tiers)},
        known_slots=set(vocabulary_mod._registry_list(
            vocabulary_mod._load(vocabulary_mod.CRAFTING_SLOT_REGISTRY_PATH), "crafting_slots")))
    # #207 — wiki-sourced VALUE corrections. Separate from the additive overlay
    # above, which cannot overwrite by design. Runs after it so a corrected value
    # applies to the final affix block, and fails the build when its recorded
    # `from` no longer matches upstream rather than pinning a stale number.
    _value_corrections = value_corrections_mod.load(VALUE_CORRECTIONS_PATH)
    _value_coverage = value_corrections_mod.apply(planner_records, _value_corrections)
    value_corrections_mod.correct_legendary_madness(planner_records)
    value_corrections_mod.correct_legendary_null_blade(planner_records)
    value_corrections_mod.correct_fixed_negative_units(planner_records, harvest_meta_mod.load()["records"])
    with open(os.path.join(COMPENDIUM_DIR, "passive_item_prefix_rows.json"), encoding="utf-8") as fh:
        value_corrections_mod.correct_first_light_units(
            planner_records, harvest_meta_mod.load()["records"], json.load(fh)["records"])
    value_corrections_mod.restore_quiver_sneak_damage(planner_records, harvest_meta_mod.load()["records"])
    rahl_bluff.restore(planner_records, wiki_armor_effects.armor_effect_hosts().get(rahl_bluff.NAME))
    wiki_armor_effects.correct_reflecting_absorption(planner_records, harvest_meta_mod.load()["records"])
    wiki_armor_effects.correct_palisade_absorption(planner_records, wiki_armor_effects.armor_effect_hosts())
    # #227 — wiki-sourced NAME corrections. gear-planner stores some enchantments
    # under a shortened name (`Ki` for the wiki's `Enhanced Ki`). Rename here, before
    # variant expansion and before rankable_affixes, so the corrected name reaches the
    # picker vocabulary, the solver, browse, and the exports from ONE place. An alias
    # alone cannot do this: the solver matches item affixes by name, so a canonical
    # name no item carries is a priority that scores zero. `_name_corrections` was
    # loaded once above, with the crafting and sets channels; this is the item one.
    _name_coverage = name_corrections_mod.apply(planner_records, _name_corrections)
    # #887 — roman-numeral ELEMENT lores: the template grants numeral + 10 and
    # upstream reads the bare numeral. After the name corrections, so entries use
    # our canon stat names; fails the build on any stale entry.
    _roman_lore_coverage = roman_lore_mod.apply(planner_records, roman_lore_mod.load())
    # #259 — wiki-sourced BONUS TYPE corrections, the fourth corrections
    # mechanism (gap=additive, value, name, type — each changes one field and
    # nothing else does). A wrong type is a stacking defect, not a magnitude
    # one: `Moment to Moment` stores its Action Boost Charges Untyped while the
    # wiki tooltip states an Enhancement bonus, so it stacked with every worn
    # Enhancement source of the stat. Applied here to the item channel and again
    # to the augment pool below; `assert_all_reached` after both closes the
    # renamed-record silent-no-op gap.
    _type_corrections = type_corrections_mod.load(TYPE_CORRECTIONS_PATH)
    _type_coverage_items = type_corrections_mod.apply(planner_records, _type_corrections)
    qualifying_damage.restore(planner_records, harvest_meta_mod.load()["records"])
    # #287 — fold the five 'Legendary <stat>' display names into base stat +
    # Legendary bonus type (wiki: {{Accuracy|2|Legendary}} et al.), stamping the
    # engraved name as the provenance receipt. Runs at the correction stage so
    # one folded affix block flows into vocabulary, verification, the picker,
    # the solver, and exports from one place. The augment pool carries none of
    # the five names today, so the item apply does all of today's folding; the
    # augment-pool apply below exists so the unknown-instance guard watches that
    # channel too.
    _legendary_fold_cov = legendary_fold_mod.apply(planner_records)
    # #227 — adjudicate the untyped affixes that look like real worn-gear magnitude
    # stats. Runs AFTER the rename so the adjudication is keyed on the canonical
    # name, and before rankable_affixes so the allow-list is available to it. A
    # candidate on neither list fails the build: an untyped worn stat no player can
    # rank is exactly the defect #227 reported, and it should surface here rather
    # than in a bug report.
    _untyped_allow, _untyped_quarantined = untyped_rankable_mod.load(UNTYPED_RANKABLE_PATH)
    _untyped_checked = untyped_rankable_mod.assert_adjudicated(
        planner_records, _untyped_allow, _untyped_quarantined)

    # #91 (U1) — adjudicate the OTHER untyped population: weapon/off-hand-only
    # proc names (Holy, Vampirism, the Banes...), which the worn-slot rule above
    # deliberately excludes. Same seam and same reasons: after the rename so the
    # adjudication is keyed on the canonical name. An un-dispositioned candidate
    # fails the build, so a new untyped weapon proc is a reviewed event instead
    # of a silent zero in the utility count. Allowed names feed
    # metadata.utility_untyped_admitted below (the picker's presence path) —
    # never rankable_affixes (the declared-credit defect web/dataset.js
    # documents), and since #343 no longer metadata.utility_counting_set
    # either: the procs stayed rankable but stopped being counted.
    _uproc_allow, _uproc_quarantined = utility_procs_mod.load(UTILITY_PROCS_PATH)
    _uproc_checked = utility_procs_mod.assert_adjudicated(
        planner_records, _uproc_allow, _uproc_quarantined)

    # #223 — a DR bypass qualifier is not a bonus type. Retype the unconditional
    # qualifiers (`-` + materials; wiki: no monster bypasses material DR) into one
    # bucket so the solver takes the max the wiki describes, and demote the
    # conditional ones (alignments, damage types, Epic) to presence affixes named
    # for the engraved enchantment — their magnitude is not comparable without
    # naming the attacker. An unclassified qualifier fails the build. Same seam
    # and same reasons as the splits below: before variant expansion and before
    # rankable_affixes, so one corrected affix block flows everywhere downstream.
    # Ruling: docs/wiki-evidence/damage-reduction-stacking.md.
    marilith_row = dr_qualifiers_mod.marilith_dr_row(planner_records, harvest_meta_mod.load()["records"])
    _dr_coverage = dr_qualifiers_mod.apply(planner_records, marilith_row=marilith_row)

    # U3 (#154) — split the folded `Speed` affix back into the two mechanics
    # upstream merged. BEFORE variant expansion and before rankable_affixes, so the
    # corrected affix block flows into verify/coverage, the picker vocabulary, the
    # solver, browse, and the exports from ONE place. A `Speed` item whose alacrity
    # magnitude the wiki only defaults keeps its movement bonus and gains nothing.
    _speed_shard = harvest_mod.load_shard(SPEED_SHARD_PATH, "speed")
    # An `unsourced` entry claims the page has no Speed/Striding template. That is
    # a harvest suspect, not a settled reading — Belt of the Ram carried one while
    # its page rendered `Speed +15%`. Surfaced in coverage so the next miss is seen.
    _speed_audit = speed_split_mod.audit_shard(_speed_shard)
    _speed_snapshots = speed_split_mod.audit_snapshots(_speed_shard)
    # Assert every derived value against the wiki's own rendered tooltip. Offline
    # — the snapshots are on disk. A mismatch is a transcription defect in our
    # switch table, not a guard defect, so it fails the build rather than warning.
    _speed_guard = speed_split_mod.check_against_snapshots(_speed_shard)
    if _speed_guard["problems"]:
        raise SystemExit("speed snapshot guard failed:\n  " +
                         "\n  ".join(_speed_guard["problems"]))
    _speed_coverage = speed_split_mod.apply(planner_records, _speed_shard)

    # U7 (#169) — expand the folded `Parrying` affix into the Insight Armor Class
    # and three Insight saves it actually grants. Same seam and same reasons as the
    # Speed split above: before variant expansion and before rankable_affixes, so
    # one corrected affix block flows everywhere downstream.
    #
    # The magnitude is a property of the enchantment VERSION, not of the number
    # upstream stored — nineteen items store 4 and one of them is Roman IV, which
    # grants 2. The version is per-item wiki evidence; this build never derives it.
    _parrying_shard = harvest_mod.load_shard(PARRYING_SHARD_PATH, "parrying_version")
    _parrying_audit = parrying_split_mod.audit_shard(_parrying_shard)
    _parrying_snapshots = parrying_split_mod.audit_snapshots(_parrying_shard)
    _parrying_guard = parrying_split_mod.check_against_snapshots(_parrying_shard)
    if _parrying_guard["problems"]:
        raise SystemExit("parrying snapshot guard failed:\n  " +
                         "\n  ".join(_parrying_guard["problems"]))
    _parrying_coverage = parrying_split_mod.apply(planner_records, _parrying_shard)

    # #546 — Parrying's sibling. `Riposte` folds the same four stats under one
    # name, reported by a player who had to rank the literal name to score
    # anything from the 35 records carrying it. Same seam and same reasons as the
    # Parrying split above.
    #
    # The one structural difference: Riposte's two halves are NOT equal. The wiki
    # grants X/2 rounded UP to Armor Class and X/2 rounded DOWN to the saves, so
    # every odd Roman numeral splits asymmetrically (IX is +5 AC and +4 saves).
    # The shard carries both numbers per item; nothing here derives either.
    #
    # The augment channel runs separately, down with the other augment-pool
    # applies — two augments carry this affix and neither is a planner item.
    _riposte_shard = harvest_mod.load_shard(RIPOSTE_SHARD_PATH, "riposte_version")
    _riposte_audit = riposte_split_mod.audit_shard(_riposte_shard)
    _riposte_snapshots = riposte_split_mod.audit_snapshots(_riposte_shard)
    _riposte_guard = riposte_split_mod.check_against_snapshots(_riposte_shard)
    if _riposte_guard["problems"]:
        raise SystemExit("riposte snapshot guard failed:\n  " +
                         "\n  ".join(_riposte_guard["problems"]))
    _riposte_coverage = riposte_split_mod.apply(planner_records, _riposte_shard)

    # #714 — the same value-is-a-rank trap a third time. `Dragon's Edge N` stores
    # the enchantment's RANK where the tooltip states a Fortification-bypass
    # percentage, so the stat never joined the `Armor-Piercing` bucket the wiki's
    # own page files it under. Keyed by RANK rather than by item: the tooltip is a
    # pure function of the rank, so a new carrier at a known rank needs no
    # harvest. An unlisted rank is REFUSED and reported — 2/3/7 map to 8/9/23,
    # which fits no formula, so computing one would ship a wrong number.
    _de_shard = harvest_mod.load_shard(DRAGONS_EDGE_SHARD_PATH, "dragons_edge_version")
    _de_audit = dragons_edge_split_mod.audit_shard(_de_shard)
    _de_unlisted = dragons_edge_split_mod.unlisted_ranks(planner_records, _de_shard)
    _de_coverage = dragons_edge_split_mod.apply(planner_records, _de_shard)

    # U3 (#169) — the other half of the same defect. `Heightened Awareness` grants
    # one thing, an Insight bonus to AC, and stored as an enchantment name it
    # scored nothing. No version branch: the wiki lists Arabic ranks only, and the
    # guard asserts each derived value against its own rendered tooltip so a Roman
    # variant appearing later fails rather than being read as Arabic.
    _ha_shard = harvest_mod.load_shard(HEIGHTENED_AWARENESS_SHARD_PATH,
                                       "heightened_awareness")
    _ha_audit = heightened_awareness_mod.audit_shard(_ha_shard)
    _ha_snapshots = heightened_awareness_mod.audit_snapshots(_ha_shard)
    _ha_guard = heightened_awareness_mod.check_against_snapshots(_ha_shard)
    if _ha_guard["problems"]:
        raise SystemExit("heightened awareness snapshot guard failed:\n  " +
                         "\n  ".join(_ha_guard["problems"]))
    _ha_coverage = heightened_awareness_mod.apply(planner_records, _ha_shard)

    # #192 — `Command` is an enchantment, not a stat: a Competence (or Insight)
    # bonus to the six Charisma-based skills and a flat -6 Hide penalty, per
    # https://ddowiki.com/page/Command_(enchantment) and every carrier's tooltip.
    # No per-item shard: the stored magnitude and type ARE the granted bonus and
    # its version, and the penalty is a constant. Same seam as Parrying above.
    # A folded `Command` that survives (a type or value the wiki does not state)
    # fails the build by name rather than reaching the solver as a stat nobody
    # ranks. docs/wiki-evidence/command.md.
    _command_coverage = command_split_mod.apply(planner_records)
    if _command_coverage["unexpanded"]:
        raise SystemExit(
            "Command expansion left folded affixes standing (#192):\n  " +
            "\n  ".join(f"{u['record']}: Command | {u['type']} | {u['value']}"
                        for u in _command_coverage["unexpanded"]))
    if not _command_coverage["records_expanded"]:
        raise SystemExit(
            "Command expansion touched ZERO records — the catalog is known to carry "
            "38 item records (#192); either upstream renamed the affix or the seam stopped running")

    # U5/U6 (#249) — the compound absorption names. Three stat names cover several
    # elements at once, so a player ranking `Fire Absorption` scored nothing from
    # the seventeen affix records carrying one. The two paired names expand
    # unconditionally at the compound's FULL magnitude (the template emits both
    # `+N%` category memberships from one invocation); `Elemental Absorption`
    # expands per item, reading the Sonic flag from the shard, because the visible
    # cell reads the same for a four-element and a five-element carrier.
    #
    # Runs at the PLANNER-RECORD seam, before variants are built, so the emitted
    # affixes and the quarantine marker both pass through `src/variants.py`'s
    # whitelist rebuild — which carries them explicitly.
    _absorption_shard = harvest_mod.load_shard(ABSORPTION_SHARD_PATH,
                                               "elemental_absorption")
    _absorption_audit = absorption_split_mod.audit_shard(_absorption_shard)
    _absorption_snapshots = absorption_split_mod.audit_snapshots(_absorption_shard)
    _absorption_guard = absorption_split_mod.check_against_snapshots(_absorption_shard)
    if _absorption_guard["problems"]:
        raise SystemExit("elemental absorption snapshot guard failed:\n  " +
                         "\n  ".join(_absorption_guard["problems"]))
    _absorption_coverage = absorption_split_mod.apply(planner_records, _absorption_shard)

    # #191 — expand `Elemental Resistance` into per-element resistances, at the
    # same planner-record seam and under the same rules as the absorption
    # compound above: full magnitude per element, per-item (and per-TYPE) Sonic
    # evidence from the shard, quarantine-as-removal for anything unconfirmed.
    _er_shard = harvest_mod.load_shard(ER_SHARD_PATH, "elemental_resistance")
    _er_audit = er_split_mod.audit_shard(_er_shard)
    _er_snapshots = er_split_mod.audit_snapshots(_er_shard)
    _er_guard = er_split_mod.check_against_snapshots(_er_shard)
    if _er_guard["problems"]:
        raise SystemExit("elemental resistance snapshot guard failed:\n  " +
                         "\n  ".join(_er_guard["problems"]))
    _er_coverage = er_split_mod.apply(planner_records, _er_shard)

    # U5 (#162) — stamp wiki-sourced material onto shields + body armor. The
    # gear-planner snapshot has no such field (its full item-field union is
    # affixes/ml/name/quests/slot/type/url/crafting/sets/artifact), so this is the
    # only route. Unsourced items keep no material and every gate fails open.
    _material_shard = harvest_mod.load_shard(MATERIAL_SHARD_PATH, "material")
    _material_class = vocabulary_mod._load(MATERIAL_CLASS_PATH)
    _material_stamp = material_mod.apply(planner_records, _material_shard)
    _material_coverage = material_mod.coverage(planner_records, _material_class)
    # U7/R10 — material coverage gate. Every shield and body armor must resolve in
    # the shard (a value, or a reviewed `unsourced` entry). A NEW item from a
    # re-import fails the build listed by name rather than silently passing the
    # druidic-oath gate. Delta-only: already-harvested items resolve.
    _material_checked = material_mod.assert_coverage(
        planner_records, _material_shard,
        SHIELD_TYPES, BODY_ARMOR_TYPES)

    # R18 (#740) — stamp the wiki-sourced race lock. Before this, `restrictions` was
    # the literal "unknown" on every record and no consumer read it, so 173 items
    # were recommendable to races that cannot equip them.
    #
    # The vocabulary guard runs BEFORE the stamp, not after: an unclassified
    # race_text would stamp nothing and fail open, which is indistinguishable from
    # an item that genuinely has no gate. Failing first is what makes the gap
    # visible instead of silent.
    _race_shard = harvest_mod.load_shard(RACE_SHARD_PATH, "race_req")
    _race_vocab = vocabulary_mod._load(RACE_VOCAB_PATH)
    _race_vocab_checked = race_req_mod.assert_vocabulary(_race_shard, _race_vocab)
    _race_stamp = race_req_mod.apply(planner_records, _race_shard, _race_vocab)
    _race_coverage = race_req_mod.coverage(planner_records)

    enriched_items = planner_records

    # Set bonuses (native): attach the authoritative gear-planner catalog def to
    # each record carrying an "X (set)" marker (from its `sets[]`), matched on the
    # canonical name so cross-source spelling drift (the " Set" infix) resolves.
    _set_base_defs = {}  # no base seed anymore; all defs come from the catalog
    # _set_catalog was loaded once above (before build_dino) and is reused here.
    _enriched_set_names = set()
    # Terminal Wiki category, cross-checked against the Legendary item tooltip.
    heroic_cooking = {
        "Capelet of Cuisine", "Cook's Coat", "Feast of the Four Fighters Commemorative Cookbook",
        "First Course Finder", "Fried Sword Fish", "Frozen Sword Fish", "Hat of the Head Chef", "Sword Fish"}
    cooking_members = {"Legendary " + item for item in heroic_cooking}
    vision_members = {"Mantle of the Worldshaper", "Voice of the Master", "Epic Voice of the Master"}
    for it in enriched_items:
        if it["name"] in vision_members and "DM's Vision" not in it["sets"]:
            it["sets"].append("DM's Vision")
            it["enhancements"].append("DM's Vision (set)")
        if it["name"] in heroic_cooking:
            if it["ml"] != 18 or any(label.lower() == "cooking by the book" for label in it["sets"]):
                raise ValueError(f"Review heroic Cooking membership on {it['name']}")
            it["sets"].append(set_catalog_mod.COOKING)
            it["enhancements"].append(set_catalog_mod.COOKING + " (set)")
        if it["name"] in cooking_members and "Legendary Cooking by the Book" not in it["sets"]:
            it["sets"].append("Legendary Cooking by the Book")
            it["enhancements"].append("Legendary Cooking by the Book (set)")
        if it.get("set_bonus"):
            continue  # already defined (shouldn't happen for enriched, but never override)
        seen_sets, defs = set(), []
        for e in it.get("enhancements", []):
            m = _re.match(r"^(.*) \(set\)$", str(e))
            if not m:
                continue
            name = m.group(1)
            _enriched_set_names.add(name)
            ckey = set_catalog_mod.canonical(name)
            if ckey in seen_sets:
                continue
            seen_sets.add(ckey)
            d = set_catalog_mod.definition_for(name, _set_base_defs, _set_catalog)
            if d is not None:
                defs.append(d)
        if defs:
            # Copy: definition_for may return the base-seed def by reference; never
            # share a mutable dict across the base item, co-members, and tier variants
            # (mirrors the seal-slot graft copy). set_catalog.copy_def is a true deep
            # copy — the same helper the Dino blank stamp uses (one owner).
            it["set_bonus"] = [set_catalog_mod.copy_def(d) for d in defs]
    # Fail loudly on unresolved name drift (KTD4) rather than silently splitting a set.
    _set_problems = set_catalog_mod.reconciliation_audit(
        _set_base_defs, _set_catalog, _enriched_set_names)
    if _set_problems:
        raise SystemExit("set-name reconciliation failed (unresolved drift): "
                         + "; ".join(p["canonical"] for p in _set_problems))
    _distinct_enriched_sets = {set_catalog_mod.canonical(s["set"])
                               for it in enriched_items for s in it.get("set_bonus") or []}
    _set_enrichment_coverage = {
        "enriched_members_with_set_bonus": sum(1 for it in enriched_items if it.get("set_bonus")),
        "distinct_enriched_sets": len(_distinct_enriched_sets),
        **set_catalog_mod.parse_rate(
            _set_catalog, [set_catalog_mod.canonical(n) for n in _enriched_set_names]),
        "known_undefined_sets": [],
    }

    # Legendary augment pool — sourced NATIVELY from the `<Color> Augment Slot`
    # menu pools in gearplanner_crafting.json (one stone per option, native affix
    # block, color from the slot key). Replaces the retired augments.json seed.
    aug_pool = crafting_catalog_mod.augment_pool_records(crafting)
    # #259 — the augment channel of the type corrections loaded above. The two
    # shipping entries live here (the Moment to Moment pair); the item apply was
    # their silent no-op. Runs before the speed classifier and expand_dataset so
    # the corrected type flows into variants, the solver, and browse from one
    # place.
    # #861 — the augment channel of the VALUE corrections, ahead of the type
    # corrections exactly as on the item channel (value first, then type), so a
    # type entry pins the corrected magnitude. The crafting catalog's name
    # corrections have already run, so entries here use our canon names.
    _value_coverage_augments = value_corrections_mod.apply(aug_pool, _value_corrections)
    value_corrections_mod.assert_all_reached(
        _value_corrections, _value_coverage, _value_coverage_augments)
    _type_coverage_augments = type_corrections_mod.apply(aug_pool, _type_corrections)
    type_corrections_mod.assert_all_reached(
        _type_corrections, _type_coverage_items, _type_coverage_augments)
    # #88 — drop affixes the wiki states are conditional / ramping / temporary but
    # gear-planner stores as a flat maximum. Runs on BOTH channels, right after the
    # type corrections and before any expansion, so a quarantined affix never
    # reaches the cross-add or umbrella families downstream.
    _cond_q = cond_quarantine_mod.load(COND_QUARANTINE_PATH)
    _condq_items = cond_quarantine_mod.apply(planner_records, _cond_q)
    _condq_augs = cond_quarantine_mod.apply(aug_pool, _cond_q)
    cond_quarantine_mod.assert_all_reached(_cond_q, _condq_items, _condq_augs)
    # #359 — wiki-sourced ACQUIRABILITY, stamped on the augment pool. Owned-augment
    # mode offers `owned UNION acquirable`; this is the acquirable half. Stamped
    # here, after the type corrections and before variant expansion, so the flag
    # rides every derived pool from one place. The guard fails the build when the
    # exact-name join stops being complete — a silently smaller acquirable set
    # would make owned mode forget augments the player can simply buy.
    _acquirable = acquirability_mod.load(ACQUIRABILITY_PATH)
    # #287 — the augment channel of the legendary fold above. No augment carries
    # one of the five names today (folded: 0), but the unknown-instance guard
    # must watch this pool too, or a future 'Legendary <stat>' augment would
    # ship split from its worn siblings without a sound.
    # #376 — the augment channel of the name corrections loaded above. The
    # `False Life (%)` -> `Legendary Conditioning` fold lives ONLY here: both Solar
    # Gem of Enduring stones are augment-pool records, absent from the item roster,
    # so the item-channel apply is a correct no-op for it (and the `Ki` entry is the
    # mirror case). `assert_all_reached` below is what keeps that no-op honest.
    #
    # Runs BEFORE legendary_fold deliberately: renaming to the RAW `Legendary
    # Conditioning` puts the gem into the same fold chain the 34 worn carriers use,
    # so both arrive as `Conditioning` + type Legendary from one owner rather than
    # two. It also keeps the alias pointing at a name the frozen raw registry knows.
    _name_coverage_augments = name_corrections_mod.apply(aug_pool, _name_corrections)
    # #192 — the augment channel carries Command too (the Brightbane Emeralds,
    # `Insightful Command`), so the same expansion runs here, after this
    # channel's own corrections, exactly as the item channel above. One coverage
    # record for both channels; the zero-records guard already fired above.
    _command_coverage_augments = command_split_mod.apply(aug_pool)
    if _command_coverage_augments["unexpanded"]:
        raise SystemExit(
            "Command expansion left folded augment affixes standing (#192):\n  " +
            "\n  ".join(f"{u['record']}: Command | {u['type']} | {u['value']}"
                        for u in _command_coverage_augments["unexpanded"]))
    _command_coverage = {
        **_command_coverage,
        "records_expanded": _command_coverage["records_expanded"] + _command_coverage_augments["records_expanded"],
        "affixes_minted": _command_coverage["affixes_minted"] + _command_coverage_augments["affixes_minted"],
        "by_version": {k: _command_coverage["by_version"][k] + _command_coverage_augments["by_version"][k]
                       for k in _command_coverage["by_version"]},
        "by_channel": {"items": _command_coverage["records_expanded"],
                       "augments": _command_coverage_augments["records_expanded"]},
    }
    # #374/KTD2 — one honesty guard across ALL FOUR channels. A per-channel miss is
    # a correct silent no-op; reaching nothing anywhere is staleness. The crafting
    # and sets coverage dicts must be threaded here or the two new channels vouch
    # for nothing and an entry they alone reach reads as dead.
    name_corrections_mod.assert_all_reached(
        _name_corrections, _name_coverage, _name_coverage_augments,
        _name_coverage_crafting, _name_coverage_sets)
    _legendary_fold_cov_augments = legendary_fold_mod.apply(aug_pool)
    # U3 (#134) — the same classifier on the augment pool, against its own shard.
    # Augments join by NAME: they have no item page and share one `Augment Slot`
    # url, so the item shard's title join cannot reach them. `Topaz of Swiftness
    # 15%` is the one augment using {{Speed}} rather than {{Striding}}, and the
    # wiki states 15% attack speed for it — melee and ranged both.
    _speed_aug_shard = harvest_mod.load_shard(SPEED_AUGMENT_SHARD_PATH, "speed_augment")
    _speed_aug_audit = speed_split_mod.audit_shard(_speed_aug_shard)
    _speed_aug_snapshots = speed_split_mod.audit_snapshots(_speed_aug_shard)
    # The augment shard runs the same guard as the item shard. Leaving it out
    # would exempt the one record this whole fix exists to correct.
    _speed_aug_guard = speed_split_mod.check_against_snapshots(_speed_aug_shard)
    if _speed_aug_guard["problems"]:
        raise SystemExit("speed augment snapshot guard failed:\n  " +
                         "\n  ".join(_speed_aug_guard["problems"]))
    _speed_aug_coverage = speed_split_mod.apply_to_augments(aug_pool, _speed_aug_shard)
    # Every augment the shard names must have been REWRITTEN, not merely inspected.
    # `uncovered` counts records the shard misses; it cannot see a record the shard
    # covers and the matcher passed over, which is how three Topaz of Swiftness
    # augments credited nothing while the coverage numbers read as complete.
    speed_split_mod.check_augment_coverage(aug_pool, _speed_aug_shard, _speed_aug_coverage)
    # #191 — the augment channel of the Elemental Resistance expansion. One
    # augment carries the compound today (Draconic Soul Gem), and coverage of
    # the item channel is not coverage of this one (#293's lesson): an augment
    # carrier left unexpanded would ship an affix no player can rank, because
    # the compound's picker removal above is global by name.
    _er_aug_coverage = er_split_mod.apply(aug_pool, _er_shard)
    # #546 — the augment channel of the Riposte split. `Sapphire of Riposte` and
    # `Legendary Sapphire of Riposte` carry the folded affix and live in the
    # `<Color> Augment Slot` pools, NOT the planner item roster, so the item-side
    # apply above never reaches them. The Legendary one is the item the reporter
    # actually named, so leaving this out would ship a "fix" that misses the
    # motivating case — coverage of the item channel is not coverage of this one
    # (#293's lesson again). Same shard: both are Arabic and share its snapshots.
    _riposte_aug_coverage = riposte_split_mod.apply_to_augments(aug_pool, _riposte_shard)
    variants = expand_dataset(enriched_items + aug_pool)  # native path (verbatim affixes)

    # #338 — the Dinosaur Bone blanks join the variant list HERE, ahead of every
    # native tier pass, so ONE pipeline covers natives and blanks alike. They used
    # to be appended after `verify_mod.apply` below, which forced `src/dino.py` to
    # hand-replicate three stages (set-tier parse, umbrella, spell-focus) just to
    # keep a blank shaped like a native — and silently skipped the ones it did not
    # replicate: the parrying / heightened-awareness / speed `expand_set_bonuses`
    # passes and the expanded-away-orphan and helpless-fold guards further down. A
    # catalog refresh adding such a clause to a Dread Isle tier would have expanded
    # on the native carriers and survived RAW on the blanks, caught only when the
    # pytest tier==native pin ran, never on a bare build. Appending here deletes the
    # duplication rather than widening it: `src/dino.py` now stamps `sets` +
    # `set_bonus` and nothing else, and every derivation below is the native one.
    #
    # The comment that used to defend the late append ("added AFTER verify so their
    # empty affix list does not quarantine them") was stale twice over: verify.py
    # already admitted a set-member variant, and #338 adds the Dino-slot clause that
    # admits all eleven — including the four carrying no intrinsic set, whose value
    # is entirely the typed insert slots the solver fills.
    variants = variants + dino_blanks

    # #495 — join the free-text `location_quest` to the curated, wiki-sourced pack
    # mapping and stamp `location_pack` / `location_kind` on every variant. Stamped
    # HERE, on the final variant list, so a synthesized record (a Dino blank, a
    # crafted twin) is classified by the same rule a native one is rather than
    # silently missing the fields. Coverage is measured against this same list, so
    # the number in `metadata` describes what shipped, not what the seed hoped for.
    # Historical chest records must never enter the live pack or quest-link join.
    no_drop_source_mod.separate_historical_drops(
        variants, _no_drop_entries, harvest_meta_mod.load()["records"])
    _pack_mapping = packs_mod.load()
    packs_mod.apply_to(variants, _pack_mapping)
    _pack_coverage = packs_mod.check(variants, _pack_mapping)

    # #285 — the crafted predecessors. Applied AFTER the pack stage so it can see the
    # `location_kind` that stage set, and can leave it alone for a variant that already
    # records a real source: the lineage is extra information about such an item, not a
    # replacement for what it already told the player.
    _lineage_mapping = lineage_mod.load()
    _lineage_coverage = lineage_mod.check(variants, _lineage_mapping)

    # Wildcard set pieces (Gem of Many Facets, U6): the item rolls ONE set from each of
    # two pools (rerollable; theoretical-BiS picks the best per group). The pools aren't
    # in gear-planner (0 sets for the Gem), so they come from the wiki-sourced joker seed.
    # Attach AFTER expand_dataset (variants rebuild from a fixed field list, so a base-seed
    # field would be dropped) and clear the item's stale fixed set_bonus BEFORE set
    # annotation runs below, so the joker is the item's only set contribution. Restores the
    # mechanic dropped as an accepted loss in #70 (per the user report; wiki-cited).
    _joker = {}
    if os.path.exists(JOKER_SEED_PATH):
        with open(JOKER_SEED_PATH, "r", encoding="utf-8") as _jfh:
            _joker = json.load(_jfh).get("items", {})
    for v in variants:
        si = v.get("source_item") or ""
        # Only these two handwraps occupy Gloves at the same time as Weapon.
        # Verified item-page revisions 672400 and 672384 (see Wiki evidence).
        if si in {"Platinum Knuckles", "Legendary Platinum Knuckles"}:
            v["also_occupies"] = "Gloves"
        # A crafted-tier variant carries a " [Crafted]" suffix but is the same wildcard.
        spec = _joker.get(si) or _joker.get(si.replace(" [Crafted]", ""))
        if spec is None:
            continue
        if spec.get("drop_roll"):
            v["set_drop_roll_source"] = spec["wiki_url"]
        v["joker_set_groups"] = [[set_catalog_mod.canonical(s) for s in group]
                                 for group in spec.get("groups", [])]
        v["set_bonus"] = []

    # #283 / #545 — Dino insert capacity for the NATIVE hosts. They ship already,
    # correctly typed and carrying their own affixes, and were missing only the
    # insert slots their own crafting list grants them. So nothing is synthesized
    # to stand in for them: the eleven synthetic blanks exist because their native
    # counterparts carry NO affixes, and replacing one of THESE would delete a
    # real affix (the #364 trap, one channel over).
    #
    # Two derived populations, one seam. #283 covers the two hosts naming a
    # `(quarterstaff)` pool; #545 covers the 122 naming a base pool. Both qualify
    # by naming a pool themselves — never by appearing on a list — and both are
    # stamped through `stamp_dino_capacity`, so they cannot drift into stamping
    # the same record twice or disagreeing about what a host is.
    #
    # Stamped HERE, after expand_dataset, for the same reason the joker groups
    # above are: variants rebuild from a fixed field list, so a field stamped on
    # the base record would be dropped.
    _qs_hosts = dino_mod.native_quarterstaff_hosts(_raw_items, crafting)
    _native_hosts = dino_mod.native_dino_hosts(
        _raw_items, crafting, blank_source_items=_host_pipeline_names)
    _overlap = set(_qs_hosts) & set(_native_hosts)
    if _overlap:
        raise SystemExit(
            f"dino capacity stamp: {sorted(_overlap)} qualify as BOTH a #283 "
            "quarterstaff host and a #545 base host. The two populations are "
            "meant to partition the hosts, so an overlap means one of the two "
            "selection rules has drifted.")
    _dino_hosts_stamped = dino_mod.stamp_dino_capacity(
        variants, {**_qs_hosts, **_native_hosts})
    # #545 — the population, disclosed. "How many natives carry insert capacity,
    # and which ones" is read off the artifact rather than recounted by hand: the
    # count on the issue was wrong three times over because it lived in prose.
    dino_cov["quarterstaff_hosts_stamped"] = len(_qs_hosts)
    dino_cov["native_hosts_stamped"] = len(_native_hosts)
    dino_cov["native_host_names"] = sorted(_native_hosts)
    dino_cov["native_host_slot_counts"] = {
        n: len(k) for n, k in sorted(_native_hosts.items())}
    dino_cov["capacity_carriers_total"] = _dino_hosts_stamped + dino_cov["blank_hosts"]

    # Artifact item-quality flag: sourced NATIVELY — each gear-planner variant
    # already carries `artifact` (bool) from the dump, read through _make_variant.
    # No curated seed / stamp remains (verified: the retired artifacts.json seed
    # was exactly the native artifact set). The JS opt-in reads `artifact`.
    #
    # Alignment equip-gates: the curated seed held 0 real gates and model.js
    # eligible() is fail-open, so no gate is stamped (accepted no-op loss); the
    # eligible() branch stays live-but-inert (gear-planner carries no restriction
    # field). Wiki-confirmed override + the wildcard-set (Gem of Many Facets)
    # mechanic are removed (KTD4 / accepted loss, see the migration report).

    for v in variants:                                  # augment-color normalization
        colors_mod.annotate_variant(v)
        set_mod.annotate_variant(v)                     # U4 set-bonus threshold parsing
    # Bake each augment's compatible slot colors (the wiki matrix, applied once
    # here) so the JS solver does plain set-membership per slot — the matrix
    # never crosses into JS (U3). Colored augments fit multiple slot colors;
    # Colorless fits every colored slot; Moon/Sun fit only their own. #878 — a
    # choice slot ("Yellow or Blue") is a slot kind of its own that an augment
    # fits when it fits any member; the choices present are only known once
    # every variant is annotated, hence the second pass.
    _choice_slots = colors_mod.choice_slots_present(variants)
    for v in variants:
        if v.get("category") == "augment":
            ac = (v.get("aug_color") or {}).get("color")
            v["fits_slots"] = sorted(colors_mod.fits_slots(ac, _choice_slots)) if ac else []
    # Expand umbrella ability affixes ("All Ability Scores +15", "Well Rounded")
    # into the six concrete abilities so single-ability targets get credited.
    umbrella_mod.expand_variants(variants)
    # #359 — stamp acquirability on the emitted variants (an augment's variant_id
    # is its name). Here rather than on the upstream pool record, for the same
    # reason `aug_color` is annotated here: the variant is what every consumer
    # reads, and a pool-record field does not survive expansion.
    _acq_coverage = acquirability_mod.apply(variants, _acquirable)
    acquirability_mod.assert_join(_acq_coverage, ACQUIRABILITY_PATH)
    # Wiki links for where things come from: the quest and adventure-pack pages on gear,
    # and each augment's own page plus the drop places its `locations` field names.
    # AFTER acquirability, because an acquirable augment is linked by that ruling rather
    # than by the named-augment harvest; the guard fails the build when the harvest no
    # longer matches the catalog's named augments in either direction.
    _wiki_links = wiki_links_mod.load()
    wiki_links_mod.apply(variants, _wiki_links, _pack_mapping)
    _wiki_link_coverage = wiki_links_mod.check(variants, _wiki_links, _pack_mapping)
    # #205 — the same treatment for universal spell-DC affixes. `Spell Focus
    # Mastery` raises the DC of every school, but a school-ranked target credited
    # only exact name matches, so no sacred/quality/insightful focus could ever be
    # picked. Expanding into the seven schools at the same bonus type lets the
    # existing max-per-(stat, stacking type) bucketing reproduce both wiki rules:
    # same type collapses to the highest, different types stack. Covers BOTH the
    # item and set-bonus channels (516 set tiers grant it).
    # #928 — inspect actual source names before expansion removes compounds.
    _compound_source_names = [a.get("stat") for v in variants
                              for a in v.get("affixes", [])]
    _compound_source_names += [a.get("stat") for v in variants
                               for tier in v.get("parsed_set_bonuses", [])
                               for a in tier.get("affixes", [])]
    compound_spell_evidence_mod.check_compound_evidence(_compound_source_names)
    _spell_focus_counts = spell_focus_mod.expand_variants(variants, _wiki_affixes["records"])
    # The crafting/choice pools are a THIRD channel the variant pass cannot reach:
    # their options live in their own top-level arrays, not on a variant. Because
    # the universal names leave the picker, an unexpanded option here would target a
    # stat no player can rank — reachable before this change, unreachable after.
    # That is a silent loss, and the set-bonus orphan guard does not cover these
    # pools. Same `{stat, bonus_type, ...}` shape, so the same expander applies.
    # Each pool is expanded where it is built; this one already exists here. A dino
    # insert is a multi-affix record, so the expansion goes one level in.
    for _insert in dino_inserts:
        if _insert.get("affixes"):
            _insert["affixes"] = spell_focus_mod.expand_affixes(_insert["affixes"])
    # #289 — the Dino SET defs are a separate flat-affix structure (no tiers) and
    # carry their own universal spell-DC wording: The Legendary Dread Isle's
    # Curse grants `Spell DCs | Profane | 2`, which scored zero against every
    # school priority until `spell dcs` joined the universal allowlist. Same
    # one-level-in expansion as the inserts above.
    # #293 — the same channel also carries its own umbrella wording: Echoes of
    # the Walking Ancestors and The Legendary Dread Isle's Curse grant `Well
    # Rounded`, which the variant pass (umbrella_mod.expand_variants above)
    # cannot reach because these defs are a top-level array, not a variant.
    # Same one-level-in expansion as spell_focus below, umbrella first to
    # mirror the variant-pass order (the families are disjoint, so order only
    # affects readability).
    for _dset in dino_sets:
        if _dset.get("affixes"):
            _dset["affixes"] = umbrella_mod.expand_affixes(_dset["affixes"])
            _dset["affixes"] = spell_focus_mod.expand_set_affixes(_dset["affixes"])
    # U4 — per-channel spelling guard: no dino_sets stat may be a fold-away
    # synonym from the frozen registry ("Universal Spellpower" hid here because
    # this hand-carried wiki channel never passed through a synonym fold). Runs
    # AFTER the expansion above so it inspects the channel exactly as emitted;
    # raises on zero records — an empty channel is a failure, never a pass.
    dino_parser_mod.check_set_records_spelling(dino_sets)
    # #293 — per-channel expansion guard: after the expansions above, no
    # dino_sets stat may be an expanded-away umbrella/universal name or an
    # unsplit compound from the parse-time split table. Same refuses-zero
    # semantics as the spelling guard.
    dino_parser_mod.check_set_records_expanded(dino_sets)
    # #870 (U81.4) — no set bonus grants Universal spellpower/lore any more;
    # every set channel expands them per-element and is guarded on its own.
    spell_focus_mod.check_set_channel(
        "dino_sets", (a.get("stat") for _d in dino_sets for a in _d.get("affixes") or []))
    # #169 — the same treatment for the version-bearing affixes inside SET BONUS
    # tiers. The item split above cannot reach this channel: a tier affix is
    # `{"stat": ..., "bonus_type": ...}` while an item affix is
    # `{"name": ..., "type": ...}`, so a name-keyed predicate runs over it and
    # matches nothing. Protector's Heart granted `Parrying` — a name the picker
    # no longer offers — until this ran.
    _parrying_sets = parrying_split_mod.expand_set_bonuses(variants, _parrying_shard)
    _ha_sets = heightened_awareness_mod.expand_set_bonuses(variants, _ha_shard)
    # #171 — Speed's set-bonus channel. Note it expands to MOVEMENT ONLY, not to
    # the three stats the item channel produces: the wiki writes the Marshwalker
    # bonus as prose ("+30% Enhancement bonus to movement speed"), not as a
    # `{{Speed|30}}` invocation, so the attack-speed half the enchantment carries
    # is not stated here. gear-planner's affix name is a collision, not the same
    # mechanic. Takes no shard for the same reason — there is no tooltip to read.
    _speed_sets = speed_split_mod.expand_set_bonuses(variants)

    # A quarantined tier affix is DROPPED, so the set silently loses that bonus
    # rather than granting a guessed one. Quarantining is the right call — it is
    # exclude-until-verified — but a silent one defeats the point: the rule is
    # that a visible gap beats a confident wrong number, and a dropped affix is
    # not visible. Nothing asserted this before, and #171 adds a value-keyed
    # quarantine path for Speed that would have been the first to go quiet.
    _set_quarantined = {"parrying": _parrying_sets["quarantined"],
                        "heightened_awareness": _ha_sets["quarantined"],
                        "speed": _speed_sets["quarantined"]}
    if any(_set_quarantined.values()):
        raise SystemExit(
            "set-bonus affixes were quarantined — the wiki has not stated those "
            "magnitudes, so those sets silently lost a bonus. Harvest them or "
            "record the reading:\n  " +
            "\n  ".join(f"{name}: {n}" for name, n in _set_quarantined.items() if n))

    # A set-bonus tier still naming an expanded-away stat grants something no
    # player can rank. The allowlist is empty: `speed` was the last entry and is
    # expanded above as of #171, so any NEW orphan fails the build rather than
    # going quiet.
    _KNOWN_SET_BONUS_ORPHANS = ()
    _expanded_away_map = {
        **umbrella_mod.umbrella_expansion(),
        **spell_focus_mod.expanded_away(),
        **speed_split_mod.EXPANDED_AWAY,
        **parrying_split_mod.EXPANDED_AWAY,
        **command_split_mod.EXPANDED_AWAY,
        **riposte_split_mod.EXPANDED_AWAY,
        **heightened_awareness_mod.EXPANDED_AWAY,
        # #249 — no set-bonus tier names a compound absorption stat today, so
        # this registration is a standing gate rather than a live expansion: a
        # set bonus carries no per-item shard key to read a Sonic flag from, so
        # a future one must fail the build loudly rather than be guessed.
        **absorption_split_mod.EXPANDED_AWAY,
        # #191 — same standing gate for the resistance compound.
        **er_split_mod.EXPANDED_AWAY}
    _set_orphans = enchantment_split_mod.set_bonus_orphans(
        variants, _expanded_away_map, allow=_KNOWN_SET_BONUS_ORPHANS)
    if _set_orphans:
        raise SystemExit(
            "set-bonus affixes name an expanded-away stat no player can rank:\n  " +
            "\n  ".join(f"{s} — {stat} {val}" for s, stat, val in _set_orphans))

    _rankable_list = rankable_affixes(planner_records, _untyped_allow, variants)
    # #381 — the fold entries no channel fired this build. Upstream ADOPTED four
    # of the five `Legendary <stat>` folds in the 2026-08-18 refresh: they now
    # arrive already folded, so nothing is left to fold, no affix carries the
    # provenance receipt, and the engraved names left the picker vocabulary — a
    # character saved before the refresh ranks a name nothing carries and nothing
    # redirects. Derived, never hand-listed: the next adoption does this again,
    # silently.
    #
    # UNIONED across all three channels the fold runs on: a label folded in the
    # augment pool alone (`Legendary Conditioning`, which name_corrections mints
    # from `False Life (%)` upstream of the fold) is live, not retired. That is
    # also why the condition is "did not fire" rather than "has zero
    # occurrences" — all five have zero RAW occurrences today.
    _retired_legendary = legendary_fold_mod.retired_labels(
        _legendary_fold_cov_sets, _legendary_fold_cov, _legendary_fold_cov_augments)
    # And the guard that keeps the migration honest: substituting a saved
    # priority onto a stat the picker no longer ships would repair the save into
    # a different silent zero. Checked against the SAME curated list the picker
    # suggests from.
    legendary_fold_mod.assert_targets_rankable(_retired_legendary, _rankable_list)
    # #91 (U1) — the Utility tier's counting vocabulary: Bool presence names
    # passing presence-minus-magnitude (the subtraction drops the four
    # dual-nature names), RESTRICTED to the curated tier-1 list. #343 removed
    # the allow-dispositioned untyped procs from this union — they stayed
    # rankable in the picker but stopped being counted. Computed
    # AFTER every correction/split above so demoted-to-presence affixes are
    # seen, and against the SAME records rankable_affixes read, so the
    # subtraction is exact. Stamped as metadata below; the app consumes the
    # stamp rather than re-deriving it.
    _utility_counting = utility_procs_mod.counting_set(
        planner_records, _rankable_list)
    # #91 (U3, KTD10) — the FULL presence-minus-magnitude population size, kept
    # beside the tier-1 restriction for the coverage disclosure: it states how
    # much of the derivable population v1 deliberately does not count yet.
    _utility_presence_full = len(
        utility_procs_mod.presence_counting_names(planner_records)
        - set(_rankable_list))
    # #305 — per-channel helpless-spelling guard, item-attached channel: no
    # parsed_set_bonuses tier may still carry a fold-away helpless-damage
    # spelling (the set_parser parse seam folds them to `Damage to helpless
    # enemies`). Same refuses-zero semantics as the dino_sets spelling guard;
    # the def channels get their own calls below (per-channel, never vouched
    # for by a sibling). Runs AFTER the expansions above so it inspects the
    # channel exactly as emitted. docs/wiki-evidence/helpless-damage.md.
    set_tier_folds_mod.check_channel(
        "parsed_set_bonuses",
        (a.get("stat")
         for v in variants for t in v.get("parsed_set_bonuses") or []
         for a in t.get("affixes") or []))
    spell_focus_mod.check_set_channel(
        "parsed_set_bonuses",
        (a.get("stat")
         for v in variants for t in v.get("parsed_set_bonuses") or []
         for a in t.get("affixes") or []))
    # #694 — target-conditional set clauses ("+5 Artifact bonus to hit and
    # damage vs. Evil creatures") are FLAGGED at the set_parser seam, never
    # emitted as stats. Two things here: the disclosure (how many clauses the
    # seam dropped, and from which sets — a visible gap, never a silent one)
    # and the guard (no emitted stat in either set channel carries the
    # condition, which would mean the seam did not run on that channel).
    # docs/wiki-evidence/target-conditional-set-bonuses.md.
    _tc_sets = collections.Counter()
    _tc_seen = set()
    for v in variants:
        for t in v.get("parsed_set_bonuses") or []:
            for f in t.get("flagged") or []:
                if f.get("reason") == set_mod.TARGET_CONDITIONAL_REASON:
                    key = (t.get("set"), t.get("pieces_required"), f.get("raw"))
                    if key not in _tc_seen:
                        _tc_seen.add(key)
                        _tc_sets[t.get("set")] += 1
    _tc_leaked = sorted({(t.get("set"), a.get("stat"))
                         for v in variants for t in v.get("parsed_set_bonuses") or []
                         for a in t.get("affixes") or []
                         if set_mod.is_target_conditional(a.get("stat"))})
    if _tc_leaked:
        raise SystemExit(
            "target-conditional set clause(s) reached parsed_set_bonuses as a scoring "
            "stat — the set_parser seam did not flag them (#694):\n  "
            + "\n  ".join(f"{s_} — {stat!r}" for s_, stat in _tc_leaked))
    if not _tc_sets:
        raise SystemExit(
            "target-conditional set guard: the seam flagged ZERO clauses, but the "
            "catalog is known to carry Crypt Raider's two (#694) — either the wording "
            "changed upstream (re-read the set) or the seam stopped running")
    _target_conditional_set_coverage = {
        "clauses_flagged": sum(_tc_sets.values()),
        "sets": sorted(_tc_sets),
        "per_set": dict(sorted(_tc_sets.items())),
        "reason": set_mod.TARGET_CONDITIONAL_REASON,
    }
    # Vecna Lost Purpose: the membership set defs come from the SAME set catalog that feeds
    # intrinsic set members (single source of truth), so an awakened Lost Purpose set gives the
    # identical bonus + stat vocabulary as an intrinsically-completed one. Attach the
    # chosen-set-membership slot (pool = same-tier Vecna sets that resolve to a def)
    # to every item carrying a `lost_purpose` tier marker.
    membership_defs = membership_mod.build_membership_set_defs(_set_catalog)  # reuse the catalog loaded above
    for _mdef in membership_defs.values():                     # #205, third channel
        for _tier in _mdef.get("tiers") or []:
            if _tier.get("affixes"):
                _tier["affixes"] = spell_focus_mod.expand_set_affixes(_tier["affixes"])
    # #305 — the same guard on the membership-def channel (built from the same
    # set catalog through the same parse seam, but a separate emitted structure
    # a sibling guard cannot vouch for).
    set_tier_folds_mod.check_channel(
        "membership_set_defs",
        (a.get("stat")
         for _d in membership_defs.values() for _t in _d.get("tiers") or []
         for a in _t.get("affixes") or []))
    spell_focus_mod.check_set_channel(
        "membership_set_defs",
        (a.get("stat")
         for _d in membership_defs.values() for _t in _d.get("tiers") or []
         for a in _t.get("affixes") or []))
    _tc_leaked_defs = sorted({(_n, a.get("stat"))
                              for _n, _d in membership_defs.items()
                              for _t in _d.get("tiers") or []
                              for a in _t.get("affixes") or []
                              if set_mod.is_target_conditional(a.get("stat"))})
    if _tc_leaked_defs:
        raise SystemExit(
            "target-conditional set clause(s) reached membership_set_defs as a "
            "scoring stat (#694):\n  "
            + "\n  ".join(f"{s_} — {stat!r}" for s_, stat in _tc_leaked_defs))

    # #683 — the DISCLOSED name splits. Measured here, beside the fold guards,
    # because it is the same question asked the other way: `helpless_fold`
    # asserts a family IS folded, this asserts a family is still exactly as
    # fragmented as the disclosure tells the player it is. Both set channels are
    # measured, and the entry declares a count for each — a spelling absent from
    # `membership_set_defs` declares 0 there, so a refresh that starts emitting
    # it fails the build instead of silently widening the population the notice
    # quotes. docs/wiki-evidence/critical-multiplier-19-20.md.
    # #713 (#214 Option B with C) — the rendered-tooltip shard and the conditional
    # detector. The roster is COMPUTED from the records just built — every
    # rankable name with a numeric, non-Bool, non-expanded item carrier — never
    # a hand list, so a new rankable name cannot ship unharvested and unruled.
    # `check` raises on an unruled candidate, on evidence drift, on a stale
    # ruling, on a roster name with neither a tooltip nor a recorded reason, and
    # on a `quarantine` ruling no quarantine entry carries out.
    _tooltip_shard = affix_tooltip_mod.load_shard()
    _cond_adj = affix_tooltip_mod.load_adjudications()
    _rankable_set_for_tooltips = set(_rankable_list)
    _tooltip_roster = set()
    for v in variants:
        if not v.get("wiki_url") or "/page/Item:" not in str(v.get("wiki_url")):
            continue
        for a in v.get("affixes") or []:
            n = a.get("name"); t = a.get("type")
            if n not in _rankable_set_for_tooltips or t == "Bool" or a.get("via"):
                continue
            try:
                float(a.get("value"))
            except (TypeError, ValueError):
                continue
            _tooltip_roster.add(n)
    _quarantine_affix_names = {e.get("name") for ents in _cond_q.values() for e in ents}
    _affix_tooltip_coverage = affix_tooltip_mod.check(
        _tooltip_shard, _cond_adj, sorted(_tooltip_roster), _quarantine_affix_names)
    _conditional_disclosures = affix_tooltip_mod.disclosures(_cond_adj)
    # #852 — the bonus-type cross-check: every harvested tooltip's stated type
    # against what its own carrier stores (and, for a label whose prefix names a
    # different type — `Exceptional Seeker +5` stating Insight — against every
    # carrier still stored at the label's type: the #697 regression guard).
    # Runs AFTER the type corrections overlay, so a corrected carrier agrees and
    # an uncorrected one is the finding. Raises on an unruled disagreement, a
    # stale ruling, evidence drift, and a run that compared nothing.
    _affix_type_cross_check = affix_tooltip_mod.cross_check(
        _tooltip_shard, variants, affix_tooltip_mod.load_crosscheck_adjudications())

    _split_mechanics = split_mechanics_mod.load(SPLIT_MECHANICS_PATH)
    _split_spellings = [sp for _e in _split_mechanics for sp in _e.get("spellings") or []]
    _split_measured = split_mechanics_mod.measure(_split_spellings, {
        "parsed_set_bonuses": ((a.get("stat"), t.get("set"))
                               for v in variants
                               for t in v.get("parsed_set_bonuses") or []
                               for a in t.get("affixes") or []),
        "membership_set_defs": ((a.get("stat"), _name)
                                for _name, _d in membership_defs.items()
                                for _t in _d.get("tiers") or []
                                for a in _t.get("affixes") or []),
    })
    split_mechanics_mod.assert_population(
        _split_mechanics, _split_measured, inspected=len(variants))
    membership_mod.attach_lost_purpose_slots(variants, membership_defs)
    # #766 — the Slaver's Set Bonus slot, same primitive. The names its pools
    # offer that resolved to no set def are returned here and disclosed in
    # `slavers_coverage` below, never mapped onto a near-miss.
    _slv_membership = membership_mod.attach_slavers_set_bonus_slots(variants, membership_defs)
    membership_mod.attach_sovereign_slots(variants, membership_defs)
    acquisition_origins.expand(variants)
    _pack_coverage = packs_mod.check(variants, _pack_mapping)
    skybreaker.separate_marker(variants, harvest_meta_mod.load()["records"])
    avithoul_bluff.restore(variants, harvest_meta_mod.load()["records"])
    locus_manslayer.separate_marker(variants, harvest_meta_mod.load()["records"])
    nonfunctional_markers.separate_markers(variants, harvest_meta_mod.load()["records"])
    wizardry_ranks.correct_fixed_ranks(variants, harvest_meta_mod.load()["records"])
    fixed_power.correct_power(variants, harvest_meta_mod.load()["records"])
    null_sickle.bind_hands(variants, harvest_meta_mod.load()["records"])
    perfected_helm.separate_augmentation(variants, harvest_meta_mod.load()["records"])
    _expand_war_wizard_sp(variants, harvest_meta_mod.load()["records"])
    _expand_murderous_edge(variants, harvest_meta_mod.load()["records"])
    _expand_legendary_mineral(variants, harvest_meta_mod.load()["records"])
    cold_of_night.apply_presence(variants, harvest_meta_mod.load()["records"])
    with hunting_horn.RECEIPT.open(encoding="utf-8") as receipt:
        hunting_horn.separate_marker(variants, harvest_meta_mod.load()["records"], json.load(receipt))
    placeholder_labels.separate(variants)
    variants, cov = verify_mod.apply(variants)          # per-affix verification gate

    # U4 — Dino Set-Bonus: activate the chosen-set-membership slot on the Dinosaur
    # Bone Armor/Helmet/Cloak Set-Bonus hosts. Same primitive as Vecna Lost Purpose;
    # the 6 Dino sets are self-seeded from the same catalog, crafted at the Dinosaur
    # Bone station. Mutates the blank dicts in place — they are already IN `variants`
    # as of #338, so this reaches the emitted records without a re-append.
    membership_mod.attach_dino_set_bonus_slots(dino_blanks, membership_defs)

    # U2 — Augment Sets: stamp the 21 "Set Augment: X" Colorless augment variants
    # with their set linkage (canonical `set` name, `pieces_required`, and the
    # `set_augment` source-family marker) and flip them verified so they enter the
    # solve. Run AFTER verify (like the Dino blanks): a Set Augment ships an empty
    # affix list, so passing back through verify quarantines it; stamping verified
    # here makes the flip stick. The defs come from the SAME augment_sets seed that
    # the top-level `augment_set_defs` key (emitted below) exposes to the solver.
    augment_set_defs = membership_mod.build_augment_set_defs()
    # #289 — the FOURTH universal spell-DC channel, and the one Esoterica shipped
    # broken in: these defs are built from their own seed and never pass through
    # the variant expansion, so a universal stat here (`Spell DCs`) granted a
    # bonus no player could rank and the solver never pursued the set. Same
    # one-level-in shape as the membership defs above.
    for _adef in augment_set_defs.values():
        for _tier in _adef.get("tiers") or []:
            if _tier.get("affixes"):
                _tier["affixes"] = spell_focus_mod.expand_set_affixes(_tier["affixes"])
    # #289 — and the guard that makes the gap impossible to reopen quietly: the
    # def channels get the same expanded-away orphan check the variant set-bonus
    # channel has had since #171. Empty allowlist by design.
    _def_orphans = enchantment_split_mod.set_def_orphans(
        {"membership": membership_defs, "augment": augment_set_defs},
        _expanded_away_map, allow=())
    if _def_orphans:
        raise SystemExit(
            "set-def tier affixes name an expanded-away stat no player can rank:"
            "\n  " +
            "\n  ".join(f"{s} — {stat} {val}" for s, stat, val in _def_orphans))
    # #305 — the same guard on the augment-set-def channel. Its fold lives in
    # the reviewed seed itself (augment_sets.json canonicalized `Damage vs.
    # Helpless`, the channel's established precedent — see the seed's
    # `stat_note`), so this guard is what keeps the spelling from returning.
    set_tier_folds_mod.check_channel(
        "augment_set_defs",
        (a.get("stat")
         for _d in augment_set_defs.values() for _t in _d.get("tiers") or []
         for a in _t.get("affixes") or []))
    spell_focus_mod.check_set_channel(
        "augment_set_defs",
        (a.get("stat")
         for _d in augment_set_defs.values() for _t in _d.get("tiers") or []
         for a in _t.get("affixes") or []))
    # #702 — a def stat that is an alias VARIANT of a rankable canonical. The
    # hand-curated augment_sets.json seed stored Arcane Barrier's bonus under the
    # wiki's spelling (`Magical Resistance Rating Cap`) while every other carrier
    # of that stat — the Solar Gems of MRR Cap, ~16 named-set tiers — carries
    # gear-planner's `Magical Sheltering Cap`. Nothing failed: the seed's own
    # _meta.unscored_stats said the stat had no canonical, which was true on the
    # day it was written and false once the gems shipped, and #672 then surfaced
    # the raw spelling in the picker as a twin no default solve could score. The
    # alias table is the ONE place a variant->canonical relationship is recorded,
    # so a def channel naming a variant is a def channel that will score against
    # the wrong bucket. Both channels, same pass as the orphan check above.
    _alias_map_for_defs, _ = vocabulary_mod.load_affix_aliases()
    _def_alias_variants = sorted(
        (chan, set_name, a.get("stat"), _alias_map_for_defs[a.get("stat")])
        for chan, defs in (("membership", membership_defs), ("augment", augment_set_defs))
        for set_name, _d in defs.items()
        for _t in _d.get("tiers") or []
        for a in _t.get("affixes") or []
        if a.get("stat") in _alias_map_for_defs)
    if _def_alias_variants:
        raise SystemExit(
            "set-def tier affixes name an alias VARIANT of a canonical stat — the "
            "bonus would score in its own bucket, invisible to the canonical name "
            "(canonicalize the seed, #702):\n  " +
            "\n  ".join(f"{c}: {s_} — {stat!r} -> {canon!r}"
                        for c, s_, stat, canon in _def_alias_variants))
    augment_sets_mod.attach_augment_set_slots(variants, augment_set_defs)
    # #316 — the attach above also forwards each variant's baked `fits_slots`
    # (stamped at the variant loop from src.colors) onto its def; this guard
    # fails the build if any def was left matrix-less by join drift.
    augment_sets_mod.assert_def_matrix_join(augment_set_defs, variants)
    for definition in augment_set_defs.values():
        definition["acquisition_routes"] = ["raid"]
    acquisition_filters.apply(
        variants, {**harvest_meta_mod.load()["records"], **cove_sources}, _pack_mapping,
        vocabulary_mod._load(membership_mod.AUGMENT_SETS_PATH)["sets"],
        planner_mod.load_ml_corrections(),
    )

    # U81 Nearly Complete: expose the parametric choice-slot effect pool. Items
    # carrying a `nearly_complete: <category>` field draw one option from it (host
    # items pending wiki; the pool + machinery ship now).
    nc = nc_mod.build_nearly_complete()
    # #211 — the category NC pool is ATOMIC (one record per option): the
    # expansion goes one level IN, inside the option's own affix list, exactly
    # as the Viktranium channel below. The Skill-category menus offer the
    # ability-skills umbrellas ("Charisma Skills +6"), and one craft grants
    # every component skill together.
    for _opt in nc["records"]:
        if _opt.get("affixes"):
            _opt["affixes"] = spell_focus_mod.expand_affixes(_opt["affixes"])

    # U75 (Chill of Ravenloft) Viktranium ("Lamordia") crafting: expose the typed choice-slot pool
    # keyed by (slot_type, item-category). Items carrying `lamordia_slots` draw
    # one option per slot from the matching pool (tier from host ML at solve time).
    # #365 — the curated wiki-sourced pool relocation, applied to the loaded
    # catalog immediately BELOW the loader and ABOVE the builder, so
    # `build_viktranium` reads pools that match the wiki's table assignment and
    # no second code path exists. gear-planner owns the affix vocabulary; the
    # wiki owns which (slot_type, category) pool an option belongs to, and it
    # files `Woeful Quality Spell Focus Mastery` in the Accessories Wicked
    # table while gear-planner carries it under `Woeful (Weapon)`. That left
    # the Woeful accessory pool offering DCs as Profane and Sacred only, so a
    # caster slotting a Woeful accessory could never reach the +2 Quality DC
    # the game grants. `check` runs on the catalog as loaded — that is what the
    # staleness guard means: it fails the build if upstream fixed the
    # misfiling (retire the shard), if the destination already offers the
    # option (a no-op correction), or if the option's vocabulary/ml moved.
    _vik_pool_relocations = vik_pool_mod.load(VIK_POOL_CORRECTIONS_PATH)
    _vik_pool_checked = vik_pool_mod.check(_vik_pool_relocations, crafting)
    _vik_pool_coverage = vik_pool_mod.apply(_vik_pool_relocations, crafting)
    vik = vik_mod.build_viktranium(crafting)
    # #283 — the `(quarterstaff)` sibling pools are read softly (not every pool
    # HAS a sibling), so a dropped upstream key would silently under-credit every
    # quarterstaff host rather than fail. Pin the ones known to ship.
    _vik_qs_checked = vik_mod.assert_quarterstaff_pools(vik["coverage"])
    # #205, third channel. A Viktranium option is a multi-affix record like a dino
    # insert, so the expansion goes one level IN — inside the option's own affix
    # list, never across the record list. Expanding across records turned one
    # universal spell-DC option into seven competing options for the same slot,
    # so a player ranking two schools had to spend two Viktranium slots to get
    # what one option grants in game.
    for _opt in vik["records"]:
        if _opt.get("affixes"):
            _opt["affixes"] = spell_focus_mod.expand_affixes(_opt["affixes"])

    # Legendary Green Steel (#194, unified by #687): ONE multi-tier choice-slot
    # pool for both blank classes, keyed by (item_class, tier). Hosts carry
    # `legendary_green_steel_tiers` ([{tier, item_class}]); the solver crafts one
    # option per declared slot. Sourced NATIVELY from the crafting catalog's six
    # T<n> (Equipment|Weapon) menus — no wiki_url gate, no type remap, no
    # quarantine. #374/KTD2 — thread the ALREADY-RENAMED `crafting` catalog: a
    # `catalog=None` default re-reads the raw file and bypasses the canon rename
    # applied at the catalog's single load point above, which is how 18 weapon
    # options once shipped under upstream's generic spellings.
    lgs = lgs_mod.build_legendary_green_steel(crafting)
    # #194 — the pool is ATOMIC and, being reachable, expanded exactly as the
    # Nearly Complete and Viktranium channels above: one level IN, inside the
    # option's own affix list. 18 of the 81 accessory options are the
    # ability-skills umbrellas ("Charisma Skills +22 Competence") that
    # `spell_focus` expands into their component skills, and one craft grants
    # every component together. Expanding ACROSS the record list would turn one
    # craft into N mutually exclusive ones — the fan-out defect the registry gate
    # exists to catch. The weapon options carry no universal name and pass
    # through the same call untouched.
    for _opt in lgs["records"]:
        if _opt.get("affixes"):
            _opt["affixes"] = spell_focus_mod.expand_affixes(_opt["affixes"])
            # The gear-planner recipe name IS the umbrella ("Charisma Skills"), and
            # the universal-name walk in tests/test_spell_focus.py reads a record's
            # `name` as well as its stats. Name the option by its engraved label
            # instead ("Competence Charisma Skills"), which is what the expanded
            # affixes already carry as `via` and how the Viktranium pool names its
            # own universal options — the craft instruction the player sees is the
            # affix list, so nothing is lost.
            _via = next((a.get(spell_focus_mod.PROVENANCE_KEY) for a in _opt["affixes"]
                         if a.get(spell_focus_mod.PROVENANCE_KEY)), None)
            if _via and spell_focus_mod.is_universal(_opt.get("name")):
                _opt["name"] = _via
    # #194 — the hosts. `planner_items` surfaces `legendary_green_steel_tiers` (the
    # 8 ML-26 accessory blanks and the 40 weapon blanks) from each item's own
    # `crafting[]`. Only a `verified` host keeps its tiers, for the reason the
    # Essence gate below gives: crafting real numbers onto a record we do not trust
    # is how an unverified item becomes a recommendation. Counted per class so the
    # coverage can say how many hosts each blank population actually reaches, and
    # so the registry's host-marker trigger sees them.
    _lgs_active, _lgs_pending = {}, {}
    _lgs_class_hosts = {c: 0 for c in lgs_mod.CLASSES}
    _lgs_class_slots = {c: 0 for c in lgs_mod.CLASSES}
    for v in variants:
        if not v.get("legendary_green_steel_tiers"):
            continue
        if v.get("verification") == essence_mod.REQUIRED_VERIFICATION:
            _lgs_active[v["source_item"]] = len(v["legendary_green_steel_tiers"])
            for _cls in {_slot["item_class"] for _slot in v["legendary_green_steel_tiers"]}:
                _lgs_class_hosts[_cls] += 1
            for _slot in v["legendary_green_steel_tiers"]:
                _lgs_class_slots[_slot["item_class"]] += 1
        else:
            _lgs_pending[v["source_item"]] = len(v["legendary_green_steel_tiers"])
            v["legendary_green_steel_tiers"] = None
    lgs["coverage"]["hosts_active"] = len(_lgs_active)
    lgs["coverage"]["tier_slots_active"] = sum(_lgs_active.values())
    lgs["coverage"]["hosts_pending"] = sorted(_lgs_pending)
    for _cls in lgs_mod.CLASSES:
        lgs["coverage"]["by_class"][_cls]["hosts_active"] = _lgs_class_hosts[_cls]
        lgs["coverage"]["by_class"][_cls]["tier_slots_active"] = _lgs_class_slots[_cls]
        if not _lgs_class_hosts[_cls]:
            raise SystemExit(
                f"Legendary Green Steel ({_cls}): the pool has options but NO verified "
                f"{_cls} host carries a tier. The pool would be inert while the coverage "
                f"gate reports the labels served — the overstatement this gate exists to prevent.")

    # #766 — Slaver's crafting: the four typed slots on the six hosts, one pool
    # keyed by (slot, tier), sourced natively. ATOMIC, and expanded exactly as the
    # Legendary Green Steel pool above: one level IN, inside the option's own affix
    # list. The Suffix pools carry `Resistance` (the all-saves umbrella), which
    # `spell_focus` expands into the three saves — one craft, three saves, ONE
    # record. Expanding across the record list would be the fan-out defect the
    # registry gate exists to catch, and leaving it folded would credit a save
    # nobody ranked by that name.
    slv = slavers_mod.build_slavers(crafting)
    for _opt in slv["records"]:
        if _opt.get("affixes"):
            _opt["affixes"] = spell_focus_mod.expand_affixes(_opt["affixes"])
            _via = next((a.get(spell_focus_mod.PROVENANCE_KEY) for a in _opt["affixes"]
                         if a.get(spell_focus_mod.PROVENANCE_KEY)), None)
            if _via and spell_focus_mod.is_universal(_opt.get("name")):
                _opt["name"] = _via
    # The hosts: only a `verified` host keeps its slots (the Legendary Green Steel
    # rule above), counted per tier so the coverage says what each tier reaches.
    _slv_active, _slv_pending = {}, {}
    _slv_tier_hosts = {t: 0 for t in slavers_mod.TIERS}
    _slv_tier_slots = {t: 0 for t in slavers_mod.TIERS}
    for v in variants:
        if not v.get("slavers_slots"):
            continue
        if v.get("verification") == essence_mod.REQUIRED_VERIFICATION:
            _slv_active[v["source_item"]] = len(v["slavers_slots"])
            for _t in {_slot["tier"] for _slot in v["slavers_slots"]}:
                _slv_tier_hosts[_t] += 1
            for _slot in v["slavers_slots"]:
                _slv_tier_slots[_slot["tier"]] += 1
        else:
            _slv_pending[v["source_item"]] = len(v["slavers_slots"])
            v["slavers_slots"] = None
    # #765 — randomly-rolled effect groups, attached from the catalog's PER-ITEM
    # pools. The solver has modelled roll groups from the start and every consumer
    # reads them; nothing fed the field, because its old source was the free-text
    # parser the gear-planner overhaul retired. Sourced structurally here instead,
    # which is also what AGENTS.md requires — gear-planner is read structurally and
    # its free text is never re-parsed.
    _rolls = roll_groups_mod.build()
    _roll_by_host = _rolls["by_host"]
    _roll_hosts_live = 0
    _roll_groups_live = 0
    for v in variants:
        groups = _roll_by_host.get(v.get("source_item"))
        if not groups:
            continue
        # Never clobber a group the variant already carries: the legacy parser path
        # still exists for any record that reaches it, and two sources writing the
        # same field is how one silently wins.
        if v.get("roll_groups"):
            continue
        v["roll_groups"] = [dict(g) for g in groups]
        _roll_hosts_live += 1
        _roll_groups_live += len(groups)
    _rolls["coverage"]["hosts_live"] = _roll_hosts_live
    _rolls["coverage"]["groups_live"] = _roll_groups_live
    if not _roll_hosts_live:
        raise SystemExit(
            "roll groups: the catalog produced groups but NO variant took one. The "
            "host join is by `source_item`; a rename upstream would look exactly "
            "like this, and the pool would be silently inert.")

    slv["coverage"]["hosts_active"] = len(_slv_active)
    slv["coverage"]["slots_active"] = sum(_slv_active.values())
    slv["coverage"]["hosts_pending"] = sorted(_slv_pending)
    slv["coverage"]["set_bonus_hosts"] = _slv_membership["hosts"]
    slv["coverage"]["set_names_unresolved"] = _slv_membership["set_names_unresolved"]
    for _t in slavers_mod.TIERS:
        slv["coverage"]["by_tier"][_t]["hosts_active"] = _slv_tier_hosts[_t]
        slv["coverage"]["by_tier"][_t]["slots_active"] = _slv_tier_slots[_t]
        if not _slv_tier_hosts[_t]:
            raise SystemExit(
                f"Slaver's crafting ({_t}): the pool has options but NO verified host carries "
                "a slot. The pool would be inert while the coverage gate reports the labels "
                "served — the overstatement this gate exists to prevent.")
    if not _slv_membership["hosts"]:
        raise SystemExit("Slaver's crafting: no variant received a Set Bonus membership slot; "
                         "the `(Legendary )Slaver's Set Bonus` labels would read as served by nothing.")

    # Essence Crafting — the Gem of Many Facets' three menus and the other three
    # host families (#193/#599/#764). An option is offered only when its
    # PLACEMENT, BONUS TYPE and ML CURVE are all sourced; `catalog_stats` is
    # passed so an option naming a stat nothing else uses cannot slip through and
    # get a private bucket that stacks with every real item. That is the
    # double-count the bonus-type harvest exists to prevent, and it would arrive
    # through the front door.
    _catalog_stats, _catalog_units = set(), {}
    for _v in variants:
        for _a in _v.get("affixes") or []:
            _st = _a.get("stat")
            if not _st:
                continue
            _catalog_stats.add(_st)
            if essence_source_mod.supplies_bench_unit(_v):
                _catalog_units.setdefault(_st, set()).add(_a.get("unit") or "flat")
    # #837 audit — every bonus type the catalog actually buckets by, so a crafted
    # affix can never be minted into a bucket nothing native can join.
    _catalog_types = {(_a.get("bonus_type") or "").strip()
                      for _v in variants for _a in (_v.get("affixes") or [])
                      if (_a.get("bonus_type") or "").strip()
                      and _a.get("bonus_type") not in ("Bool", "boolean")}
    # #843 — the stats the catalog carries ONLY as on/off flags: every native
    # carrier typed `Bool`. The Essence pool mints a row naming one as presence,
    # the way the bench does (#838), so the solver never ranks `Holy` as a number.
    _presence_types = {}
    for _v in variants:
        for _a in _v.get("affixes") or []:
            _st = _a.get("stat")
            if _st:
                _presence_types.setdefault(_st, set()).add(
                    (_a.get("bonus_type") or "").strip() or None)
    _catalog_presence = {s for s, ts in _presence_types.items() if ts <= {"Bool", "boolean"}}
    # #795 — the full placement catalog, for the BUILDER: a missing type or
    # value is not a skip there, the player supplies it. Built FIRST because the
    # solver's pool is read out of it (#843) rather than from the wiki shards,
    # which is what keeps the two paths the same rows.
    essence_placements = essence_placements_mod.build_placement_catalog(
        catalog_stats=_catalog_stats, catalog_units=_catalog_units,
        catalog_types=_catalog_types)
    essence = essence_mod.build_essence_pool(
        essence_placements["groups"], catalog_stats=_catalog_stats,
        catalog_presence=_catalog_presence,
        source=essence_placements["source"], source_commit=essence_placements["source_commit"])
    # #843 — the pool's own two invariants, checked at the call site: every
    # numeric option buckets into a type some native affix already uses, and
    # every presence option names a stat the catalog ranks on/off. The first is
    # what stops a crafted affix stacking with everything; the second is what
    # stops the solver ranking a flag six times over.
    _bad_type = [(r["effect"], a["bonus_type"]) for r in essence["records"]
                 for a in r["affixes"]
                 if not a["presence"] and a["bonus_type"] not in _catalog_types]
    _bad_presence = [r["effect"] for r in essence["records"] for a in r["affixes"]
                     if a["presence"] and a["stat"] not in _catalog_presence]
    if _bad_type or _bad_presence:
        raise SystemExit(
            "Essence Crafting: the pool minted an option the catalog cannot bucket — "
            f"types with no native bucket: {sorted(_bad_type)[:5]}; presence options on a "
            f"valued stat: {sorted(_bad_presence)[:5]}")
    # #806 — the slot join, checked from the two sides the wiki cannot reach: the
    # anatomical gear-planner type each slot holds, and a second join written
    # independently against a different wiki table. Run here rather than inside
    # the builder because both need the finished variant list.
    essence_placements_mod.assert_slot_groups_match_the_catalog(variants)
    essence_placements_mod.assert_the_two_slot_joins_agree(
        {g for gs in essence_combined_mod.GROUP_OF_SLOT.values() for g in gs})

    # Only `verified` hosts keep live menus. `Trinket [Crafted]` declares the same
    # three and is quarantined with a placeholder ML 1 — crafting real numbers onto
    # a record we do not trust is how an unverified item becomes a recommendation.
    essence_active, essence_pending = {}, {}
    for v in variants:
        if not v.get("essence_slots"):
            continue
        if v.get("verification") == essence_mod.REQUIRED_VERIFICATION:
            essence_active[v["source_item"]] = len(v["essence_slots"])
        else:
            essence_pending[v["source_item"]] = len(v["essence_slots"])
            v["essence_slots"] = None
    essence["coverage"]["hosts_active"] = len(essence_active)
    essence["coverage"]["slots_active"] = sum(essence_active.values())
    essence["coverage"]["hosts_pending"] = sorted(essence_pending)
    if not essence_active:
        raise SystemExit(
            "Essence Crafting: the pool has options but NO verified host carries a menu. "
            "The pool would be inert while the coverage gate reports the labels served — "
            "exactly the overstatement this gate exists to prevent.")

    # #211 — the umbrella-affix detector. Every rankable-or-craftable name
    # sharing a registered family's component head-word (`... Focus`,
    # `... Absorption`, `... Save`, ...) or matching the umbrella name shapes
    # must resolve: either a mechanism models it (an expansion family, a
    # cross-add source) or a curated `atomic` ruling carries the
    # rendered-tooltip evidence. An unresolved candidate fails the build — it
    # is a latent #205 (232 affix instances credited nothing to any school
    # priority for the life of the feature; this detector's first sweep found
    # `Resistance` at 245 instances and the six ability-skills umbrellas).
    #
    # The universe is the PICKER's: worn rankable names PLUS every crafting
    # pool's affix names — `Constitution Skills` lives only in the
    # Nearly-Complete Skill menu and was invisible to a worn-only sweep. Runs
    # AFTER every pool is built for exactly that reason.
    _pool_names = vocabulary_mod.pool_affix_names(
        [nc["records"], vik["records"], sl["records"], lgs["records"],
         dino_inserts,
         *[v for v in (nc.get("per_item") or {}).values()]],
        set_defs=[membership_defs, augment_set_defs])
    _family_components = {c for comps in _expanded_away_map.values()
                          for c in comps}
    _modeled_names = set(_expanded_away_map) | set(
        cross_add_mod.SPELLPOWER_SOURCES) | set(cross_add_mod.LORE_SOURCES)
    _umbrella_universe = sorted(set(_rankable_list) | _pool_names)
    _umbrella_queue = vocabulary_mod.umbrella_candidates(
        _umbrella_universe, _family_components, _modeled_names)
    _umbrella_report = vocabulary_mod.check_umbrella_adjudications(
        _umbrella_queue,
        vocabulary_mod._load(vocabulary_mod.UMBRELLA_ADJUDICATIONS_PATH),
        _umbrella_universe)

    # U3 (#205) — the fan-out gate. Every single-pick choice-slot container is
    # declared in src/container_registry.py, and a container that turns ONE source
    # option into more than one record fails the build. That is the reported defect:
    # a choice slot takes exactly one record, so a split option delivers a fraction
    # of what the craft grants in game — a Viktranium craft granting seven spell
    # schools delivered one.
    #
    # The gate runs AFTER the dataset is assembled (see below, just before build_id),
    # not here, so it discovers its own containers by walking the built structure
    # instead of judging a hand-typed list of pools at this call site. That list was
    # its own hole: `nearly_complete_per_item` shipped 43 hosts and 147 records
    # without ever appearing in it, so nothing — including the pinned container
    # count — could see it. What IS collected here is each builder's SOURCE option
    # count, because only the builder knows how many options it read.
    _container_source_options = {
        "viktranium": vik["source_options"],
        "dino_inserts": dino_cov["insert_source_options"],
        "nearly_complete": nc["source_options"],
        "nearly_complete_per_item": nc["per_item_source_options"],
        "roll_groups_per_item": _rolls["source_options"],
        "seal": sl["source_options"],
        "legendary_green_steel": lgs["source_options"],
        "slavers": slv["source_options"],
        # One record per (menu, effect) by construction — the pool has no
        # multi-affix option to split, so source options and records are the
        # same population and the gate's equality check is exact.
        "essence_crafting": len(essence["records"]),
    }

    # Compendium browse index (U6): derived from the NATIVE roster (the built
    # variants' own source_item + slot + wiki_url), not the legacy roster_*.json
    # wiki-harvest shards. Under single-source completeness every native item is
    # solver-active, so every indexed item is "enriched" — the old indexed-only
    # layer has collapsed (see src.compendium). Does not feed the solver.
    comp_records, comp_cov = compendium_mod.build_compendium(variants)
    comp_cov["enriched_items"] = len(enriched_items)
    # Surface the strict-provenance disclosure: how many wiki effects were recorded
    # as unmapped (never guessed) across the enriched batches.
    comp_cov["enriched_unmapped_effects"] = sum(
        len(it.get("_enrich_unmapped", [])) for it in enriched_items)
    # R4 ML30-36 endgame-band coverage (U6): per (expansion, slot) counts derived
    # from the NATIVE roster (items carry ml + slot + wiki_url). Under single-source
    # completeness every band item is solver-active ("enriched"); Isle of Dread is
    # attributed via the native Dino signal, the rest reported per-slot as
    # "unattributed" (the coarser attribution — see src.band_frontier).
    band_cov = band_mod.band_coverage(variants)
    # U81 Nearly-Complete hosts activated via enrichment (items carrying an open
    # NC 4th-affix slot the solver crafts into).
    nc["coverage"]["hosts_activated"] = sum(
        1 for it in enriched_items if it.get("nearly_complete"))
    # U75 (Chill of Ravenloft) Viktranium hosts activated across the whole item pipeline — enriched
    # items (via the {{Lamordia Slot}} template) AND base-seed items (via their
    # human-readable Lamordia strings). Counted from the final variants, deduped
    # by source item so tier variants of one host count once. Honest disclosure.
    vik_host_slots = {}
    for v in variants:
        if v.get("lamordia_slots"):
            vik_host_slots[v["source_item"]] = len(v["lamordia_slots"])
    vik["coverage"]["hosts_active"] = len(vik_host_slots)
    vik["coverage"]["slots_active"] = sum(vik_host_slots.values())

    # Seal-slot hosts, deduped by source item so tier variants count once. Honest
    # disclosure: a host is solver-ACTIVE only when it survives the verification
    # gate (a seal-only host with no base affixes is quarantined by the solver's
    # eligible() before the seal MILP runs) AND its seal_type has a sourced
    # (non-empty) pool. Everything else — an unsourced pool (Fire/Gloom/Mist
    # pending) or a quarantined seal-only host — is disclosed as PENDING, not
    # counted active, so the coverage note never overstates what the solver can craft.
    sourced_seals = set(sl["coverage"]["seal_types_sourced"])
    seal_active, seal_pending = {}, {}
    for v in variants:
        slots = v.get("seal_slots")
        if not slots:
            continue
        active_slots = [s for s in slots if s.get("seal_type") in sourced_seals]
        if active_slots and v.get("verification") == "verified":
            seal_active[v["source_item"]] = len(active_slots)
        else:
            seal_pending[v["source_item"]] = len(slots)
    sl["coverage"]["hosts_active"] = len(seal_active)
    sl["coverage"]["slots_active"] = sum(seal_active.values())
    sl["coverage"]["hosts_pending"] = len(seal_pending)

    # Augment pool coverage: legendary augments by intrinsic color (incl. Lunar/Solar).
    # The R5 wiki cross-check (augments the wiki has that the gear-planner lacks) is a
    # deferred harvest; disclosed as an empty delta with a note until it runs.
    aug_by_color = {}
    for a in aug_pool:
        c = colors_mod.normalize_color(a.get("slot")).get("color")
        if c:
            aug_by_color[c] = aug_by_color.get(c, 0) + 1
    augment_coverage = {
        "legendary_sourced": len(aug_pool),
        "by_color": dict(sorted(aug_by_color.items())),
        "source": "gear-planner crafting.json (intrinsic color); compatibility baked per-augment via the wiki matrix",
        "wiki_crosscheck_delta": [],
        "wiki_crosscheck_note": "wiki completeness cross-check (R5) is a deferred harvest",
    }

    # #262 — stamp `no_drop_source: True` onto the confirmed variants,
    # ONLY-WHEN-SET (the QUARANTINE_FIELD precedent in src/variants.py — never
    # False/null; its 353KB null-stamping lesson). Gated on shard entries so an
    # empty seed is FULLY inert: no per-variant flags AND no coverage metadata
    # block, keeping the built dataset byte-identical to baseline (AE2). The
    # solver never reads the field — flagged items remain candidates (R6).
    _no_drop_meta = {}
    if _no_drop_entries:
        no_drop_source_mod.stamp(variants, _no_drop_entries)
        _no_drop_meta = {"no_drop_source_coverage":
                         no_drop_source_mod.coverage(variants, _no_drop_entries)}

    # #1245: individual U75 item pages explicitly identify Lamannia-only
    # previews. Keep their identities available for saved loadouts.
    preview_shields = {
        "Cataclysmic Buckler": (683721, "Bucklers"),
        "Cataclysmic Large Shield": (683722, "Large shields"),
        "Cataclysmic Small Shield": (683723, "Small shields"),
        "Cataclysmic Tower Shield": (683724, "Tower shields"),
    }
    item_meta = harvest_meta_mod.load()["records"]
    for variant in variants:
        name = variant["variant_id"]
        if name in preview_shields:
            revision, shield_type = preview_shields[name]
            meta = item_meta.get(name, {})
            if (meta.get("revid") != revision or variant.get("ml") != 8
                    or variant.get("type") != shield_type or variant.get("location_quest")):
                raise ValueError(f"{name}: review Lamannia-only source before publication")
            variant["preview_only"] = True

    # Catalog schema version (U1 / KTD5). build_id is computed below over the
    # full assembled dataset so a persisted loadout snapshot can detect a stale
    # catalog. Deterministic for unchanged input — same data rebuilds to the same
    # id — so staleness reflects real drift, not build-run noise.
    schema_version = 1

    # U5 — affix-name registry + alias table for the web priority-picker vocabulary.
    _affix_registry, _affix_aliases = load_affix_vocabulary()
    _provenance = load_source_provenance()

    out = {
        "metadata": {
            "title": "DDO Loadout Optimizer — dataset",
            "schema_version": schema_version,
            "source": _provenance.get("source_url") or _provenance.get("source", ""),
            "seed_generated": _provenance.get("imported", ""),
            "seed_count": len(planner_records),
            "variant_count": len(variants),
            "item_count": len(variants),
            "coverage": cov,
            "color_coverage": colors_mod.color_coverage(variants),
            "set_coverage": set_mod.set_coverage(variants),
            "set_enrichment_coverage": _set_enrichment_coverage,
            "dino_coverage": dino_cov,
            "nc_coverage": nc["coverage"],
            "viktranium_coverage": vik["coverage"],
            "seal_coverage": sl["coverage"],
            "legendary_green_steel_coverage": lgs["coverage"],
            # #766 — Slaver's crafting: pool, hosts per tier, the Set Bonus
            # membership hosts, and the set names its pools name that no def resolves.
            "slavers_coverage": slv["coverage"],
            "essence_crafting_coverage": essence["coverage"],
            "essence_placement_coverage": essence_placements["coverage"],
            "roll_group_coverage": _rolls["coverage"],
            "membership_coverage": membership_mod.coverage(membership_defs),
            "augment_set_coverage": membership_mod.coverage(augment_set_defs),
            "augment_coverage": augment_coverage,
            "compendium_coverage": comp_cov,
            "band_coverage": band_cov,
            "provenance": _provenance,
            "crafting_vocab_coverage": {
                "crafting_slot_registry": len(vocabulary_mod._load(
                    vocabulary_mod.CRAFTING_SLOT_REGISTRY_PATH).get("crafting_slots", [])),
                "augment_registry": len(vocabulary_mod._load(
                    vocabulary_mod.AUGMENT_REGISTRY_PATH).get("augments", [])),
                "references_validated": _crafting_vocab_checked,
            },
            "planner_coverage": planner_stats,
            # U3 (#205) — the single-pick choice-slot fan-out gate. Filled in below,
            # once the dataset is assembled and the gate has walked it. `compared`
            # counts records whose shape was actually inspected; `checked` counts
            # containers reached a verdict on, which alone would overstate coverage
            # because a container declared unreachable contributes zero records.
            "container_registry_coverage": None,
            # #154 / #162 — wiki-harvest coverage, disclosed so a result can say what
            # was and wasn't considered. `unclassified` on the material side is the
            # honest measure of how complete the druidic-oath restriction actually is:
            # those items pass the gate because their metalness is unsourced.
            "speed_split_coverage": {**_speed_coverage, "shard_audit": _speed_audit,
                                     "tooltip_snapshots": _speed_snapshots,
                                     "tooltip_guard_checked": _speed_guard["checked"]},
            # The augment half of the same split, disclosed separately because it
            # reads a different shard on a different join key.
            "speed_augment_coverage": {**_speed_aug_coverage,
                                       "shard_audit": _speed_aug_audit,
                                       "tooltip_snapshots": _speed_aug_snapshots,
                                       "tooltip_guard_checked": _speed_aug_guard["checked"]},
            # The Parrying half (#169). Joins by item NAME, because the wiki page
            # groups its items by version and the name is the key that grouping
            # publishes. `armor_class_corrected` counts the items whose stored
            # magnitude was a flattened Roman rank.
            "parrying_set_bonus_coverage": _parrying_sets,
            "heightened_awareness_set_bonus_coverage": _ha_sets,
            "speed_set_bonus_coverage": _speed_sets,
            # #192 — the Command enchantment's expansion into six Charisma skills
            # and a Hide penalty; `unexpanded` is asserted empty at build time.
            "command_split_coverage": _command_coverage,
            "parrying_split_coverage": {**_parrying_coverage,
                                        "shard_audit": _parrying_audit,
                                        "tooltip_snapshots": _parrying_snapshots,
                                        "tooltip_guard_checked": _parrying_guard["checked"],
                                        "tooltip_guard_compared": _parrying_guard["compared"]},
            # #546 — Parrying's sibling, reported separately per channel. The
            # augment counters are their own entry rather than summed into the
            # item ones: two augments carry this affix and a regression that
            # silently stopped covering them would be invisible in a total.
            "riposte_split_coverage": {**_riposte_coverage,
                                       "augment_channel": _riposte_aug_coverage,
                                       "shard_audit": _riposte_audit,
                                       "tooltip_snapshots": _riposte_snapshots,
                                       "tooltip_guard_checked": _riposte_guard["checked"],
                                       "tooltip_guard_compared": _riposte_guard["compared"]},
            # The Heightened Awareness half (#169). One output stat, no version
            # branch. `compared` counts values actually matched against a parsed
            # tooltip, which `checked` alone would overstate.
            "heightened_awareness_coverage": {
                **_ha_coverage, "shard_audit": _ha_audit,
                "tooltip_snapshots": _ha_snapshots,
                "tooltip_guard_checked": _ha_guard["checked"],
                "tooltip_guard_compared": _ha_guard["compared"]},
            # The compound-absorption family (#249). `expanded` counts compound
            # affixes turned into components; `components` counts the affixes
            # emitted. `excluded` NAMES every quarantined carrier and why — the
            # dataset-level half of R7's disclosure, whose per-result half rides
            # on each variant's own quarantine marker. There is no `uncovered`
            # counter by design: an uncovered carrier is a quarantined one.
            "compound_absorption_coverage": {
                **_absorption_coverage,
                "shard_audit": _absorption_audit,
                "tooltip_snapshots": _absorption_snapshots,
                "tooltip_guard_checked": _absorption_guard["checked"],
                "tooltip_guard_compared": _absorption_guard["compared"]},
            # #191 — the resistance twin, same counter vocabulary and the same
            # no-`uncovered`-counter rule: an uncovered carrier is a quarantined
            # one, named in `excluded`.
            "elemental_resistance_coverage": {
                **_er_coverage,
                "augments": _er_aug_coverage,
                "shard_audit": _er_audit,
                "tooltip_snapshots": _er_snapshots,
                "tooltip_guard_checked": _er_guard["checked"],
                "tooltip_guard_compared": _er_guard["compared"]},
            "material_coverage": {**_material_stamp, **_material_coverage},
            # R18 (#740). `vocabulary_checked` is the guard's own receipt: the number
            # of harvested entries whose race_text was classified. A build where that
            # reads 0 has an inert gate, which is why assert_vocabulary refuses it.
            "race_requirement_coverage": {
                **_race_stamp, **_race_coverage,
                "vocabulary_checked": _race_vocab_checked,
            },
            # The curated metal/non-metal map the druidic-oath gate reads. A
            # material absent from this map is UNKNOWN, and the gate fails open.
            "material_classification": material_mod.classification(_material_class),
            # U7.5 — wiki-validated gap-corrections overlay coverage (sanctioned
            # minimal exception to gear-planner sole-authority).
            "gap_corrections_coverage": _gap_coverage,
            "cannith_tier_coverage": _cannith_coverage,
            # #495 — what the curated location_quest -> pack mapping actually covers,
            # measured against the live population rather than claimed by a date.
            "adventure_pack_coverage": _pack_coverage,
            # What the wiki-link stage reached, and the crafting-system pages the
            # Farming List's crafting steps link to (only titles confirmed to exist).
            "wiki_link_coverage": _wiki_link_coverage,
            "wiki_crafting_urls": wiki_links_mod.crafting_urls(_wiki_links),
            # #285 — what the crafted-predecessor backfill reached.
            "crafting_lineage_coverage": _lineage_coverage,
            "value_corrections_coverage": _value_coverage,
            "value_corrections_coverage_augments": _value_coverage_augments,
            "roman_element_lore_coverage": _roman_lore_coverage,
            "name_corrections_coverage": _name_coverage,
            # #259 — bonus-type corrections, disclosed per channel: the same
            # entry set is offered to items and augments, and an entry is only
            # an error when NO channel carries it.
            "type_corrections_coverage": {
                "items": _type_coverage_items,
                "augments": _type_coverage_augments,
            },
            # #365 — the wiki-sourced Viktranium pool relocations: which
            # misfiled options were moved, and into which pools.
            "viktranium_pool_corrections": {**_vik_pool_coverage,
                                            "checked": _vik_pool_checked},
            # #262 — wiki-confirmed no-drop-source coverage. Present ONLY when
            # the shard has entries; the empty seed emits no block at all (AE2).
            **_no_drop_meta,
            "untyped_rankable_coverage": {
                "candidates": _untyped_checked,
                "allowed": len(_untyped_allow),
                "quarantined": len(_untyped_quarantined),
            },
            # #91 (U1) — the Utility tier's counting vocabulary and its
            # untyped-proc adjudication disclosure. `utility_counting_set` is
            # the authoritative name set a distinct-effect count may count;
            # `utility_untyped_admitted` is its allow-dispositioned untyped
            # half, which the picker adds as PRESENCE targets (suggest +
            # on/off badge) — deliberately NOT rankable_affixes: a
            # declared-credit control on Holy/Vampirism is the documented
            # defect web/dataset.js warns against.
            # #359 — owned-augment mode's disclosure reads these, so the sentence
            # it shows the player is a build-time fact rather than a recount in the
            # view layer (the stamped-universe convention: see [[Triage universe]]).
            "augment_acquirable_count": _acq_coverage["stamped"],
            "augment_total_count": _acq_coverage["augments"],
            "utility_counting_set": _utility_counting,
            "utility_untyped_admitted": sorted(_uproc_allow),
            # #380 — the counted/not-counted split, restated against the
            # population that carries these effects since the 2026-08-18
            # re-encoding typed every weapon proc `Bool`. Derived, never
            # curated; disjoint from utility_counting_set by construction. The
            # app unions it with the untyped allow half above, which stays
            # armed for its own (now 25-name, fully quarantined) population.
            "utility_presence_not_counted": [n for n in utility_procs_mod.presence_not_counted(
                planner_records, _utility_counting, _rankable_list) if n not in placeholder_labels.LABELS],
            "utility_procs_coverage": {
                "candidates": _uproc_checked,
                "allowed": len(_uproc_allow),
                "quarantined": len(_uproc_quarantined),
                # #91 (U3, KTD10) — the counting set's Bool half is restricted
                # to the curated tier-1 list; the names outside it are
                # derivable, not quarantined, so the restriction is disclosed
                # here rather than filed per name.
                "tier1_size": len(utility_procs_mod.UTILITY_TIER1_PRESENCE),
                "full_presence_population": _utility_presence_full,
                "note": ("v1 counts the curated tier-1 presence subset; "
                         "widening happens in measured batches per KTD10 "
                         "(plan 2026-08-15-002)"),
            },
            # #223 — DR qualifier split. `kept_numeric` counts magnitudes now
            # sharing the single unconditional bucket (max, never sum);
            # `demoted_names` lists the conditional enchantments now tracked as
            # presence, disclosed because a player who ranked DR for one of them
            # should be able to see where the number went.
            "dr_qualifier_coverage": _dr_coverage,
            "rankable_affixes": _rankable_list,
            # #211 — the umbrella detector's disclosure: how many names it
            # flagged and how each resolved. The queue itself lives in the
            # adjudication seed; an unresolved candidate never reaches here
            # because the check raises during build.
            "umbrella_detector": _umbrella_report,
            # U1 (#136) — names this build EXPANDS AWAY, mapped to what they become.
            # The picker drops them from suggestions and redirects the player to the
            # replacements, instead of offering a priority no item can satisfy.
            "expanded_away_names": {**umbrella_mod.umbrella_expansion(),
                                    **spell_focus_mod.expanded_away(),
                                    **speed_split_mod.EXPANDED_AWAY,
                                    **parrying_split_mod.EXPANDED_AWAY,
                                    **command_split_mod.EXPANDED_AWAY,
                                    **riposte_split_mod.EXPANDED_AWAY,
                                    **heightened_awareness_mod.EXPANDED_AWAY,
                                    **absorption_split_mod.EXPANDED_AWAY,
                                    **er_split_mod.EXPANDED_AWAY},
            # #381 — names this build RETIRED, mapped to what they became. Same
            # `{name: [stats]}` shape as `expanded_away_names` so the client's
            # substitution logic is familiar, but a DELIBERATELY SEPARATE map:
            # these were never shorthand for anything. Upstream adopted our fold,
            # so the enchantment is unchanged and still scores — it simply arrives
            # under its base-stat name now. The saved-character load path
            # substitutes them; they never re-enter the picker vocabulary, because
            # there is nothing left for a player to newly pick.
            "retired_labels": _retired_legendary,
            # U10 (R13) — the ORIGINATING enchantment name every expansion stamps on
            # the affixes it emits ("Sacred Spell Focus Mastery"), mapped to the stats
            # it becomes. The item surfaces DISPLAY these names, so the picker must be
            # able to rank them; without this the app prints a name its own picker
            # refuses. Distinct from `expanded_away_names` above, which carries only the
            # BARE keys a family declares — the displayed names are bonus-type prefixed.
            #
            # SCANNED from the built variants, never assembled from a family list: a
            # scan includes the next expansion family the moment it stamps its first
            # affix, whereas a list has a registration step somebody will forget. See
            # src/provenance.py.
            "provenance_labels": provenance_mod.label_expansions(variants),
            # U5 — the shared affix-name registry + variant->canonical alias table.
            # The web picker unions every affix source (gear, augments, set bonuses,
            # ALL crafting pools) and canonicalizes each through the alias table, so a
            # selected target matches gear, augments, AND crafting by one canonical name.
            "affix_registry": _affix_registry,
            "affix_aliases": _affix_aliases,
            # U4b-i — stacking-equivalence map {native_type: stacks_as_bucket}.
            # gear-planner's native affix `type` IS the stacking bucket verbatim,
            # EXCEPT these curated pairs (e.g. "Insight Natural" -> "Insight") that do
            # not stack independently in-game and must share ONE bucket. The web layer
            # (dataset.js -> model.js/solver.js) canonicalizes the bucket KEY through
            # this map; the affix keeps its native type for display.
            "stacking_equivalence": vocabulary_mod.load_stacking_equivalence(),
            # U1 (#290/#291) — cross-add map {target_stat: [source_stats]}: stats
            # whose bucket totals flat-ADD into the target's total ACROSS buckets
            # (wiki fully-stacking universal sources — USP and the two universal
            # lores). The OPPOSITE contract from spell_focus's expansion table
            # (same-type max-bucketing reproduces don't-stack); src/cross_add.py
            # guards that no name is ever in both. Lore targets are bounded to
            # the built vocabulary. Emission plumbing only — solver crediting
            # reads this in a later unit (dataset.js installs it via setCrossAdd).
            "cross_add": cross_add_mod.cross_add_map(_affix_registry),
            "pipeline_stage": "M4-compendium-roster",
        },
        "items": variants,
        "dino_inserts": dino_inserts,
        "dino_sets": dino_sets,
        "nearly_complete": nc["records"],
        # Per-item Nearly Complete pools (Nearly Finished / Almost There), keyed by
        # host name — a DISTINCT mechanism from the category path above (never
        # conflated). SOLVER-WIRED since #371: a host carrying `nc_per_item_slots`
        # crafts one option from ITS OWN entry here, per declared pool.
        "nearly_complete_per_item": nc.get("per_item", {}),
        # #765 — the flat per-host option census. The grouped form lives on each
        # variant as `roll_groups` (the solver needs the group boundary); this is
        # what the coverage and container gates read, and it lets the roll pool be
        # emptied independently of `items` the way every other pool can be.
        "roll_groups_per_item": _rolls["per_item"],
        "viktranium": vik["records"],
        "seal": sl["records"],
        "legendary_green_steel": lgs["records"],
        "slavers": slv["records"],
        "essence_crafting": essence["records"],
        "essence_placements": {k: v for k, v in essence_placements.items()
                               if k != "coverage"},
        "membership_set_defs": membership_defs,
        # U2 — the 21 Augment-Set defs (3-piece Set Bonuses), same shape as
        # membership_set_defs. A later solver unit reads these together with each
        # verified "Set Augment: X" variant's `set` marker.
        "augment_set_defs": augment_set_defs,
        "compendium": comp_records,
    }

    # #270 — the crafted-option identity handle. Stamped over the ASSEMBLED
    # dataset for the same reason the gates below are: it must see every pool
    # that actually shipped, not the ones this function remembered to name. The
    # key is stamped HERE so the browser never synthesises one — the same rule
    # `block_identity` follows.
    #
    # The report is published rather than merely asserted because collapsing two
    # options onto one key is a DATA event: an upstream refresh that renames an
    # option so it collides with a sibling would otherwise show up only as a
    # failing test, with no number saying how much of the pool it touched.
    _craft_cov = craft_identity_mod.stamp(out)
    if _craft_cov["stamped"] != _craft_cov["distinct"]:
        raise SystemExit(
            "craft identity: {stamped} option rows produced only {distinct} distinct "
            "keys. A shared key means blocking one option silently blocks another; "
            "widen the discriminator in src/craft_identity.py POOL_KEY rather than "
            "letting the collision ship.".format(**_craft_cov))
    out["metadata"]["craft_identity_coverage"] = _craft_cov

    # U3 (#205) — the fan-out gate, run over the ASSEMBLED dataset so it discovers
    # its own containers. Every top-level key must be either a declared single-pick
    # container or a declared non-container carrying the reason it is not one, so a
    # pool added without an audit fails rather than shipping unjudged. Runs after
    # every expansion pass, so a record-level provenance key is direct evidence an
    # expander crossed an option boundary, and a container declaring a pass that
    # left no stamp at all is evidence the pass was reverted to a no-op.
    out["metadata"]["container_registry_coverage"] = container_registry_mod.check(
        out, _container_source_options)

    # U1 — the unserved-crafting-slot gate. Runs over the ASSEMBLED dataset for
    # the same reason the fan-out gate above does, plus one of its own: it reads
    # each pool's DERIVED keying (`fits_slots`, `dino_type`, `seal_type`,
    # `category`), none of which exists in gearplanner_crafting.json. A declared
    # slot label no pool can fill is an inert slot — visible in the compendium,
    # uncraftable by the solver — and 25 such labels are allowlisted as known
    # gaps. A NEW one fails the build, and so does an allowlist entry the data no
    # longer justifies. Stamped as metadata (`labels_validated` is the validated
    # universe, not the walked one) so nobody hand-recounts a different predicate.
    # #832 — stamped beside the other gates rather than inside the placement
    # table, which publishes a filtered subset that drops `coverage`.
    # #835 — the no-bonus-type roster, re-derived over the SAME population
    # `web/dataset.js` uses to decide `untypedOnly`: the item roster AND every
    # crafting pool. Run here rather than beside the placement build because that
    # is the first point all the pools exist.
    #
    # The first version of this call walked `variants` only and read `a["name"]`
    # / `a["type"]`, which pipeline affixes spell `stat` / `bonus_type` — so it
    # collected nothing and could not fail. It vouched for `Tendon Slice` being
    # untyped while Slaver's crafting carried it at Enhancement, twice.
    # #835 — a unit that claims a number over a value that is not one.
    out["metadata"]["essence_unit_magnitude"] = (
        essence_placements_mod.assert_unit_matches_the_magnitude(
            [r for menus in out["essence_placements"]["groups"].values()
             for rows in menus.values() if isinstance(rows, list)
             for r in rows]))
    out["metadata"]["essence_no_bonus_type"] = (
        essence_placements_mod.assert_no_bonus_type_still_holds(
            [r for menus in out["essence_placements"]["groups"].values()
             for rows in menus.values() if isinstance(rows, list)
             for r in rows],
            _every_carrier_affix(out)))
    out["metadata"]["crafting_slot_coverage"] = crafting_coverage_mod.check(out)

    # #823 — the Nearly Complete tier boundary. The solver reads a host's tier as
    # `nc_tier || (ml >= 35 ? legendary : heroic)`, which is a CLAIM that the host
    # roster is the documented two-point population (Heroic ML11 / Legendary
    # ML35). The sibling Viktranium channel made the identical assumption and was
    # wrong — its legendary hosts are ML34, so gating on ML>=35 mis-tiered every
    # one heroic and made the whole legendary pool unreachable. Both sides are
    # readable here, so this asserts rather than trusts: nothing stranded between
    # the poles, the `Legendary` name marker agreeing with the ML-derived tier,
    # and `nc_tier` still unpopulated so the dead branch cannot quietly wake up.
    # Runs over the ASSEMBLED items because host activation happens in enrichment.
    out["metadata"]["nearly_complete_tier_boundary"] = (
        nc_mod.assert_tier_boundary_is_real(out["items"]))

    # #547 — the `[Crafted]` twin identity. One game item the catalog carries as
    # two records (as it drops, and after its Essence Crafting slots are used),
    # which let a block on one silently deliver the other. Derived and ASSERTED
    # here rather than matched on the name suffix in the solver: a bare string
    # test would keep passing after the relationship it assumes stops holding.
    #
    # Runs AFTER `crafting_slot_coverage` because it reads that module's
    # definition of an unserved label — the folding is only correct while the
    # crafted state's extra slots are inert. Nothing is suppressed; only the
    # identity a player means when they block one of these is published.
    _twins = crafted_twins_mod.derive(out["items"], crafting_coverage_mod.UNSERVED_ALLOWLIST)
    if _twins["problems"]:
        raise SystemExit(
            "crafted-twin identity failed (#547) — a pair stopped being one item:\n  "
            + "\n  ".join(_twins["problems"]))
    # #879 — the `[Upgraded]` twins join the same identity, so a block on either
    # name blocks the item and the ring-exclusivity ruling below reaches both.
    # Only pairs whose two records both shipped are folded in.
    _shipped = {it.get("source_item") for it in out["items"]}
    _crafted_identity = dict(_twins["identity"])
    _upgraded_identity = {n: b for n, b in _upgraded["identity"].items()
                          if n in _shipped and b in _shipped}
    _twins["identity"].update(_upgraded_identity)
    # #566 — which rings may be worn twice, stamped per item. A ring is
    # duplicable unless the wiki records it as Exclusive or a Minor Artifact;
    # both are maintained categories, so this is a read, not an inference.
    # Replaces #442's allowlist, which asked whether any page STATED that two
    # copies work and found only two that did — the absence was structural, not
    # a gap. See docs/wiki-evidence/ring-exclusivity.md.
    #
    # Fail-closed survives the flip: a ring absent from the shard is refused.
    # Coverage is total today, so that refusal fires on nothing — and `check`
    # fails the build if it ever stops being total, rather than letting a new
    # ring inherit a default.
    #
    # Runs on `out["items"]`, after every pass that could change a ring's slot or
    # set membership, so the validation below judges the records that actually
    # ship rather than an earlier draft of them.
    _ring_excl_shard = ring_exclusivity_mod.load(RING_EXCLUSIVITY_SHARD_PATH)
    # #442's two rings were confirmed from unrelated evidence (verbatim wiki
    # `tips`), so requiring the blocklist to reproduce them turns the harvest's
    # predictive test into a standing build assertion.
    _ring_excl_corrob = ring_exclusivity_mod.load_corroboration(
        DUPLICABLE_RINGS_CORROBORATION_PATH)
    from urllib.parse import unquote
    ring_identities = dict(_twins["identity"])
    for row in cove_tiers:
        if row["slot"] == "Ring":
            ring_identities[row["name"]] = unquote(row["url"].removeprefix("/page/Item:")).replace("_", " ")
    _ring_excl_check = ring_exclusivity_mod.check(
        _ring_excl_shard, out["items"], corroboration=_ring_excl_corrob,
        identity=ring_identities)
    if _ring_excl_check["problems"]:
        raise SystemExit(
            "ring-exclusivity shard failed (#566) — the harvest no longer describes "
            "the catalog:\n  " + "\n  ".join(_ring_excl_check["problems"]))
    _ring_excl_cov = ring_exclusivity_mod.apply(
        out["items"], _ring_excl_shard, identity=ring_identities)
    out["metadata"]["duplicable_ring_coverage"] = {**_ring_excl_cov, **_ring_excl_check}

    # #902 — the same rule for one-handed weapons: two copies, one per hand, unless
    # the wiki records the weapon as Exclusive or a Minor Artifact. Stamps
    # `duplicable_weapon`; the solver mints the off-hand second copy from it.
    _weap_excl_shard = weapon_exclusivity_mod.load()
    _weap_excl_check = weapon_exclusivity_mod.check(_weap_excl_shard, out["items"])
    if _weap_excl_check["problems"]:
        raise SystemExit(
            "weapon-exclusivity shard failed (#902) — the harvest no longer describes "
            "the catalog:\n  " + "\n  ".join(_weap_excl_check["problems"]))
    weapon_exclusivity_mod.apply(out["items"], _weap_excl_shard)
    _weap_excl_check.pop("problems")
    out["metadata"]["duplicable_weapon_coverage"] = _weap_excl_check

    # #915 — the same rule for the dual-slot items: a second copy may fill the
    # other slot unless the wiki records the item as Exclusive or a Minor Artifact.
    # Stamps `duplicable_worn`; the solver mints that second copy from it.
    _dual_shard = dual_slot_mod.load()
    _dual_check = dual_slot_mod.check(_dual_shard, out["items"])
    if _dual_check["problems"]:
        raise SystemExit(
            "dual-slot exclusivity shard failed (#915) — the read no longer describes "
            "the catalog:\n  " + "\n  ".join(_dual_check["problems"]))
    dual_slot_mod.apply(out["items"], _dual_shard)
    _dual_check.pop("problems")
    out["metadata"]["dual_slot_coverage"] = _dual_check

    # #199 — intrinsic caps, emitted as {stat: cap}. Exclude-until-verified: only
    # the `caps` list ships; a stat in `refused` deliberately gets NO cap, so a
    # missing key means "the wiki states no ceiling", never "nobody looked".
    _caps_shard = json.load(open(INTRINSIC_STAT_CAPS_PATH, encoding="utf-8"))
    _intrinsic_caps = {}
    for _entry in _caps_shard.get("caps") or []:
        _stat, _cap = _entry.get("stat"), _entry.get("cap")
        if not _stat or not isinstance(_cap, (int, float)):
            raise ValueError(
                f"intrinsic_stat_caps.json: entry {_entry!r} has no usable stat/cap. "
                "Every entry must carry both, plus the verbatim wiki quote that states it.")
        if not _entry.get("quote") or not _entry.get("wiki_url"):
            raise ValueError(
                f"intrinsic_stat_caps.json: {_stat} carries no quote/wiki_url. A cap that "
                "traces to nothing silently truncates a real stat — see the evidence_rule.")
        _intrinsic_caps[_stat] = _cap
    out["metadata"]["intrinsic_stat_caps"] = _intrinsic_caps
    out["metadata"]["intrinsic_stat_caps_refused"] = sorted(
        r["stat"] for r in (_caps_shard.get("refused") or []) if r.get("stat"))
    # #888 — soft caps, emitted as {stat: {at, rate}}: past `at` the stat keeps
    # counting at `rate`. Same evidence rule as a cap, plus the shape check a
    # rate needs (0 < rate < 1; 1 would be no soft cap, 0 a hard one). A stat
    # may not be both: a hard cap would make the soft threshold unreachable or
    # meaningless, and that is a ruling, not something to resolve by precedence.
    _soft_caps = {}
    for _entry in _caps_shard.get("soft_caps") or []:
        _stat, _at, _rate = _entry.get("stat"), _entry.get("at"), _entry.get("rate")
        if (not _stat or not isinstance(_at, (int, float)) or not isinstance(_rate, (int, float))
                or not 0 < _rate < 1):
            raise ValueError(
                f"intrinsic_stat_caps.json: soft cap {_entry!r} needs a stat, a numeric "
                "`at`, and a `rate` strictly between 0 and 1.")
        if not _entry.get("quote") or not _entry.get("wiki_url"):
            raise ValueError(
                f"intrinsic_stat_caps.json: soft cap {_stat} carries no quote/wiki_url — "
                "see the evidence_rule.")
        if _stat in _intrinsic_caps:
            raise ValueError(
                f"intrinsic_stat_caps.json: {_stat} is both capped and soft-capped. Rule "
                "which one the wiki states; precedence would hide the contradiction.")
        _soft_caps[_stat] = {"at": _at, "rate": _rate}
    out["metadata"]["intrinsic_soft_caps"] = _soft_caps

    # #683 — what the player-facing disclosure needs, and nothing the solver can
    # read: the family, the per-spelling distinct-set counts the sentence quotes,
    # and the issue. The stacking axis is deliberately absent — it is unsettled,
    # so there is no number here for anything to consume by accident.
    # #694 — what the set_parser seam dropped as target-conditional, so the gap
    # is disclosed in the artifact rather than silent.
    out["metadata"]["target_conditional_set_coverage"] = _target_conditional_set_coverage
    # #713 — what the tooltip harvest covered and how each candidate was ruled,
    # and the `disclose` rulings the web layer installs (model.js
    # setConditionalDisclosures via dataset.js).
    out["metadata"]["affix_tooltip_coverage"] = _affix_tooltip_coverage
    out["metadata"]["affix_type_cross_check"] = _affix_type_cross_check
    out["metadata"]["conditional_disclosures"] = _conditional_disclosures
    # #850 — tier-rename families: a counted presence effect that changes NAME
    # when an item family upgrades (`Ethereal` at ML 8, `Ghostly` at ML 30 on
    # the same augment). Swept over the built variants against the counting set
    # the Utility tier reads, and adjudicated in tier_rename_adjudications.json:
    # `joined` (both names mint one stat, nothing to disclose), `distinct` or
    # `pending-wiki` (the result names the sibling to a player who ranked either
    # name). `check` raises on an unruled transition, a stale ruling, a `joined`
    # ruling with no stat, an unjoined one with no sentence, and on a sweep that
    # finds nothing over a populated catalog. The 2026-09-10 triage note ran this
    # once by hand and found the population; this is that sweep as a guard.
    # Swept over `out["items"]` at the end of the build, and the sweep reads BOTH
    # affix shapes: in memory an affix is `{stat, bonus_type: "boolean"}` until
    # `_native_affix` writes `{name, type: "Bool"}` at rest. A sweep keyed on the
    # native shape alone saw every worn family as carrying nothing here while
    # tests/test_tier_rename.py, reading items.json, saw all 45 — and two builds
    # produced two different "stale" lists. `tier_rename._name_type` is the seam.
    out["metadata"]["tier_rename_families"] = tier_rename_mod.check(
        tier_rename_mod.sweep(out["items"], out["metadata"]["utility_counting_set"]),
        tier_rename_mod.load_adjudications(), len(out["items"]))
    out["metadata"]["split_mechanic_disclosures"] = split_mechanics_mod.stamp(
        _split_mechanics, _split_measured)

    out["metadata"]["crafted_twin_identity"] = _crafted_identity
    # #879 — published apart from the `[Crafted]` map so each key says what it is;
    # web/dataset.js reads both into the one `block_identity` field.
    out["metadata"]["upgraded_twin_identity"] = _upgraded_identity
    out["metadata"]["crafted_twin_coverage"] = {
        "inspected": _twins["inspected"], "pairs": len(_twins["pairs"]),
        "capacity_divergent": len(_twins["capacity_divergent"])}
    # Pairs that are ONE ITEM for blocking but TWO CANDIDATES for solving, because
    # the crafted state's Essence menus are now served (#193). Surfaced rather than
    # absorbed: this is the property #547 originally asserted could not happen, and
    # a reader deserves to see which pairs it stopped holding for.
    out["metadata"]["crafted_twin_identity_divergent"] = _twins["capacity_divergent"]
    out["metadata"]["upgraded_item_coverage"] = _upgraded["coverage"]
    out["metadata"]["wiki_supplement_coverage"] = _supplement["coverage"]

    # Include every emitted carrier channel as well: a newly named craft or set
    # compound must not evade the source census just because it is not worn.
    out["metadata"]["compound_spell_evidence"] = compound_spell_evidence_mod.check_compound_evidence(
        _compound_source_names + [name for name, _ in _every_carrier_affix(out)])

    # Two independently rolled Rings can activate a tier without an ordinary host.
    # Reference the final parsed definitions without granting a passive membership.
    for host in (v for v in variants if v.get("set_drop_roll_source")):
        names = set(host["joker_set_groups"][0])
        tiers = {(t["set"], t["pieces_required"]): t for v in variants
                 for t in v.get("parsed_set_bonuses", []) if t["set"] in names}
        thresholds = range(2, 8) if host["variant_id"] == "Sphere of Souls" else (2,)
        if tiers.keys() != {(name, count) for name in names for count in thresholds}:
            raise ValueError(f"Incomplete drop roll tiers for {host['variant_id']}")
        host["drop_roll_tiers"] = [tiers[key] for key in sorted(tiers)]

    from src.fiddle_artifact import check_exported_claims, check_list_members, load_evidence
    with open(os.path.join(COMPENDIUM_DIR, "wiki_item_meta.json"), encoding="utf-8") as fh:
        artifact_records = json.load(fh)["records"]
    check_exported_claims(out["items"], artifact_records, load_evidence())
    import csv
    with open(os.path.join(COMPENDIUM_DIR, "minor_artifact_capacity.csv"), newline="", encoding="utf-8") as fh:
        check_list_members(out["items"], artifact_records, csv.DictReader(fh))

    # Apply the reviewed charged absorption labels after acquisition variants are expanded.
    from src.charged_absorption import correct_exports
    correct_exports(out["items"], GEARPLANNER_ITEMS_PATH, artifact_records, _wiki_affixes["records"])
    from src import source_dispositions
    source_dispositions.annotate(out["items"], GEARPLANNER_ITEMS_PATH, artifact_records)

    # build_id hashes the full assembled dataset (everything except metadata) so
    # drift in sets, augments, or crafting inputs — not just base variants —
    # marks a saved snapshot stale.
    out["metadata"]["build_id"] = hashlib.sha256(
        json.dumps({k: v for k, v in out.items() if k != "metadata"},
                   sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]
    return out


def _native_affix(a: dict) -> dict:
    """Emit one variant affix in gear-planner's NATIVE shape (U3).

    The in-memory pipeline carries legacy `{stat, bonus_type, value:int, unit,
    raw, eligible}`; at rest each affix becomes `{name, type, value}` where
    `value` is the native STRING ("10", "9%", "-5") — a trailing "%" when the
    unit is pct. NO numeric value / unit / raw is persisted; the load-time
    normalizer (web/dataset.js) re-derives those by parsing the string. The
    per-affix `eligible` flag is carried through verbatim so eligibility
    semantics (verify) are unchanged."""
    val = a.get("value")
    native_value = f"{val}%" if a.get("unit") == "pct" else str(val)
    out = {"name": a.get("stat"), "type": a.get("bonus_type"), "value": native_value}
    if "eligible" in a:
        out["eligible"] = a["eligible"]
    # R12 — an EXPANDED affix carries the enchantment name the player actually
    # sees on the item ("Sacred Spell Focus Mastery", "Profane Well Rounded",
    # "Parrying"). Carried at rest because the proof panel and every share export
    # must display it; without this the field dies here and the receipts name a
    # stat no item bears. This is the LATER of two carry points — the earlier one
    # is `src/variants.py:_native_parsed`, which the shard splits reach first.
    # The key check is generic on purpose: every expansion family stamps it.
    if spell_focus_mod.PROVENANCE_KEY in a:
        out[spell_focus_mod.PROVENANCE_KEY] = a[spell_focus_mod.PROVENANCE_KEY]
    if "stack_group" in a:
        out["stack_group"] = a["stack_group"]
    if "origin_stat" in a:
        out["origin_stat"] = a["origin_stat"]
    if a.get("legacy_clicky"):
        for key in ("charges", "recharge_per_day", "activation", "legacy_clicky"):
            out[key] = a[key]
    return out


def _serialize_item(it: dict) -> dict:
    """A shallow copy of a variant with its `affixes` converted to native shape.
    Only `items[]` variant affixes go native (uniform across all sources); the
    other pools (dino_inserts, membership set defs, legendary_green_steel, …) keep their
    legacy structured shape and their own consumers, so they are untouched."""
    affixes = [_native_affix(a) for a in (it.get("affixes") or [])]
    if it.get("variant_id") in wiki_armor_effects.REFLECTING_SHIELDS:
        passive, = [a for a in affixes if a["name"] == "Absorb Petrification"]
        passive.update(charges=5, recharge_per_day=5)
        if it["variant_id"] == "Legendary Shield of Reflecting":
            # Preserve its former saved priority without changing the heroic shield.
            passive.update(activation="passive", legacy_clicky=True)
        return {**it, "affixes": affixes, "effect_note": "Absorbs most petrification spells targeting the wielder."}
    if it.get("variant_id") == "Palisade, the Ward of Karliath":
        passive, = [a for a in affixes if a["name"] == "Curse Absorption"]
        passive.update(charges=10, recharge_per_day=10)
        return {**it, "affixes": affixes, "effect_note": "Curse Absorption absorbs curses targeting the wearer."}
    if it.get("variant_id") in harvest_affixes_mod.PHIARLAN_SHIELDS:
        for affix in affixes:
            if affix["name"] == harvest_affixes_mod.ABSORB_ENCHANTMENTS:
                affix.update(charges=5, recharge_per_day=5)
    if it.get("acquisition_origin") and it["variant_id"].startswith("Jeweled Cloak (level 12)"):
        for affix in affixes:
            if affix["name"] in ("Spell Absorption", "Spell Absorption clicky"):
                affix.update(charges=5, recharge_per_day=5)
    if it.get("variant_id") in ("Divinity, the Morninglord's Goal", "Sanctity, the Morninglord's Keep"):
        requirement = "Paladin" if it["variant_id"].startswith("Divinity,") else "20 Paladin levels"
        return {**it, "affixes": affixes, "effect_note":
                f"Coruscating 6 requires {requirement}. Metalline requires 20 Paladin levels."}
    if it.get("variant_id") == "Epic Golden Guile":
        return {**it, "affixes": affixes, "effect_note":
                "Improved Deception: 10% chance on hit to make the target temporarily vulnerable to sneak attacks."}
    return {**it, "affixes": affixes}


def write(dataset: dict, path: str = OUT_PATH) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # Serialize items with native affixes WITHOUT mutating the in-memory build
    # output (python tests inspect build()'s legacy-shaped dict directly).
    serialized = {**dataset,
                  "items": [_serialize_item(it) for it in dataset["items"]]}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(serialized, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def _every_carrier_triple(out):
    """`(stat, bonus_type, value)` over EXACTLY the population `web/dataset.js`'s
    `_craftingAffixTriples` walks — the item roster, then `seal`,
    `nearly_complete_per_item`, the five atomic pools, and the two set-def
    families' tier affixes. NOT `essence_crafting`: the app never reads the
    solver's own essence pool when it decides what is a flag and what has a
    magnitude, and a walk that does answers differently from the bench that
    renders the answer.

    This is the one walk, kept for the #835 guard. It does NOT reproduce the
    app's presence/magnitude classification exactly — a #838 attempt to do so
    gave 33 placements where the app reports 196, and the difference was not
    run down — which is why #838 decides in the bench, with the app's own
    predicate, rather than here.

    Item affixes are read in EITHER shape via `tier_rename._name_type`: the
    build calls this on the in-memory pipeline's `{stat, bonus_type}`, and
    `_native_affix` only renames them to `{name, type}` at write time. Read with
    the native keys alone, every one of the roster's ~44,800 affixes yielded
    `(None, None)` at build time — the guard covered the crafting pools only,
    while its test (reading the written items.json) saw the roster and passed.
    """
    for it in out.get("items") or []:
        for a in it.get("affixes") or []:
            name, t = tier_rename_mod._name_type(a)
            yield (name or None, t, a.get("value"))
    for o in out.get("seal") or []:
        yield (o.get("stat"), o.get("bonus_type"), o.get("value"))
    for arr in (out.get("nearly_complete_per_item") or {}).values():
        for o in arr or []:
            yield (o.get("stat"), o.get("bonus_type"), o.get("value"))
    for key in ("viktranium", "dino_inserts", "nearly_complete",
                "legendary_green_steel", "slavers"):
        for o in out.get(key) or []:
            if not isinstance(o, dict):
                continue
            affs = o.get("affixes") if o.get("affixes") else ([o] if o.get("stat") else [])
            for a in affs:
                yield (a.get("stat"), a.get("bonus_type"), a.get("value"))
    for key in ("membership_set_defs", "augment_set_defs"):
        for d in (out.get(key) or {}).values():
            for tier in (d.get("tiers") or []):
                for a in tier.get("affixes") or []:
                    yield (a.get("stat"), a.get("bonus_type"), a.get("value"))


def _every_carrier_affix(out):
    """The `(stat, bonus_type)` view of the one walk above (#835's guard reads it)."""
    for n, t, _ in _every_carrier_triple(out):
        yield (n, t)


def main() -> None:
    dataset = build()
    write(dataset)
    print(
        f"Wrote {OUT_PATH}: {dataset['metadata']['item_count']} items "
        f"(gear-planner roster {dataset['metadata']['seed_count']})."
    )


if __name__ == "__main__":
    main()
