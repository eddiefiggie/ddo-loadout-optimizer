"""#837 — the Essence Crafting recipe table, from `veteran-software/yourddo`.

Adopted 2026-09-20 as the SOURCE OF TRUTH for Essence Crafting, by owner
decision. It replaces the ddowiki `table 1b` / `table 3b` harvest, which carried
523 placements against this table's ~1,330 — about 40% of the crafting system,
with the shortfall concentrated in the slots players craft on most (`Rings`
Prefix 12 against 77; `Bracers` Prefix 2 against 31).

**Why the wiki harvest could not close it, and it is not diligence.** The recipe
name is not the enchantment name. Recipe `False Life` grants the enchantment
`Hit Points (Enhancement)`; `Accuracy` grants `Attack (Competence)`; `Vertigo`
grants `Trip DC (Enhancement)`. Our bonus-type harvest keyed on the RECIPE name
and went looking for it on a page describing something else, which is why 21
effects came back "the wiki does not state a type" across three sweeps (#817,
#819, #820, #832). This table types the enchantment, because it is keyed by it.

**The shape, which is the part that matters.** A recipe occupies ONE menu slot
and may grant SEVERAL enchantments — `Sheltering` grants Magical and Physical
Sheltering together. That is the same one-slot-many-effects structure
`essence_combined` already models for combined prefixes, and it is why this is a
schema change rather than a data top-up: the previous model flattened recipe and
enchantment into a single `effect` key, which cannot express it.

**Trust, and its limits.** 82 of the 87 magnitudes this table shares with our
independent ddowiki harvest agree exactly at ML30 — two sources built from
different material landing on the same numbers. The five that differ are
documented in `raw/YOURDDO_SOURCE.json`; three are a dice-count loss where OUR
value is richer, and two are a sign (`Diversion` is threat REDUCTION, which we
read unsigned). Where the two disagree this module prefers the wiki, and says so
per record, because a source of truth that silently overwrites a better number
is not an improvement.
"""
from __future__ import annotations

import csv
import json
import os
import re

from src import essence_combined, spell_focus

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Named `..._recipes` and not `..._crafting`. The latter spelling would contain,
# as a substring, the filename of the WIKI shard —
# `tests/test_essence_crafting_shard.py` greps every file for that name to
# enforce that exactly three modules read it, and this one reads no part of it.
# A substring collision is not a reason to loosen a guard, and `recipes` is the
# more accurate word regardless: a recipe table is what this is.
RAW = os.path.join(ROOT, "data", "seed", "compendium", "raw",
                   "yourddo_essence_recipes.json")
SOURCE = os.path.join(ROOT, "data", "seed", "compendium", "raw",
                      "YOURDDO_SOURCE.json")
STAT_JOIN = os.path.join(ROOT, "data", "seed", "compendium",
                         "essence_stat_join.json")

#: Their menu keys -> ours.
MENUS = {"prefix": "Prefix", "suffix": "Suffix", "extra": "Extra"}

#: Their slot vocabulary -> our 16 placement groups.
#:
#: EXPLICIT, and total by guard. Their table mixes two vocabularies — an
#: anatomical one (`Neck`, `Wrists`, `Eyes`) and an item one (`Necklace`,
#: `Bracers`, `Goggles`) — for the same 14 slots, so no rule derives this.
#:
#: `Fingers` and `Hand` appear exactly once each, in lists whose every other
#: entry is an ordinary slot (`Hide` prefix: Fingers, Cloak, Trinket, Runearm;
#: `Deadly` suffix: Hand, Eyes, Weapon, Trinket). They are singular slips of
#: `Rings` and `Hands`, mapped deliberately and recorded here rather than
#: silently folded.
#:
#: `Weapon` is undifferentiated on their side, so it serves BOTH weapon groups —
#: the same reading `essence_combined.GROUP_OF_SLOT` already takes, and for the
#: same reason: the source is not silent about the split, it is general.
SLOT_GROUPS = {
    "Armor": ["Armors"],
    "Waist": ["Belts"],          "Belt": ["Belts"],
    "Feet": ["Boots"],           "Boots": ["Boots"],
    "Wrists": ["Bracers"],       "Bracers": ["Bracers"],
    "Cloak": ["Cloaks"],
    "Hands": ["Gloves"],         "Gloves": ["Gloves"],   "Hand": ["Gloves"],
    "Eyes": ["Goggles"],         "Goggles": ["Goggles"],
    "Head": ["Headgear"],        "Headgear": ["Headgear"],
    "Neck": ["Necklaces"],       "Necklace": ["Necklaces"],
    "Orb": ["Orbs"],
    "Rings": ["Rings"],          "Ring": ["Rings"],      "Fingers": ["Rings"],
    "Runearm": ["Rune Arms"],
    "Shield": ["Shields"],
    "Trinket": ["Trinkets"],
    "Weapon": ["Melee weapons", "Ranged weapons"],
}

#: A magnitude they store as a fraction is a PERCENTAGE. 452 enchantments carry
#: integers, 86 carry fractions below 1 (`Dodge` 0.27), and 2 carry fractions
#: above it (`Fortification` 1.46 — 146%, which our independent wiki harvest
#: also reads as 146). So the test is "is it a float", not "is it below 1".
PCT_SCALE = 100

#: The wiki's Insight floor, carried over from `essence_placements`. Upstream
#: does not encode it: it stores each recipe's own minimum, and the Insight rule
#: is a separate statement about the EFFECT.
INSIGHT_BONUS_TYPE = "Insight"
INSIGHT_MIN_ML = 10

_DICE = re.compile(r"^\s*\d+\s*d\s*\d+\s*$", re.I)


class EssenceSourceError(RuntimeError):
    pass


def load(path: str = RAW) -> list:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def provenance(path: str = SOURCE) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def assert_slot_vocabulary_is_total(recipes) -> dict:
    """Every slot name the table uses maps to a group we publish.

    A slot we do not know serves its recipes to NOBODY, which reads in the bench
    as the game offering less than it does — and it is silent, because an
    unmapped name simply produces no rows. That is exactly the failure this
    adoption exists to fix, so it is the first thing asserted.

    Refuses to pass over an empty table.
    """
    if not recipes:
        raise EssenceSourceError(
            "no recipes — this guard would pass vacuously on a table that "
            "failed to load")
    seen = {s for r in recipes for m in MENUS for s in (r.get(m) or [])}
    if not seen:
        raise EssenceSourceError(
            "no slot names in any recipe — the menu keys changed shape")
    unknown = sorted(seen - set(SLOT_GROUPS))
    if unknown:
        raise EssenceSourceError(
            f"slot name(s) the join does not know: {unknown}. Their recipes "
            "would be served to nobody, which is invisible — the bench would "
            "simply offer less and say nothing.")
    unused = sorted(set(SLOT_GROUPS) - seen)
    return {"slot_names": len(seen), "unused_mappings": unused}


def magnitude(value):
    """`(number, unit)` for one modifier value, or `(None, None)`.

    An int is flat. A float is a percentage, scaled by 100 and rounded — their
    `0.27` is 27%, their `1.46` is 146%, and our independent harvest reads
    Fortification at 146 too.
    """
    if isinstance(value, bool) or value is None:
        return None, None
    if isinstance(value, int):
        return value, "flat"
    if isinstance(value, float):
        return round(value * PCT_SCALE), "pct"
    return None, None


def curve_of(enchantment) -> tuple:
    """`(values_by_ml, unit, min_ml)` — a 36-slot curve indexed by ML-1.

    Their `modifiers` list carries only the levels the recipe is valid at: 36
    entries for an ML1 recipe, 17 for an ML20 one. Levels outside that range are
    `None` rather than zero, because "not craftable here" and "craftable for
    nothing" are different facts and the bench renders them differently.
    """
    mods = enchantment.get("modifiers") or []
    if not mods:
        return None, None, None
    by_level, units = {}, set()
    for m in mods:
        lvl = m.get("level")
        val, unit = magnitude(m.get("value"))
        if not isinstance(lvl, int) or val is None:
            continue
        by_level[lvl] = val
        units.add(unit)
    if not by_level:
        return None, None, None
    if len(units) > 1:
        # A curve that is flat at one level and percent at another cannot be put
        # in one bucket. Refused rather than resolved by majority, exactly as
        # `essence_placements` refuses a stat the catalog spells both ways.
        return None, None, None
    return ([by_level.get(lvl) for lvl in range(1, 37)],
            next(iter(units)), min(by_level))


#: The five records where this table and our independent ddowiki harvest give
#: different numbers at ML30, with a ruling each (#837).
#:
#: "Prefer the wiki" was the first instinct and it is too blunt: on three of the
#: five OUR value is richer, on two THEIRS is. So each is ruled, and the ruling
#: is asserted rather than described — `assert_disagreements_are_still_five`
#: re-derives the set on every build, so a sixth cannot arrive unnoticed.
DISAGREEMENTS = {
    # They store the die COUNT and drop the die size: 6 where the wiki
    # publishes 6d6. Ours is strictly more information, so ours wins and the
    # dice unit (#835) stays.
    "Bashing": "wiki-dice",
    "Shield Spikes": "wiki-dice",
    "Vampirism": "wiki-dice",
    # They store threat reduction NEGATIVE (-21) where our harvest read the
    # magnitude unsigned (21). Diversion reduces threat; the sign is a fact
    # about the effect and we were dropping it. Theirs wins.
    "Diversion": "theirs-signed",
    "Insightful Diversion": "theirs-signed",
}

#: Recipes whose magnitude this module takes from the wiki rather than the
#: source of truth. Derived from DISAGREEMENTS so the two cannot drift.
WIKI_MAGNITUDE = {k for k, v in DISAGREEMENTS.items() if v == "wiki-dice"}


def stat_join(path: str = STAT_JOIN) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def assert_stat_join_is_honest(join, catalog_stats, recipes) -> dict:
    """The join maps upstream's ENCHANTMENT names onto our stat vocabulary.

    Three ways this rots, and each fails:

    * **a joined target that does not exist.** `Hit Points -> False Life` is
      only useful while this catalog carries `False Life`; if it stops, the
      mapping silently produces a stat nothing can rank, and the placement
      goes quiet rather than wrong — which is harder to notice.
    * **a quarantined name that upstream stopped using.** An entry vouching for
      nothing reads as a known gap that is no longer there.
    * **a name that is neither joined nor quarantined.** That is the actual
      danger: it means a new upstream enchantment slipped in unclassified, and
      the default for unclassified is "drop it", which shrinks the table in
      exactly the way #837 exists to stop.

    What it deliberately does NOT check is whether a mapping is *right*. A wrong
    stat name is a wrong stacking bucket and no guard here can see that, which is
    why `unmatched` is quarantined rather than guessed.

    Refuses to pass over empty input.
    """
    joined = join.get("joined") or {}
    unmatched = join.get("unmatched") or {}
    if not joined:
        raise EssenceSourceError("empty join — this guard would pass vacuously")
    if not catalog_stats:
        raise EssenceSourceError(
            "no catalog stats — every joined target would read as missing")
    if not recipes:
        raise EssenceSourceError("no recipes — nothing to classify")

    names = {e.get("name") for r in recipes
             for e in (r.get("enchantments") or []) if e.get("name")}
    problems = []
    dead = sorted(k for k, v in joined.items() if v["stat"] not in catalog_stats)
    if dead:
        problems.append(
            f"joined target(s) this catalog no longer carries: {dead}. The "
            "placement would resolve to a stat nothing can rank and go quiet.")
    stale = sorted(k for k in list(joined) + list(unmatched) if k not in names)
    if stale:
        problems.append(
            f"join entr(ies) upstream no longer uses: {stale} — each vouches "
            "for nothing")
    loose = sorted(n for n in names
                   if n not in catalog_stats and n not in joined and n not in unmatched)
    if loose:
        problems.append(
            f"upstream enchantment(s) neither joined nor quarantined: {loose}. "
            "Unclassified means dropped, which is how the table shrank in the "
            "first place — map it or quarantine it with a reason.")
    if problems:
        raise EssenceSourceError("stat-join gate failed:\n  " + "\n  ".join(problems))
    return {"joined": len(joined), "quarantined": len(unmatched),
            "native": len(names & set(catalog_stats))}


#: yourddo bonus-type spelling -> this catalog's. A wrong bonus type is a wrong
#: STACKING BUCKET, invisible once solved, so this is explicit and guarded.
BONUS_TYPE_JOIN = {
    # 149 catalog affixes typed `Natural`, none typed `Natural Armor`; the wiki's
    # own stated type for the effect is `Natural`.
    "Natural Armor": "Natural",
}


def assert_every_minted_type_has_a_bucket(groups, catalog_types) -> dict:
    """No published part carries a sourced bonus type the catalog has no bucket
    for (#837 audit).

    Such a type forms a bucket of its own, so the crafted affix stacks with every
    native bonus of the same stat instead of competing with the typed ones. That
    is a double-count that looks like a correct loadout. Refuses an empty table
    and an empty type vocabulary.
    """
    if not groups:
        raise EssenceSourceError("no groups — this guard would pass vacuously")
    if not catalog_types:
        raise EssenceSourceError("no catalog types — every minted type would read as strayed")
    for src, dst in BONUS_TYPE_JOIN.items():
        if dst not in catalog_types:
            raise EssenceSourceError(
                f"BONUS_TYPE_JOIN maps {src!r} to {dst!r}, which the catalog no "
                "longer carries — the join would mint a bucket of its own")
    stray = set()
    for menus in groups.values():
        for rows in menus.values():
            for r in rows:
                for p in (r.get("parts") or [r]):
                    if p.get("type_sourced") and p.get("bonus_type") not in catalog_types:
                        stray.add((r.get("effect"), p.get("bonus_type")))
    if stray:
        raise EssenceSourceError(
            f"minted bonus type(s) with no catalog bucket: {sorted(stray)[:8]}. "
            "Each would stack with every native bonus of its stat. Join the "
            "spelling in BONUS_TYPE_JOIN or leave the type unsourced.")
    return {"joined_types": len(BONUS_TYPE_JOIN)}


#: (effect, group) -> menu, where yourddo contradicts a row of the wiki's table 1b
#: read on 2026-09-20 (`Essence Crafting enchantments`, the Group/Name/.../Item
#: slot table, whose last three columns are Prefix / Suffix / Extra):
#:
#:   Spell Resistance   Prefix: Belts, Cloaks, Rings, Trinkets, Armors, Shields; no Suffix; no Extra
#:   Strength           Prefix: Bracers, Gloves, Trinkets; Suffix: Belts, Boots, Trinkets
#:
#: yourddo puts Spell Resistance in Suffix on three of those and Extra on two, and
#: Strength in Belts' Prefix. #837's rule is that the wiki wins unless the owner
#: rules otherwise, so these SIX pairs take the wiki's menu. PAIR-level, never
#: effect-level: a group the wiki is silent on keeps yourddo's placement, and the
#: recipe's enchantments and curves stay yourddo's throughout.
#:
#: Measured, not assumed: across every (effect, group) both sources place, 474
#: agree on menu and exactly these 6 do not. `assert_wiki_overrides_are_live`
#: fails when an entry goes stale, contradicts the harvest it cites, or stops
#: changing anything.
WIKI_PLACEMENT_OVERRIDES = {
    ("Spell Resistance", "Belts"): "Prefix",
    ("Spell Resistance", "Cloaks"): "Prefix",
    ("Spell Resistance", "Trinkets"): "Prefix",
    ("Spell Resistance", "Armors"): "Prefix",
    ("Spell Resistance", "Shields"): "Prefix",
    ("Strength", "Belts"): "Suffix",
}


def wiki_placement_receipts(recipe_names, filename="essence_wiki_placements.csv"):
    """Exact positive recipe placements, independent of the pinned slot lists."""
    path = os.path.join(os.path.dirname(STAT_JOIN), filename)
    result = {}
    known_groups = {group for groups in SLOT_GROUPS.values() for group in groups}
    allowed_revisions = {"684509", "730872"}
    with open(path, encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != ["group", "menu", "recipe", "wiki_revisions"]:
            raise EssenceSourceError("Invalid Wiki placement receipt header")
        for row in reader:
            if None in row or not all(row.values()):
                raise EssenceSourceError(f"Incomplete Wiki placement receipt: {row}")
            revisions = set(row["wiki_revisions"].split("|"))
            if (row["recipe"] not in recipe_names or row["group"] not in known_groups
                    or not revisions <= allowed_revisions):
                raise EssenceSourceError(f"Invalid Wiki placement receipt: {row}")
            pair = (row["group"], row["menu"])
            pairs = result.setdefault(row["recipe"], [])
            if pair in pairs or pair[1] not in MENUS.values():
                raise EssenceSourceError(f"Invalid Wiki placement receipt: {row}")
            pairs.append(pair)
    if not result:
        raise EssenceSourceError("Empty Wiki placement receipt table")
    return result


def merge_recipe_placements(pinned, verified):
    # Retain the existing display order wherever both sources list a pair.
    # Membership of a verified pair survives removal from the pinned menus.
    order = {pair: index for index, pair in enumerate(pinned)}
    fallback = [pair for pair in pinned if pair not in verified]
    return sorted(fallback + verified, key=lambda pair: order.get(pair, len(order)))


def assert_wiki_overrides_are_live(recipes, wiki_groups, independent_placements=None) -> dict:
    """Every override still earns its place (#840).

    Three ways one rots, each checked:

    * the effect or group is no longer in yourddo's own placements — stale;
    * the harvest table does not place that pair in the menu the override
      names — the override contradicts the source it claims to follow;
    * yourddo already agrees — the override is a no-op and should be retired
      rather than sit there looking like a live disagreement.

    Refuses to pass over an empty table on either side.
    """
    if not recipes:
        raise EssenceSourceError("no recipes — this guard would pass vacuously")
    if not wiki_groups:
        raise EssenceSourceError("no wiki groups — every override would read as contradicting the harvest")
    yd = {}
    for r in recipes:
        for key, menu in MENUS.items():
            for slot in (r.get(key) or []):
                for group in SLOT_GROUPS.get(slot, []):
                    yd.setdefault((r.get("name"), group), set()).add(menu)
    wk = {}
    for group, menus in wiki_groups.items():
        for menu, rows in menus.items():
            if not isinstance(rows, list):
                continue
            for row in rows:
                wk.setdefault((row.get("effect"), group), set()).add(menu)
    problems = []
    for pair, menu in WIKI_PLACEMENT_OVERRIDES.items():
        if independent_placements and pair[0] in independent_placements:
            expected = {(group, menu) for (effect, group), menu in WIKI_PLACEMENT_OVERRIDES.items()
                        if effect == pair[0]}
            if (not expected <= set(independent_placements[pair[0]]) or wk.get(pair) != {menu}):
                problems.append(f"{pair}: independent recipe contradicts the Wiki override receipt")
            continue
        if pair not in yd:
            problems.append(f"{pair}: yourddo no longer places this effect on this group — stale")
            continue
        if wk.get(pair) != {menu}:
            problems.append(f"{pair}: the harvest places it in {sorted(wk.get(pair, ()))}, not {menu!r} — "
                            "the override contradicts the source it cites")
        if yd[pair] == {menu}:
            problems.append(f"{pair}: yourddo already agrees — retire the override")
    if problems:
        raise EssenceSourceError("wiki-override gate failed:\n  " + "\n  ".join(problems))
    return {"overrides": len(WIKI_PLACEMENT_OVERRIDES)}


# #838 lives in the BENCH, not here. Whether a stat is an on/off flag is a fact
# about the app's vocabulary (`web/dataset.js`), and the bench must answer it
# with the same predicate as the branch being corrected, or the two can drift.
# A pipeline reproduction of that classification was tried and gave 33
# placements against the 196 the app itself reports on the same dataset; the
# discrepancy was NOT run down — it was not worth a fourth population — and the
# reproduction was removed rather than left disagreeing. `custom-items.js`'s
# `isFlagWithCurve` decides at render time, and `tests/custom-items.test.js`
# pins the population with the app's real vocabulary on the built dataset.


# These released socket recipes have their own verified percentage units.
# Their display encoding is independent of Essence bench recipe units.
_STANDARD_SOCKET_UNIT_SOURCES = {
    "Sapphire of Snowpeaks Speed",
    "Arrowbound Topaz", "Legendary Arrowbound Topaz", "Swordcrossed Topaz", "Legendary Swordcrossed Topaz",
    "The Art of Sabotage, Vol. 1", "The Art of Sabotage, Vol. 3",
    "Sapphire of Light Fortification", "Sapphire of Moderate Fortification", "Sapphire of Heavy Fortification",
    *(f"Topaz of Striding {v}%" for v in (10, 20, 30)),
    *(f"Topaz of Swiftness {v}%" for v in (5, 10, 15)),
    *(f"Sapphire of Spell Agility +{v}%" for v in (5, 10, 15)),
}


def supplies_bench_unit(variant):
    if variant.get("slot") in {"Sun", "Moon"}:
        return False
    return not (variant.get("category") == "augment" and
                variant.get("variant_id") in _STANDARD_SOCKET_UNIT_SOURCES)


def units_for_stat(catalog_units, stat):
    units = (catalog_units or {}).get(stat) or set()
    # The Dodge bonus page explicitly gives Essence Dodge and Insightful Dodge
    # in percent (docs/wiki-evidence/essence-crafting.md). Preserve their ML
    # curves when catalog carriers encode percentage points both ways.
    # Spell Lore's Essence section explicitly specifies percentages for any
    # single type and for all types (essence_bonus_type.json, "Spell Lore").
    # This resolves only the unit; the existing recipe supplies its own type.
    if (stat == "Dodge" or stat in spell_focus.LORE_TARGETS) and units == {"flat", "pct"}:
        return {"pct"}
    return units


# Exact standalone recipe, source component, served stat, stacking type, floor
# and Wiki table 3b row (revision 704338). These recipes use integer points.
WIKI_POINT_CURVES = {
    "Healing Amplification": ("Positive Healing Amplification", "Healing Amplification", "Competence", 1, "Amplification"),
    "Repair Amplification": ("Repair Amplification", "Repair Amplification", "Enhancement", 1, "Amplification"),
    "Deadly": ("Damage", "Deadly", "Competence", 1, "Deadly"),
    "Insightful Deadly": ("Damage", "Deadly", "Insight", 10, "Ins. Deadly"),
    "Natural Armor": ("Natural Armor", "Natural Armor", "Natural", 1, "Natural armor"),
    "Seeker": ("Critical Confirmation", "Seeker", "Enhancement", 1, "Seeker"),
    "Insightful Accuracy": ("Attack", "Accuracy", "Insight", 10, "Ins. Accuracy"),
    "Spell Resistance": ("Spell Resistance", "Spell Resistance", "Enhancement", 1, "Spell Resistance (SR)"),
    "Insightful Spell Resistance": ("Spell Resistance", "Spell Resistance", "Insight", 10, "Ins. Spell Resistance"),
}

# Energy Resistance revision 636802 describes flat points of Enhancement
# resistance. Table 2c revision 684509 names each recipe; the ordinary
# table 3b row is Resistance, distinct from Resistance (save) and Absorption.
WIKI_ENERGY_RESISTANCES = tuple(element + " Resistance" for element in
                                ("Acid", "Cold", "Electric", "Fire", "Light", "Negative", "Poison", "Sonic"))
for recipe in WIKI_ENERGY_RESISTANCES:
    WIKI_POINT_CURVES[recipe] = (recipe, recipe, "Enhancement", 1, "Resistance")

# Table 2c as rendered in Essence Crafting enchantments rev 684509 identifies
# each of these standalone recipes by name and family. Table 3b rev 704338
# supplies the vectors and the ML10 Insight floor. Only literal components
# are listed; the Spellsight and Listen source-component aliases remain held.
for save in ("Fortitude", "Reflex", "Will"):
    WIKI_POINT_CURVES[save] = (save + " Save", save + " Save", "Resistance", 1, "Reflex/Fortitude/Will")

for ability in ("Charisma", "Constitution", "Dexterity", "Intelligence", "Strength", "Wisdom"):
    WIKI_POINT_CURVES[ability] = (ability, ability, "Enhancement", 1, "Ability")
    WIKI_POINT_CURVES["Insightful " + ability] = (ability, ability, "Insight", 10, "Ins. Ability")

for skill in ("Balance", "Bluff", "Concentration", "Diplomacy", "Disable Device",
              "Haggle", "Heal", "Hide", "Intimidate", "Jump", "Move Silently",
              "Open Lock", "Perform", "Repair", "Search", "Spot", "Swim", "Tumble"):
    WIKI_POINT_CURVES["Insightful " + skill] = (skill, skill, "Insight", 10, "Ins. Skill")


# Complete served menus independently covered by table 1b / table 2c.
# Keep this roster explicit: future curve receipts do not establish whole recipes.
WIKI_STANDALONE_RECIPES = frozenset(WIKI_ENERGY_RESISTANCES) | {
    "Deadly", "Seeker", "Insightful Accuracy", "Spell Resistance", "Insightful Spell Resistance",
    "Fortitude", "Reflex", "Will", "Healing Amplification", "Repair Amplification",
    "Charisma", "Dexterity", "Intelligence", "Strength", "Wisdom",
    "Insightful Charisma", "Insightful Constitution", "Insightful Dexterity",
    "Insightful Intelligence", "Insightful Strength", "Insightful Wisdom",
    "Insightful Bluff", "Insightful Concentration", "Insightful Diplomacy",
    "Insightful Disable Device", "Insightful Haggle", "Insightful Heal", "Insightful Hide",
    "Insightful Intimidate", "Insightful Jump", "Insightful Move Silently", "Insightful Open Lock",
    "Insightful Perform", "Insightful Repair", "Insightful Search", "Insightful Spot",
    "Insightful Swim", "Insightful Tumble",
}


# Spell Power rev 695517, recipe names in enchantments rev 684509, curves
# in table 3b rev 704338. Only the six exact, single-channel families.
WIKI_SPELLPOWER_CHANNELS = {
    "Combustion": "Fire", "Corrosion": "Acid", "Devotion": "Positive",
    "Glaciation": "Cold", "Magnetism": "Electric", "Resonance": "Sonic",
}


def wiki_point_values(name, part, values, missing_modifiers):
    values = [int(v) for v in values]
    if len(values) != 36 or (not missing_modifiers and values != part.get("values_by_ml")):
        raise EssenceSourceError(f"Conflicting Wiki magnitude for {name!r}")
    return dict(part, values_by_ml=values, unit="flat", magnitude_sourced=True,
                sourced=True, magnitude_from="ddowiki")


def wiki_spellpower_parts(name, parts, rows, missing_modifiers):
    base = name.removeprefix("Insightful ")
    channel = WIKI_SPELLPOWER_CHANNELS.get(base)
    if not channel or len(parts) != 2:
        return parts
    power, implement = parts
    insightful = name != base
    bonus, floor, row = (("Insight", 10, "Ins. Spellpower") if insightful
                         else ("Equipment", 1, "Spellpower"))
    expected = (channel + " Spell Power", base, bonus, floor)
    if (tuple(power.get(k) for k in ("source_stat", "stat", "bonus_type", "min_ml")) != expected
            or power.get("unit") not in (("flat", None) if missing_modifiers else ("flat",))
            or implement.get("source_stat") != "Spellcasting Implement"
            or implement.get("stat") != "Spellcasting Implement"):
        return parts
    return [wiki_point_values(name, power, rows[row], missing_modifiers), implement]


WIKI_WEAPON_SPELLPOWER = dict(WIKI_SPELLPOWER_CHANNELS, Impulse="Force",
                             Nullification="Negative", Radiance="Light", Reconstruction="Repair")


def spellpower_recipe_with_orb_fallback(recipe, rows):
    """Build a Wiki spellpower recipe; only the unresolved Orb Implement reads the pin."""
    name = recipe["name"]
    base = name.removeprefix("Insightful ")
    if base not in WIKI_WEAPON_SPELLPOWER:
        return recipe
    insightful = base != name
    curve = rows["Ins. Spellpower" if insightful else "Spellpower"]
    power = {"name": WIKI_WEAPON_SPELLPOWER[base] + " Spell Power",
             "bonus": "Insight" if insightful else "Equipment",
             "modifiers": [{"level": ml, "value": int(value)} for ml, value in enumerate(curve, 1)]}
    components = [power]
    if name == "Impulse":
        # Existing umbrella audit records the additional physical/untyped scope.
        # It supplies no separately rankable Universal Spell Power.
        components.append({"name": "Potency", "bonus": "Equipment"})
    components.append({"name": "Spellcasting Implement"})
    return {"name": name, "minItemLevel": 1, "enchantments": components}


POISON_RESISTANCE_HOLDS = {"Poison Ward", "Insightful Poison Ward", "Plagued", "Poison-Proof"}


def wiki_recipe_with_component_fallback(recipe, rows):
    """Retain only the unquantified resistance sibling on the four Proof Against Poison recipes."""
    name = recipe["name"]
    if name not in POISON_RESISTANCE_HOLDS:
        return spellpower_recipe_with_orb_fallback(recipe, rows)
    floor = 20 if name in {"Plagued", "Poison-Proof"} else 1
    insight = name == "Insightful Poison Ward"
    ward = "Ins. Poi/Dis ward" if insight else "Poison/Disease ward"
    parts = []
    if name == "Plagued":
        parts.append(("Fortitude Save vs Disease", ward))
    if name == "Poison-Proof":
        parts.append(("Poison Absorption", "Absorption"))
    parts.append(("Fortitude Save vs Poison", ward))
    enchantments = []
    for stat, row in parts:
        mods = [{"level": ml, "value": int(value) / 100 if stat == "Poison Absorption" else int(value)}
                for ml, value in enumerate(rows[row], 1) if ml >= floor]
        enchantments.append({"name": stat, "bonus": "Insight" if insight else "Enhancement", "modifiers": mods})
    return {"name": name, "minItemLevel": floor, "enchantments": enchantments + [{"name": "Poison Resistance", "bonus": "Insight" if insight else "Enhancement"}]}


def wiki_spellpower_primary(name, parts, rows):
    base = name.removeprefix("Insightful ")
    if base not in WIKI_WEAPON_SPELLPOWER:
        return parts
    power = parts[0]
    expected = WIKI_WEAPON_SPELLPOWER[base] + " Spell Power"
    bonus, row = ("Equipment", "Spellpower") if name == base else ("Insight", "Ins. Spellpower")
    if power["source_stat"] != expected or power["source_bonus_type"] != bonus:
        raise EssenceSourceError(f"Unexpected spellpower component for {name!r}")
    # Main table 3b rev704338 is the previously served ML23. U81 supplemental
    # rev722515 instead gives 121/60. Both give the same other 35 values.
    values = list(map(int, rows[row]))
    if values[22] != (122 if name == base else 61):
        raise EssenceSourceError("Recheck the two spellpower ML23 receipts")
    return [dict(power, values_by_ml=values, magnitude_from="ddowiki",
                 magnitude_sourced=True), *parts[1:]]


def wiki_weapon_or_shield_implement(name, group, menu, parts, rows):
    """Crafting rev739382 applies the automatic +ML Implement to weapons and shields.

    Talk:Essence Crafting rev722515 supplies the recipe-specific lines.
    Table 1b rev730872 confirms the weapon menus, table 3b rev704338 supplies
    the curve, and Spellcasting Implement rev699463 confirms type and unit.
    The primary Spellpower curves disagree at ML23 and remain separately owned.
    """
    if group not in {"Melee weapons", "Ranged weapons", "Shields"}:
        return parts
    base = name.removeprefix("Insightful ")
    if base not in WIKI_WEAPON_SPELLPOWER or menu != ("Prefix" if name == base else "Suffix"):
        return parts
    if len(parts) != 2 or parts[1]["source_stat"] != "Spellcasting Implement":
        raise EssenceSourceError(f"Unexpected weapon spellpower component order for {name!r}")
    values = [int(value) for value in rows["Spellcasting implement*"]]
    if values != list(range(1, 37)):
        raise EssenceSourceError("Recheck the published +ML Spellcasting Implement rule")
    return [parts[0], dict(parts[1], source_bonus_type="Implement", bonus_type="Implement",
                           type_sourced=True, magnitude_sourced=True, sourced=True,
                           magnitude_from="ddowiki", unit="flat", min_ml=1, values_by_ml=values)]


# Combined Prefix table: exact ordered two-effect recipes, with an ordinary
# ability first. Table 3b specifies individual scaling and the option floor is 20.
COMBINED_ABILITY_RECIPES = {"Arcanist's", "Artificing", "Fortifying", "Limber"}


def wiki_combined_ability_parts(receipt, group, menu, parts, rows):
    if menu != "Prefix" or not any(group in essence_combined.GROUP_OF_SLOT[slot]
                                    for slot in receipt["slots"]):
        return parts
    if [p.get("source_stat") for p in parts] != [receipt["effect_1"], receipt["effect_2"]]:
        raise EssenceSourceError(f"Conflicting combined component order for {receipt['name']!r}")
    ability, sibling = parts
    if (receipt["effect_1"] not in ("Charisma", "Constitution", "Dexterity", "Intelligence")
            or ability.get("stat") != receipt["effect_1"] or ability.get("bonus_type") != "Enhancement"
            or ability.get("unit") != "flat" or ability.get("min_ml") != 20):
        raise EssenceSourceError(f"Conflicting combined ability signature for {receipt['name']!r}")
    values = [None] * 19 + [int(v) for v in rows["Ability"][19:]]
    if len(values) != 36 or values != ability.get("values_by_ml"):
        raise EssenceSourceError(f"Conflicting combined ability curve for {receipt['name']!r}")
    return [dict(ability, values_by_ml=values, magnitude_from="ddowiki"), sibling]


# Exact persisted order, including independently scoped siblings. Only parts
# selected by defense_parts receive the direct magnitude.
SAVE_PARTS = ("Fortitude Save", "Reflex Save", "Will Save")
SHELTERING_PARTS = ("Magical Sheltering", "Physical Sheltering")
WIKI_SAVE_COMPONENTS = tuple((stat, "Resistance", "Resistance (save)") for stat in SAVE_PARTS)
# Protection (682708) and Fortification (723727), with typed curves from
# table 3b (704338) and ordered dual prefixes from tables 1b and 2c.
WIKI_PROTECTION = ("Deflection AC", "Deflection", "Protection")
WIKI_FORTIFICATION = ("Fortification", "Enhancement", "Fortification")
# These standalone curves are percentages serialized as fractions.
WIKI_FRACTION_RECIPES = frozenset({"Earth Absorbing", "Electric Absorbing", "Striding", "Shield Bashing", "Dodge Bonus", "Insightful Dodge Bonus", "Insightful Fortification", "Insightful Incite"})
WIKI_FRACTION_COMPONENTS = {("Sapper's", "Melee Attack Speed"), ("Captain's", "Dodge"), ("Evasive", "Dodge"), ("Brigand's", "Doublestrike")}
FOCUS_SCHOOLS = ("Abjuration", "Conjuration", "Enchantment", "Evocation", "Illusion", "Necromancy", "Transmutation")
WIKI_COMBAT_MASTERY_COMPONENTS = tuple(
    (stat, "Enhancement", "Combat mastery") for stat in ("Stunning DC", "Sunder DC", "Trip DC")
)
WIKI_DEFENSE_RECIPES = {
    # Table 1b gives Acid first. U81 reverses display order but explicitly
    # types both percentages as Enhancement. Preserve the served main-table order.
    "Earth Absorbing": (20, (("Acid Absorption", "Enhancement", "Absorption"),
                             ("Poison Absorption", "Enhancement", "Absorption"))),
    "Electric Absorbing": (20, (("Electric Absorption", "Enhancement", "Absorption"),
                               ("Negative Absorption", "Enhancement", "Absorption"))),
    # The slot tables and full main-table curves agree with the crafted
    # tooltip transcription on Talk:Essence Crafting (U81), rev 722515.
    "Insightful Listen": (1, (("Insightful Listen", "Insight", "Ins. Skill"),)),
    "Negative Amplification": (1, (("Negative Healing Amplification", "Profane", "Amplification"),)),
    "Sapper's": (20, (("Melee Attack Speed", "Enhancement", "Alacrity Ranged/Melee"),
                      ("Sunder DC", "Enhancement", "Vertigo/Stunning/Shatter"))),
    "Combat Mastery": (1, WIKI_COMBAT_MASTERY_COMPONENTS),
    "Captain's": (20, (("Dodge", "Enhancement", "Dodge"), *WIKI_COMBAT_MASTERY_COMPONENTS)),
    "Commander's": (20, (("Spell Resistance", "Enhancement", "Spell Resistance (SR)"), *WIKI_COMBAT_MASTERY_COMPONENTS)),
    "Insightful Spellsight": (1, (("Spellcraft", "Insight", "Ins. Skill"),)),
    "Diversion": (1, (("Melee Threat", "Enhancement", "Diversion"),)),
    "Sonic Absorption": (1, (("Sonic Absorption", "Enhancement", "Absorption"),)),
    "Spell Focus Mastery": (1, tuple((school + " Spell Focus", "Equipment", "Spell focus Mastery")
                                     for school in FOCUS_SCHOOLS)),
    "Parrying": (1, tuple((stat, "Insight", "Parrying")
                          for stat in ("Fortitude Save", "Insight AC", "Reflex Save", "Will Save"))),
    # Both effects are simultaneous. Keep their published bench order;
    # the combined-prefix table prints the ability first in each case.
    "Anchored": (20, (("Conjuration Spell Focus", "Equipment", "Spell Focus (one type)"),
                      ("Constitution", "Enhancement", "Ability"))),
    "Soul's Focus": (20, (("Spell Points", "Enhancement", "Wizardry"),
                          ("Wisdom", "Enhancement", "Ability"))),
    "Brigand's": (20, (("Damage", "Competence", "Deadly"), ("Doublestrike", "Enhancement", "Doublestrike"))),
    "Necromantic": (20, (("Necromancy Spell Focus", "Equipment", "Spell Focus (one type)"), ("Deathblock", None, None))),
    "Healthy": (20, (("Constitution", "Enhancement", "Ability"), ("Hit Points", "Vitality", "Vitality"))),
    "Killer's": (20, (("Assassinate DC", "Enhancement", "Assassinate"), ("Dexterity", "Enhancement", "Ability"))),
    "Evasive": (20, (("Dodge", "Enhancement", "Dodge"), ("Reflex Save", "Resistance", "Reflex/Fortitude/Will"))),
    "Wizardry": (1, (("Spell Points", "Enhancement", "Wizardry"),)),
    "Insightful Wizardry": (1, (("Spell Points", "Insight", "Ins. Wizardry"),)),
    "Insightful Assassinate": (10, (("Assassinate DC", "Insight", "Ins. Assassinate"),)),
    "Assassinate": (1, (("Assassinate DC", "Enhancement", "Assassinate"),)),
    "Insightful Physical Sheltering": (1, (("Physical Sheltering", "Insight", "Ins. Sheltering"),)),
    "Insightful Magical Sheltering": (1, (("Magical Sheltering", "Insight", "Ins. Sheltering"),)),
    "Insightful Seeker": (1, (("Critical Confirmation", "Insight", "Ins. Seeker"),)),
    "Insightful Incite": (1, (("Melee Threat", "Insight", "Ins. Incite"),)),
    "Insightful Fortification": (1, (("Fortification", "Insight", "Ins. Fortification"),)),
    # Keep the published source_bonus_type spelling. BONUS_TYPE_JOIN resolves
    # it to the Wiki Natural stacking bucket (essence_bonus_type.json).
    "Natural Armor": (1, (("Natural Armor", "Natural Armor", "Natural armor"),)),
    "False Life": (1, (("Hit Points", "Enhancement", "False life"),)),
    "Vitality": (1, (("Hit Points", "Vitality", "Vitality"),)),
    "Striding": (1, (("Movement Speed", "Enhancement", "Striding"),)),
    "Shield Bashing": (1, (("Offhand Shield Bash Chance", "Enhancement", "Shield bashing"),)),
    "Shatter": (1, (("Sunder DC", "Enhancement", "Vertigo/Stunning/Shatter"),)),
    "Vertigo": (1, (("Trip DC", "Enhancement", "Vertigo/Stunning/Shatter"),)),
    "Stunning": (1, (("Stunning DC", "Enhancement", "Vertigo/Stunning/Shatter"),)),
    "Insightful Dodge Bonus": (10, (("Dodge", "Insight", "Ins. Dodge"),)),
    "Dodge Bonus": (1, (("Dodge", "Enhancement", "Dodge"),)),
    "Protection": (1, (WIKI_PROTECTION,)),
    "Protected": (20, (WIKI_PROTECTION, *WIKI_SAVE_COMPONENTS)),
    "Reinforced": (20, (WIKI_PROTECTION, ("Physical Sheltering", "Enhancement", "Sheltering"))),
    "Riveted": (20, (WIKI_PROTECTION, WIKI_FORTIFICATION)),
    "Fortifying": (20, (("Constitution", "Enhancement", "Ability"), WIKI_FORTIFICATION)),
    "Resistance": (1, WIKI_SAVE_COMPONENTS),
    "Sheltering": (1, tuple((stat, "Enhancement", "Sheltering") for stat in SHELTERING_PARTS)),
}
# Table 2c names the school recipes; table 3b supplies the full vectors.
# The bench applies its Insight ML10 eligibility after loading the curve.
for recipe, element in (("Frost Attuned", "Cold"), ("Flame Attuned", "Fire"), ("Windswept", "Electric")):
    absorption = element + " Absorption"
    WIKI_FRACTION_COMPONENTS.add((recipe, absorption))
    WIKI_DEFENSE_RECIPES[recipe] = (20, (
        (absorption, "Enhancement", "Absorption"),
        (element + " Spell Power", "Equipment", "Spellpower"),
    ))

for school in FOCUS_SCHOOLS:
    component = school + " Spell Focus"
    WIKI_DEFENSE_RECIPES[school + " Focus"] = (1, ((component, "Equipment", "Spell Focus (one type)"),))
    # For Insightful Enchantment use the individual table 2c rev684509 menus
    # (Goggles/Rune Arms). Table 1b lists selectable school on Orb; its
    # application to Enchantment remains unresolved. Table 3b matches all
    # current legal values, including 4,4,5,5,6,6,7 at ML30–36.
    if school == "Abjuration":
        component = "Insightful Abjuration Focus"
    WIKI_DEFENSE_RECIPES["Insightful " + school + " Focus"] = (
        1, ((component, "Insight", "Ins. Spell focus (one)"),))
# Direct Enhancement percentage receipts: Crown of Ioun (707219) and
# Scales of Demogorgon (699722). Keep the ward's flat resistance second.
for ward, element, recipe in (
    ("Airwarded", "Electric", "Electricity Absorption"),
    ("Earthwarded", "Acid", "Acid Absorption"),
    ("Firewarded", "Fire", "Fire Absorption"),
    ("Icewarded", "Cold", "Cold Absorption"),
):
    absorption = (element + " Absorption", "Enhancement", "Absorption")
    WIKI_DEFENSE_RECIPES[recipe] = (1, (absorption,))
    WIKI_DEFENSE_RECIPES[ward] = (20, (absorption, (element + " Resistance", "Enhancement", "Resistance")))
for prefix, element in (("Electric", "Electric"), ("Flame", "Fire"), ("Frost", "Cold")):
    resistance = (element + " Resistance", "Enhancement", "Resistance")
    WIKI_DEFENSE_RECIPES[prefix + " Resistant"] = (20, (resistance, *WIKI_SAVE_COMPONENTS))
# Table 2b (682645) establishes non-scaling shards and their ML1 floor.
# Each name has a complete host/menu roster and a direct effect receipt.
WIKI_FIXED_EFFECT_DETAILS = {
    "Eternal Faith": "For Turn Undead users: +2 effective turning level, +2 maximum HD, and +4 total HD turned.",
    "Silver Flame": "For Turn Undead users: increases total undead Hit Dice affected by 6.",
    "Regeneration": "Restores hit points over time. Only the strongest item regeneration applies.",
    "Invulnerability": "Grants damage reduction 5/magic.",
    "Lesser Arcane Spell Dexterity": "Reduces arcane spell failure by 5 percentage points.",
}
for feat in ("Empower", "Empower Healing", "Enlarge", "Extend", "Maximize"):
    reduction = 2 if feat == "Maximize" else 1
    WIKI_FIXED_EFFECT_DETAILS["Efficient Metamagic - " + feat] = (
        f"Reduces {feat}’s additional spell point cost by {reduction} SP. "
        "Only the strongest item reduction for this feat applies."
    )
WIKI_PRESENCE_RECIPES = frozenset(WIKI_FIXED_EFFECT_DETAILS) | frozenset({
    "Aligned", "Blindness Immunity", "Deathblock", "Everbright", "Feather Fall",
    "Ghost Touch", "Metalline", "True Seeing", "Underwater Action",
    "Fearsome", "Unbalancing", "Vengeful",
    "Persuasion", "Songblade",
})
# Individual rows in table 2c, corroborated by both weapon menus in table 1b.
WIKI_BANE_RECIPES = frozenset(f"{creature} Bane" for creature in (
    "Aberration", "Animal", "Chaotic Outsider", "Construct", "Dragon", "Dwarf",
    "Elemental", "Elf", "Evil Outsider", "Giant", "Gnoll", "Goblinoid", "Halfling",
    "Human", "Incorporeal", "Lawful Outsider", "Monstrous Humanoid", "Ooze", "Orc",
    "Plant", "Reptilian", "Undead", "Unnatural", "Vermin",
))
WIKI_HIT_EFFECTS = {
    "Acid Effect": "Acidic", "Cold Effect": "Chilling", "Electric Effect": "Electrifying",
    "Fire Effect": "Fiery", "Force Effect": "Impactful", "Light Effect": "Coruscating",
    "Negative Effect": "Negativity", "Poison Effect": "Poisonous", "Sonic Effect": "Reverberating",
    "Chaos Effect": "Anarchic", "Evil Effect": "Unholy", "Good Effect": "Holy",
    "Law Effect": "Axiomatic", "Bludgeon Effect": "Bludgeoning", "Piercing Effect": "Piercing",
    "Slashing Effect": "Slashing",
}
WIKI_ALIGNMENT_EFFECTS = {
    "Chaos Effect": ("chaotic", "lawful"), "Evil Effect": ("evil", "good"),
    "Good Effect": ("good", "evil"), "Law Effect": ("lawful", "chaotic"),
}
WIKI_DICE_ROWS = {**dict.fromkeys(WIKI_HIT_EFFECTS, "Effect (dmg)"),**dict.fromkeys(WIKI_BANE_RECIPES, "Bane"),
                  "Bashing": "Bashing", "Shield Spikes": "Shield spikes", "Vampirism": "Vampirism"}
# Exact ordinary Prefix rows in 1b/2c. Resistance rev644609 and U81
# rev722515 give the conditional scope. Table 3b rev704338 gives the curve.
WIKI_CONDITIONAL_SAVES = {
    "Disease Ward": ("Saves against magical disease", "Enhancement", "Poison/Disease ward",
                     "Immunity to natural disease. A natural 1 does not automatically fail against magical disease."),
    "Enchantment Resistance": ("Saves against Enchantment spells", "Resistance", "Enchantment/Illusion resistance",
                               "Stacks with general Resistance to saves."),
    "Illusion Resistance": ("Saves against Illusion spells", "Resistance", "Enchantment/Illusion resistance",
                            "Stacks with general Resistance to saves."),
    "Spell Saves": ("Saves against spells", "Resistance", "Spell saves",
                    "Applies to saving throws against spells. Does not stack with school-specific Resistance."),
}
# Combined names/order and both weapon menus from 1b; the U81 tooltip
# supplies the units and the legal-level rows for each distinct component.
WIKI_WEAPON_PROC_PARTS = {
    "Sun's Fury": ("Coruscating", "Fiery"),
    "Desert Eclipse": ("Flaming Blast", "Sirocco"),
    "Pandemonium": ("Sonic Blast", "Weakening"),
    "Virulently Poisoned": ("Poison Blast", "Wounding"),
    "Annihilating": ("Slay Living", "Entropic"),
    "Attuned Disruption": ("Disruption", "Holy Blast"),
    "Attuned Smiting": ("Smiting", "Anarchic Blast"),
    "Crusading": ("Holy Blast", "Axiomatic"),
    "Cursed": ("Cursespewing", "Evil Blast"),
    "Destroying": ("Entropic", "Anarchic"),
    "Divine Light": ("Holy", "Coruscating"),
    "Electrifying": ("Lightning Strike", "Electrifying"),
    "Frozen": ("Freezing Ice", "Chilling"),
    "Magmatic": ("Magma Surge", "Flaming Blast"),
    "Mauling": ("Maiming", "Bleeding"),
    "Nightmarish": ("Nightmares", "Impactful"),
    "Rebellious": ("Anarchic", "Holy Blast"),
    "Soul Stealing": ("Trap the Soul", "Entropic"),
    "Tyrannical": ("Axiomatic", "Evil Blast"),
    "Attuned Banishing": ("Axiomatic Blast", "Banishing"),
    "Blasphemous": ("Unholy Burst", "Anarchic"),
    "Wintry": ("Freezing Ice", "Icy Blast"),
}
# Each template formats the Wiki's legal ML20–36 row. These strings describe
# the proc on the bench; they cannot feed a flat damage or save objective.
PROC_TEXT = {
    **dict.fromkeys(("Coruscating", "Fiery", "Holy", "Anarchic", "Axiomatic", "Entropic",
                     "Electrifying", "Chilling", "Impactful"), "{d}d6 on hit"),
    **dict.fromkeys(("Flaming Blast", "Holy Blast", "Anarchic Blast", "Axiomatic Blast"),
                    "{d}d6 on hit or critical hit"),
    **dict.fromkeys(("Sonic Blast", "Poison Blast", "Evil Blast"), "{d}d6 damage"),
    "Bleeding": "{d}d8 against vulnerable flesh",
    "Maiming": "{d}d8 on a critical hit",
    "Sirocco": "Reflex DC {dc} on a critical hit; blinds for 6 seconds on failure",
    "Weakening": "{ability} Strength damage",
    "Wounding": "{ability} Constitution damage",
    "Icy Blast": "{d}d6 cold damage on hit; additional damage on a critical hit (amount unprinted)",
    "Unholy Burst": "{d}d6 on hit against good enemies, plus {critical}d6 on critical hits. Evil-aligned; a good wielder suffers one negative level.",
    "Slay Living": "{hp} HP threshold; Fortitude DC {dc}",
    "Banishing": "{d}d6 on hit against outsiders; on vorpal, kills below {hp} HP or deals {d}d20 above it. Save DC unverified.",
    "Disruption": "{d}d6 on hit against undead; on vorpal, kills below {hp} HP or deals {d}d20 above it",
    "Smiting": "{d}d6 on hit against constructs; on vorpal, kills below {hp} HP or deals {d}d20 above it",
    "Cursespewing": "{d}d6 untyped on hit; on vorpal, −4 Morale to attack rolls, saves, and skills",
    "Lightning Strike": "{proc}d20 + {bonus} lightning damage",
    "Magma Surge": "{proc}d20 + {bonus} damage",
    "Freezing Ice": "Small chance to freeze; Fortitude DC {dc}",
    "Nightmares": "On vorpal: {hp} HP threshold, Will DC {dc}; force damage {d}d6 / {d}d20",
    "Trap the Soul": "{hp} HP threshold; Will DC {dc}",
}
WIKI_ABILITY_DAMAGE_ON_HIT = (2, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 4, 4, 4)
PROC_D20 = (4, 4, 4, 5, 5, 5, 5, 5, 5, 6, 6, 6, 6, 6, 7, 7, 7)
PROC_FLAT = (44, 46, 48, 50, 51, 53, 55, 57, 59, 61, 63, 65, 66, 68, 70, 72, 74)


def weapon_proc_values(stat, rows):
    counts = [int(v.removesuffix("d6")) for v in rows["Effect (dmg)"][19:]]
    return [None] * 19 + [
        PROC_TEXT[stat].format(d=d, dc=72+3*i, hp=2420+60*i, ability=ability, proc=proc, bonus=bonus,
                               critical=(10,11,11,12,12,12,13,13,13,14,14,15,15,15,16,16,16)[i])
        for i, (d, ability, proc, bonus) in enumerate(zip(counts, WIKI_ABILITY_DAMAGE_ON_HIT,
                                                          PROC_D20, PROC_FLAT, strict=True))
    ]


# Table 2c rev684509 explicitly assigns these twenty single-stat recipes to
# the shared Skill row. Competence bonus names Essence Crafting as a source.
# Table 3b rev704338 supplies 35 levels. At ML31 use the +21 shown in
# all twenty individually inspected U81 rows (rev722515), preserving prior output.
WIKI_ORDINARY_SKILLS = frozenset({
    "Balance", "Bluff", "Concentration", "Diplomacy", "Disable Device", "Haggle",
    "Heal", "Hide", "Intimidate", "Jump", "Listen", "Move Silently", "Open Lock",
    "Perform", "Repair", "Search", "Spellsight", "Spot", "Swim", "Tumble",
})
for skill in WIKI_ORDINARY_SKILLS:
    component = "Spellcraft" if skill == "Spellsight" else skill
    WIKI_DEFENSE_RECIPES[skill] = (1, ((component, "Competence", "Skill"),))

# The combined Prefix table names both components. Table 3b explicitly
# assigns combined shards the individual scaling. These seven pairs have
# complete placement receipts and match the served component order.
WIKI_SKILL_PREFIXES = {
    "Explosive": ("Evocation Spell Focus", "Spellcraft"),
    "Heart's Desire": ("Charisma", "Spellcraft"),
    "Limber": ("Dexterity", "Tumble"),
    "Sensory": ("Concentration", "Spot"),
    "Sneaky": ("Hide", "Move Silently"),
    "Stealthy": ("Hide", "Move Silently"),
    "Tinkering": ("Disable Device", "Open Lock"),
}
for recipe, components in WIKI_SKILL_PREFIXES.items():
    specs = []
    for component in components:
        if component in {"Charisma", "Dexterity"}:
            specs.append((component, "Enhancement", "Ability"))
        elif component == "Evocation Spell Focus":
            specs.append((component, "Equipment", "Spell Focus (one type)"))
        else:
            specs.append((component, "Competence", "Skill"))
    WIKI_DEFENSE_RECIPES[recipe] = (20, tuple(specs))

# Rev 636802 identifies the energy channels and flat reduction. The U81
# individual recipes (722515) specify Insight; table 1b/2c establish the hosts.
for element in ("Acid", "Cold", "Electric", "Fire", "Light", "Negative", "Poison", "Sonic"):
    recipe = "Insightful " + element + " Resistance"
    component = recipe if element in {"Sonic", "Light"} else element + " Resistance"
    WIKI_DEFENSE_RECIPES[recipe] = (1, ((component, "Insight", "Ins. Resistance"),))
WIKI_DEFENSE_RECIPES["Insightful Spell Focus Mastery"] = (
    1, tuple((school + " Spell Focus", "Insight", "Ins. Spell focus Mastery") for school in FOCUS_SCHOOLS)
)

# Main ML table 704338 gives the complete vectors; older effect-page
# summaries list different maxima. The served vectors agree with the main table.
WIKI_DEFENSE_RECIPES.update({
    "Accuracy": (1, (("Attack", "Competence", "Accuracy"),)),
    "Spell Penetration": (1, (("Spell Penetration", "Equipment", "Penetration"),)),
    # The enchantments table 684509 explicitly includes Ring for these two
    # compound prefixes; host summary 730872 omits it.
    "Bulwark": (20, (("Deflection AC", "Deflection", "Protection"),
                     ("Magical Sheltering", "Enhancement", "Sheltering"),
                     ("Physical Sheltering", "Enhancement", "Sheltering"))),
    "Convalescent": (20, (("Positive Healing Amplification", "Competence", "Amplification"),
                         ("Repair Amplification", "Enhancement", "Amplification"))),
})

# U81 rev722515 names each critical channel and supplies the complete curves.
# Table 3b rev704338 independently reproduces both vectors.
LORE_ELEMENTS = ("Acid", "Cold", "Electric", "Fire", "Force", "Light", "Negative", "Positive", "Repair", "Sonic")
for element in LORE_ELEMENTS:
    recipe = ("Electricity" if element == "Electric" else element) + " Lore"
    component = element + " Spell Critical Chance"
    WIKI_DEFENSE_RECIPES[recipe] = (1, ((component, "Equipment", "Lore (one type)"),))
    WIKI_FRACTION_COMPONENTS.add((recipe, component))
WIKI_DEFENSE_RECIPES["Spell Lore"] = (1, tuple(
    (element + " Spell Critical Chance", "Equipment", "Lore (all)") for element in LORE_ELEMENTS))
WIKI_FRACTION_COMPONENTS.update(("Spell Lore", element + " Spell Critical Chance") for element in LORE_ELEMENTS)

ABILITY_CRITICAL_EFFECTS = {
    "Charisma": "Befouling", "Constitution": "Wounding", "Dexterity": "Maladroit",
    "Intelligence": "Stupefying", "Strength": "Weakening", "Wisdom": "Bewildering",
}
for ability, effect in ABILITY_CRITICAL_EFFECTS.items():
    WIKI_DEFENSE_RECIPES[ability + " Damaging Effect"] = (1, ((effect, None, "Ability damage effect on crit"),))

# U81 directly prints both of these recipe-specific vectors. At ML13 both
# sources agree on +2 Insightful Penetration. Other disagreements are retained
# at their individually documented U81 values.
U81_RECIPE_CURVES = {
    "U81 Insightful Penetration": (1,1,1,1,2,2,2,2,2,2,2,2,2,3,3,3,3,3,3,3,3,4,4,4,4,4,4,4,4,5,5,5,5,5,5,5),
    "U81 Changeling DC": (2,2,2,2,3,3,3,3,3,4,4,4,4,4,5,5,5,5,5,6,6,6,6,6,7,7,7,7,7,8,9,10,11,12,13,14),
}
WIKI_DEFENSE_RECIPES.update({
    "Insightful Spell Penetration": (1, (("Spell Penetration", "Insight", "U81 Insightful Penetration"),)),
    "Changeling": (20, (("Transmutation Spell Focus", "Equipment", "U81 Changeling DC"),
                        ("Spell Resistance", "Enhancement", "Spell Resistance (SR)"))),
    "Willful": (20, (("Wisdom", "Enhancement", "Ability"), ("Will Save", "Resistance", "Reflex/Fortitude/Will"))),
})

# The ML20 prefix pairs in 1b use individual 3b curves. At ML31 the
# named U81 skill rows corroborate the currently served +21.
WIKI_DEFENSE_RECIPES.update({
    "Initiate's": (20, (("Spell Penetration", "Equipment", "Penetration"), ("Spell Points", "Enhancement", "Wizardry"))),
    "Keen-Eyed": (20, (("Attack", "Competence", "Accuracy"), ("Dodge", "Enhancement", "Dodge"))),
    "Meditative": (20, (("Constitution", "Enhancement", "Ability"), ("Concentration", "Competence", "Skill"))),
    "Mind's Eye": (20, (("Intelligence", "Enhancement", "Ability"), ("Concentration", "Competence", "Skill"))),
    "Technical": (20, (("Search", "Competence", "Skill"), ("Disable Device", "Competence", "Skill"))),
})
WIKI_FRACTION_COMPONENTS.add(("Keen-Eyed", "Dodge"))

# The combined-prefix source explicitly gives Weapon for this pair. Table 1b
# names both weapon groups; U81 gives the order Corrosion then Acid Absorption.
WIKI_DEFENSE_RECIPES["Earth Attuned"] = (20, (("Acid Spell Power", "Equipment", "Spellpower"),
                                              ("Acid Absorption", "Enhancement", "Absorption")))
WIKI_FRACTION_COMPONENTS.add(("Earth Attuned", "Acid Absorption"))

# Individual U81 ML20 prefix rows (722515). Entries below the craft floor are
# intentionally absent from these receipt vectors.
U81_PREFIX_CURVES = {
    "UMD": (3,3,3,4,4,4,4,5,5,5,5,5,5,6,6,6,6),
    "Light Absorption": (18,19,19,20,20,20,21,21,21,22,22,23,23,23,24,24,24),
    "Force Absorption": (14,14,14,15,15,15,15,15,15,16,16,16,16,16,17,17,17),
    "Command": (5,6,6,6,6,6,6,7,7,7,7,7,7,8,8,8,8),
}
WIKI_DEFENSE_RECIPES.update({
    "Aiming": (20, (("Attack", "Competence", "Accuracy"), ("Doubleshot", "Enhancement", "Doubleshot"))),
    "Arcanist's": (20, (("Charisma", "Enhancement", "Ability"), ("Use Magic Device", "Competence", "UMD"))),
    "Artificing": (20, (("Intelligence", "Enhancement", "Ability"), ("Use Magic Device", "Competence", "UMD"))),
    "Irksome": (20, (("Melee Threat", "Enhancement", "Incite"), ("Intimidate", "Competence", "Skill"))),
    "Flame Absorbing": (20, (("Fire Absorption", "Enhancement", "Absorption"), ("Light Absorption", "Enhancement", "Light Absorption"))),
    "Frost Absorbing": (20, (("Cold Absorption", "Enhancement", "Absorption"), ("Force Absorption", "Enhancement", "Force Absorption"))),
    "Celebrated": (20, (("Charisma", "Enhancement", "Ability"),) + tuple(
        (skill, "Insight", "Command") for skill in ("Bluff", "Diplomacy", "Haggle", "Intimidate", "Perform", "Use Magic Device"))),
    "Constitution": (1, (("Constitution", "Enhancement", "Ability"),)),
    "Incite": (1, (("Melee Threat", "Enhancement", "Incite"),)),
    "Armor-Piercing": (1, (("Fortification Bypass", "Enhancement", "Armor-piercing"),)),
})
WIKI_FRACTION_COMPONENTS.update({("Aiming", "Doubleshot"), ("Irksome", "Melee Threat"),
                                ("Incite", "Melee Threat"), ("Armor-Piercing", "Fortification Bypass"),
                                ("Flame Absorbing", "Fire Absorption"), ("Flame Absorbing", "Light Absorption"),
                                ("Frost Absorbing", "Cold Absorption"), ("Frost Absorbing", "Force Absorption")})

# Deception is already a combined, conditional scoring target keyed to its
# qualifying to-hit bonus. Preserve that target and disclose its damage curve.
U81_PREFIX_CURVES["Deception hit"] = (7,8,8,8,9,9,9,10,10,10,11,11,11,12,12,12,13)
U81_DECEPTION_DAMAGE = (11,12,12,13,13,14,14,15,15,16,16,17,17,18,18,19,19)
DECEPTION_COMPONENT = ("Sneak Attack Attack", "Enhancement", "Deception hit")
WIKI_DEFENSE_RECIPES.update({
    "Outlander's": (20, (DECEPTION_COMPONENT, ("Doubleshot", "Enhancement", "Doubleshot"))),
    "Relentless": (20, (("Damage", "Competence", "Deadly"), DECEPTION_COMPONENT)),
    "Sabotaging": (20, (("Critical Confirmation", "Enhancement", "Seeker"), DECEPTION_COMPONENT)),
    "Thieving": (20, (("Attack", "Competence", "Accuracy"), DECEPTION_COMPONENT)),
})
WIKI_FRACTION_COMPONENTS.add(("Outlander's", "Doubleshot"))
for recipe, target in (("Insightful Shatter", "Sunder DC"), ("Insightful Stunning", "Stunning DC"),
                       ("Insightful Vertigo", "Trip DC")):
    WIKI_DEFENSE_RECIPES[recipe] = (1, ((target, "Insight", "Ins. Vertigo/Stunning/Shatter"),))

# The 1b weapon columns distinguish attack mode. Table 3b supplies scaling;
# the U81 individual constituents also apply to ML20 combined prefixes.
WIKI_DEFENSE_RECIPES.update({
    "Insightful Deadly": (1, (("Damage", "Insight", "Ins. Deadly"),)),
    "Fortification": (1, (WIKI_FORTIFICATION,)),
    "Doubleshot": (1, (("Doubleshot", "Enhancement", "Doubleshot"),)),
    "Doublestrike": (1, (("Doublestrike", "Enhancement", "Doublestrike"),)),
    "Melee Alacrity": (1, (("Melee Attack Speed", "Enhancement", "Alacrity Ranged/Melee"),)),
    "Insightful Diversion": (1, (("Melee Threat", "Insight", "Ins. Diversion"),)),
    "Bullying": (20, (("Strength", "Enhancement", "Ability"), ("Melee Threat", "Enhancement", "Incite"))),
    "Equilibrium": (20, (("Positive Healing Amplification", "Competence", "Amplification"),
                         ("Negative Healing Amplification", "Profane", "Amplification"))),
})
WIKI_FRACTION_COMPONENTS.update({("Fortification", "Fortification"), ("Doubleshot", "Doubleshot"),
                                ("Doublestrike", "Doublestrike"), ("Melee Alacrity", "Melee Attack Speed"),
                                ("Bullying", "Melee Threat")})

# U81 rev722515 prints one generic attack-speed line. The established Speed
# expansion uses the same percentage for either attack mode; they never sum.
U81_PREFIX_CURVES.update({"Speed movement": (30,) * 17, "Speed attack": (15,) * 17})
SPEED_COMPONENTS = (("Movement Speed", "Enhancement", "Speed movement"),
                    ("Melee Alacrity", "Enhancement", "Speed attack"),
                    ("Ranged Alacrity", "Enhancement", "Speed attack"))
WIKI_DEFENSE_RECIPES.update({
    "Champion's": (20, (*SPEED_COMPONENTS, *WIKI_COMBAT_MASTERY_COMPONENTS)),
    "Flowing": (20, (*SPEED_COMPONENTS, ("Dodge", "Enhancement", "Dodge"))),
    "Swift": (20, (*SPEED_COMPONENTS, ("Reflex Save", "Resistance", "Reflex/Fortitude/Will"))),
    "Potency": (1, (("Potency", "Equipment", "Potency"),)),
    "Ranged Alacrity": (1, (("Ranged Alacrity", "Enhancement", "Alacrity Ranged/Melee"),)),
    "Fletching": (20, (("Doubleshot", "Enhancement", "Doubleshot"), ("Ranged Alacrity", "Enhancement", "Alacrity Ranged/Melee"))),
    "Aware": (20, (("Search", "Competence", "Skill"), ("Spot", "Competence", "Skill"))),
    "Assassin's": (20, (("Doublestrike", "Enhancement", "Doublestrike"), DECEPTION_COMPONENT)),
    "Acid Resistant": (20, (("Acid Resistance", "Enhancement", "Resistance"), *WIKI_SAVE_COMPONENTS)),
})
for recipe in ("Champion's", "Swift", "Flowing"):
    WIKI_FRACTION_COMPONENTS.update((recipe, stat) for stat, _, _ in SPEED_COMPONENTS)
WIKI_FRACTION_COMPONENTS.update({("Ranged Alacrity", "Ranged Alacrity"), ("Fletching", "Ranged Alacrity"),
                                ("Fletching", "Doubleshot"), ("Assassin's", "Doublestrike"), ("Flowing", "Dodge")})
WIKI_CONDITIONAL_SAVES["Insightful Disease Ward"] = (
    "Saves against magical disease", "Insight", "Ins. Poi/Dis ward",
    "Immunity to natural disease. A natural 1 does not automatically fail against magical disease.")

# The save part is conditional on the source of the incoming effect. Keep it
# visible on the bench and outside general character-save scoring.
COMPOUND_SAVE_SCOPES = {
    "Enchanting": ("Will Save vs Enchantment", "Saves against Enchantment spells"),
    "Illusory": ("Illusion Resistance", "Saves against Illusion spells"),
    "Spellmaster's": ("Will Save vs Magic", "Saves against spells"),
    "Spellwarded": ("Will Save vs Magic", "Saves against spells"),
}
WIKI_DEFENSE_RECIPES.update({
    "Enchanting": (20, (("Enchantment Spell Focus", "Equipment", "Spell Focus (one type)"),
                        ("Will Save vs Enchantment", "Resistance", "Enchantment/Illusion resistance"))),
    "Illusory": (20, (("Illusion Spell Focus", "Equipment", "Spell Focus (one type)"),
                      ("Illusion Resistance", "Resistance", "Enchantment/Illusion resistance"))),
    "Spellmaster's": (20, (*WIKI_DEFENSE_RECIPES["Spell Focus Mastery"][1],
                           ("Will Save vs Magic", "Resistance", "Spell saves"))),
    "Spellwarded": (20, (("Spell Resistance", "Enhancement", "Spell Resistance (SR)"),
                        ("Will Save vs Magic", "Resistance", "Spell saves"))),
    "Soul Capturing": (20, (("Negative Spell Power", "Equipment", "Spellpower"),
                           ("Magical Sheltering", "Enhancement", "Sheltering"))),
    "Slaying": (20, (("Force Spell Power", "Equipment", "Spellpower"),
                     ("Physical Sheltering", "Enhancement", "Sheltering"))),
})

U81_PREFIX_CURVES.update({
    "Good Luck": (3,3,4,4,4,4,4,4,4,4,5,5,5,5,5,5,5),
    "Protection vs evil": (4,4,4,5,5,5,5,5,5,6,6,6,6,6,7,7,7),
    "Curse saves": (8,8,8,9,9,9,9,10,10,10,11,11,11,12,12,12,12),
    "Death immunity": (1,) * 17,
})
WIKI_DEFENSE_RECIPES.update({
    "Lucky": (20, (*tuple((stat, "Luck", "Good Luck") for stat in spell_focus.GOOD_LUCK_TARGETS),
                   ("Dodge", "Enhancement", "Dodge"))),
    "Stabilized": (20, (("Constitution", "Enhancement", "Ability"), ("Deathblock", None, "Death immunity"),
                        ("Negative Absorption", "Enhancement", "Absorption"))),
    "Poisonwarded": (20, (("Fortitude Save vs Poison", "Enhancement", "Poison/Disease ward"),
                          ("Poison Resistance", "Enhancement", "Resistance"))),
    "Warded": (20, (("Deflection AC", "Deflection", "Protection vs evil"),
                    ("Fortitude Save", "Resistance", "Protection vs evil"),
                    ("Curse Resistance", "Resistance", "Curse saves"))),
})
WIKI_FRACTION_COMPONENTS.update({("Lucky", "Dodge"), ("Stabilized", "Negative Absorption")})
# Table 1b supplies the menus. The individual U81 rows (rev722515)
# distinguish a conditional save from an unconditional character bonus.
for scope, target, curve in (
    ("Enchantment Resistance", "Saves against Enchantment spells", "Ins. Ench/Ill resistance"),
    ("Illusion Resistance", "Saves against Illusion spells", "Ins. Ench/Ill resistance"),
    ("Spell Saves", "Saves against spells", "Ins. Spell saves"),
):
    WIKI_CONDITIONAL_SAVES["Insightful " + scope] = (
        target, "Insight", curve, "Applies only to the indicated saving throws.")

U81_PREFIX_CURVES["Watchful Insight AC"] = (4,4,4,5,5,5,5,5,5,6,6,6,6,6,7,7,7)
WIKI_DEFENSE_RECIPES.update({
    "Watchful": (20, (("Armor Class", "Insight", "Watchful Insight AC"), ("Dodge", "Enhancement", "Dodge"))),
    "Silver Flame (New)": (20, (("Hallowed", "Enhancement", "Ability"), ("Sacred", "Enhancement", "Ability"))),
    "Desert Sand": (20, (("Flaming Blast", None, None), *SPEED_COMPONENTS)),
    "Honed": (20, (("Vorpal", None, None), *SPEED_COMPONENTS)),
    "Resonant": (20, (("Sonic Blast", None, None), ("Sonic Lore", "Equipment", "Lore (one type)"))),
})
WIKI_FRACTION_COMPONENTS.update({("Watchful","Dodge"), ("Resonant","Sonic Lore")})
for recipe in ("Desert Sand", "Honed"):
    WIKI_FRACTION_COMPONENTS.update((recipe, stat) for stat, _, _ in SPEED_COMPONENTS)
WIKI_WEAPON_PROC_PARTS["Night's Grasp"] = ("Negative Blast", "Maladroit")
PROC_TEXT.update({
    "Negative Blast": "{d}d6 negative damage on hit; additional critical damage (amount unprinted)",
    "Maladroit": "{ability} Dexterity damage per hit",
    "Desert Sand blast": "{d}d6 fire damage on hit; additional critical damage (amount unprinted)",
    "Resonant blast": "{d}d6 sonic damage on hit; additional critical damage (amount unprinted)",
    "Honed vorpal": "+0.5[W]; on vorpal, kills below {hp} HP or deals {d}d20 above it. The unassigned DC is unknown.",
})
MIXED_PROC_ROWS = {"Desert Sand":"Desert Sand blast", "Resonant":"Resonant blast", "Honed":"Honed vorpal"}
# Rev722515 gives the on-hit probability, slow percentage and duration.
# Seconds cannot be ranked as a numerical character stat.
TENDON_RECIPES = {"Tendon Slice": "Tendon slice", "Insightful Tendon Slice": "Ins. Tendon slice"}
for recipe, curve in TENDON_RECIPES.items():
    WIKI_DEFENSE_RECIPES[recipe] = (10 if recipe.startswith("Insightful") else 1, ((recipe, None, curve),))
# Combined prefix table names Destruction after Armor-Piercing. The U81
# row prints only the latter. Do not invent a numerical Destruction grant.
U81_PREFIX_CURVES["Armor Destroying bypass"] = (15,15,16,17,17,18,18,19,20,20,21,21,22,23,23,24,24)
WIKI_DEFENSE_RECIPES["Armor Destroying"] = (20, (("Fortification Bypass", "Enhancement", "Armor Destroying bypass"),))
WIKI_FRACTION_COMPONENTS.add(("Armor Destroying", "Fortification Bypass"))
WIKI_RECONSTRUCTED_RECIPES = WIKI_DICE_ROWS.keys() | WIKI_STANDALONE_RECIPES | WIKI_DEFENSE_RECIPES.keys() | WIKI_PRESENCE_RECIPES | WIKI_CONDITIONAL_SAVES.keys() | WIKI_WEAPON_PROC_PARTS.keys()
DEFENSE_RECIPES = {
    "Resistance": (None, SAVE_PARTS),
    "Sheltering": (None, SHELTERING_PARTS),
    "Evasive": ({"Belts", "Rings"}, ("Dodge", "Reflex Save")),
    "Swift": ({"Cloaks", "Rings"}, ("Melee Attack Speed", "Movement Speed", "Reflex Save")),
    "Protected": ({"Bracers", "Rings", "Trinkets"}, ("Deflection AC", *SAVE_PARTS)),
    "Reinforced": ({"Headgear", "Rings"}, ("Deflection AC", "Physical Sheltering")),
    "Bulwark": ({"Headgear"}, ("Deflection AC", *SHELTERING_PARTS)),
    "Slaying": ({"Armors", "Shields"}, ("Force Spell Power", "Physical Sheltering")),
}
for prefix, element in (("Electric", "Electric"), ("Flame", "Fire"), ("Frost", "Cold")):
    DEFENSE_RECIPES[prefix + " Resistant"] = ({"Bracers", "Cloaks"}, (element + " Resistance", *SAVE_PARTS))


def defense_parts(name, group, menu, parts, rows):
    hosts, signature = DEFENSE_RECIPES[name]
    if hosts is not None and (group not in hosts or menu != "Prefix"):
        return parts
    if tuple(p["source_stat"] for p in parts) != signature:
        raise EssenceSourceError(f"Conflicting defense component order for {name!r}")
    floor = 20 if hosts else 1
    result = []
    for p in parts:
        stat = p["stat"]
        if stat in SAVE_PARTS:
            bonus = "Resistance"
            row = "Reflex/Fortitude/Will" if name in {"Swift", "Evasive"} else "Resistance (save)"
        elif stat in SHELTERING_PARTS:
            bonus, row = "Enhancement", "Sheltering"
        elif name.endswith(" Resistant") and stat == signature[0]:
            bonus, row = "Enhancement", "Resistance"
        else:
            result.append(p)
            continue
        values = [None] * (floor - 1) + [int(v) for v in rows[row][floor - 1:]]
        if (len(values) != 36 or values != p.get("values_by_ml") or p.get("unit") != "flat"
                or p.get("bonus_type") != bonus or p.get("min_ml") != floor):
            raise EssenceSourceError(f"Conflicting {stat} curve for {name!r}")
        result.append(dict(p, values_by_ml=values, magnitude_from="ddowiki"))
    return result


def build_catalog(catalog_stats=None, wiki_curves=None, catalog_units=None,
                  catalog_types=None, wiki_groups=None, wiki_point_rows=None) -> dict:
    """The placement catalog, keyed `[group][menu] -> [options]`.

    One option per (recipe, group, menu). A recipe occupies ONE slot whatever it
    grants, so a multi-enchantment recipe is one option carrying `parts` — never
    several options, which would let the solver take half a craft and is the
    fan-out `src/container_registry.py` exists to refuse.

    Three shapes come out, matching what the source distinguishes:

    * **flag** — no enchantments at all (27 recipes: `Deathblock`, `Everbright`,
      `Eternal Faith`). On/off, no type, no magnitude. These are exactly the
      records our own vocabulary already classed presence-only, which is a
      pleasing independent agreement rather than a coincidence.
    * **single** — one enchantment, flattened to the record for the bench.
    * **compound** — several, in `parts`. `Sheltering` grants Magical AND
      Physical Sheltering from one craft.
    """
    reconstruct = wiki_groups is not None and wiki_point_rows is not None
    orb_recipes = set(WIKI_WEAPON_SPELLPOWER) | {"Insightful " + n for n in WIKI_WEAPON_SPELLPOWER}
    independent_descriptors = WIKI_RECONSTRUCTED_RECIPES | orb_recipes | POISON_RESISTANCE_HOLDS
    wiki_only = reconstruct and len(independent_descriptors) == 368
    if wiki_only:
        recipes = []
    else:
        try:
            recipes = load()
        except FileNotFoundError as exc:
            raise EssenceSourceError(
                f"Cannot rebuild all 368 recipes without the pinned source: "
                f"{368 - len(independent_descriptors)} still require reconstruction"
            ) from exc
    if reconstruct:
        # Reconstruct each standalone descriptor and derive menus exclusively
        # from the receipt tables. The point curve is resolved below.
        partial = orb_recipes | POISON_RESISTANCE_HOLDS
        recipes = [wiki_recipe_with_component_fallback(r, wiki_point_rows) for r in recipes
                   if r["name"] not in WIKI_RECONSTRUCTED_RECIPES | partial]
        recipes.extend(wiki_recipe_with_component_fallback({"name": name}, wiki_point_rows)
                       for name in sorted(partial))
        recipes.extend({"name": name, "minItemLevel": 1, "enchantments": []}
                       for name in sorted(WIKI_PRESENCE_RECIPES | WIKI_CONDITIONAL_SAVES.keys()))
        recipes.extend({"name": name, "minItemLevel": 1,
                        "enchantments": [{"name": WIKI_HIT_EFFECTS.get(name, name)}]}
                       for name in sorted(WIKI_DICE_ROWS))
        recipes.extend({"name": name, "minItemLevel": 20,
                        "enchantments": [{"name": stat} for stat in components]}
                       for name, components in WIKI_WEAPON_PROC_PARTS.items())
        for name in sorted(WIKI_STANDALONE_RECIPES):
            component, _, bonus, floor, _ = WIKI_POINT_CURVES[name]
            recipes.append({"name": name, "minItemLevel": floor,
                            "enchantments": [{"name": component, "bonus": bonus}]})
        for name, (floor, components) in WIKI_DEFENSE_RECIPES.items():
            enchantments = []
            for stat, bonus, row in components:
                if row is None:
                    enchantments.append({"name": stat, "bonus": bonus})
                    continue
                fractional = name in WIKI_FRACTION_RECIPES or (name, stat) in WIKI_FRACTION_COMPONENTS
                if row in U81_PREFIX_CURVES:
                    levels = enumerate(U81_PREFIX_CURVES[row], 20)
                else:
                    values = U81_RECIPE_CURVES[row] if row in U81_RECIPE_CURVES else wiki_point_rows[row]
                    levels = enumerate(values, 1)
                modifiers = [{"level": ml, "value": int(value) / 100 if fractional else int(value)}
                             for ml, value in levels if ml >= floor]
                if row == "Skill":
                    at_ml31 = modifiers[31 - floor]
                    if at_ml31 != {"level": 31, "value": 20}:
                        raise EssenceSourceError("Recheck the main and U81 Skill receipts at ML31")
                    at_ml31["value"] = 21
                # Use the main row except where a directly read U81 value
                # preserves the legal-level value. Insight/Extra require ML10.
                if row == "Ins. Resistance":
                    if modifiers[31]["value"] != 27:
                        raise EssenceSourceError("Recheck both ML32 resistance readings")
                    modifiers[31]["value"] = 26
                if row == "Ins. Spell focus Mastery":
                    for modifier in modifiers:
                        ml = modifier["level"]
                        if ml >= 13:
                            modifier["value"] = 4 if ml >= 33 else 3 if ml >= 25 else 2
                if name in ("Diversion", "Insightful Diversion"):
                    # The table gives the percent decrease. The bench stores signed threat.
                    for modifier in modifiers:
                        modifier["value"] = -modifier["value"] / 100
                enchantments.append({"name": stat, "bonus": bonus, "modifiers": modifiers})
            recipes.append({"name": name, "minItemLevel": floor, "enchantments": enchantments})
    if not wiki_only:
        assert_slot_vocabulary_is_total(recipes)
    stats = set(catalog_stats or ())
    join = stat_join()
    if reconstruct:
        # Only legacy records use this unmatched label. The Wiki row carries
        # the actual save scope, outside unconditional save objectives.
        join["unmatched"].pop("Insightful Illusion Resistance")
    if stats:
        assert_stat_join_is_honest(join, stats, recipes)
    mapping = {k: v["stat"] for k, v in (join.get("joined") or {}).items()}
    quarantined = set(join.get("unmatched") or {})
    wiki_curves = wiki_curves or {}

    groups, coverage = {}, {"recipes": len(recipes), "placements": 0,
                            "flags": 0, "single": 0, "compound": 0,
                            "unrankable": 0, "wiki_magnitude": 0,
                            "umbrella_withheld": 0,
                            "umbrella_only_withheld": 0,
                            "unit_ambiguous_withheld": 0,
                            "type_no_bucket_withheld": 0,
                            "wiki_placement_overrides": 0}
    umbrella_effects = set()
    no_bucket_types = set()
    recipe_names = {r["name"] for r in recipes}
    verified_placements = wiki_placement_receipts(recipe_names)
    # These receipts establish host and menu. Magnitude provenance below
    # additionally requires a reviewed recipe, component signature and Wiki curve.
    host_placements = wiki_placement_receipts(recipe_names, "essence_wiki_host_placements.csv")
    combined = {row["name"]: row for row in essence_combined.load()["recipes"]
                if row["name"] in COMBINED_ABILITY_RECIPES} if wiki_point_rows is not None else {}
    for r in recipes:
        name = r.get("name")
        ench = r.get("enchantments") or []
        parts = []
        for e in ench:
            curve, unit, min_ml = curve_of(e)
            raw_stat = e.get("name")
            # #837 audit — the UNIT comes from the catalog where the catalog
            # carries the stat, and from the float heuristic only where it does
            # not. The heuristic alone labelled 20 stats `pct` that this catalog
            # stores as plain numbers under `flat` (`Fortification` 146,
            # `Doublestrike` 17), so a crafted affix and a native one for the
            # same stat wore different units over the same number. The old wiki
            # builder read `catalog_units` for exactly this, and its rule is
            # kept: a stat the catalog spells BOTH ways is left unvalued rather
            # than resolved by vote, because a percentage and a flat number in
            # one bucket compare directly.
            _cu = units_for_stat(catalog_units, mapping.get(raw_stat, raw_stat))
            if _cu:
                if len(_cu) == 1:
                    unit = next(iter(_cu))
                else:
                    curve, unit = None, None
                    coverage["unit_ambiguous_withheld"] += 1
            # #837 — upstream names the mechanic, this catalog names the affix.
            stat = mapping.get(raw_stat, raw_stat)
            source_bonus = (e.get("bonus") or "").strip() or None
            # #837 audit — a BONUS TYPE is a stacking bucket, and a bucket the
            # catalog does not carry is worse than no type at all: it stacks with
            # everything. yourddo spells the natural-armor bonus `Natural Armor`;
            # the catalog carries 149 affixes typed `Natural` and none typed
            # `Natural Armor`, and the wiki states `Natural`. Joined explicitly.
            # Any other spelling with no catalog bucket is left UNSOURCED and
            # disclosed rather than minted — `Unique` is the one such today —
            # and `assert_every_minted_type_has_a_bucket` fails the build on the
            # next one.
            bonus = BONUS_TYPE_JOIN.get(source_bonus, source_bonus)
            if bonus is not None and catalog_types is not None and bonus not in catalog_types:
                coverage["type_no_bucket_withheld"] += 1
                no_bucket_types.add(bonus)
                bonus = None
            # An UMBRELLA stat is expanded away before anything ranks it, so a
            # placement naming one offers the player a stat no priority can
            # reach (`tests/test_spell_focus.py` walks the whole dataset for
            # exactly this). `Potency` is upstream's only one: it stands for
            # every spell power at once, and the recipes granting it — `Impulse`,
            # `Slaying`, `Potency` — also grant a specific spell power, which it
            # would double-count on top of.
            #
            # Withheld rather than published unrankable, and COUNTED, because
            # the recipe does grant it and dropping it understates that craft.
            if stat and spell_focus.is_universal(stat):
                coverage["umbrella_withheld"] += 1
                umbrella_effects.add(name)
                continue
            # #837 — two wiki rules the new source does not encode, carried
            # over rather than lost with the harvest:
            #
            # `sourced` is the CONJUNCTION the bench reads to mean "this row
            # asks the player for nothing". It is not a third fact; it is the
            # two halves together, and #810 split them deliberately.
            #
            # The ML10 floor on Insight effects is the wiki's: "Effects that
            # grant insight bonuses can be applied to items ML 10 and higher
            # only, regardless of prefix/suffix/extra slot". Upstream stores the
            # RECIPE's own floor, which for `Insightful Charisma` is 1 — taking
            # it verbatim would offer a craft the game refuses.
            floor = min_ml or 1
            if bonus == INSIGHT_BONUS_TYPE:
                floor = max(floor, INSIGHT_MIN_ML)
            # #838 — a stat the catalog carries as an on/off FLAG whose crafted
            # version nonetheless has a published, SCALING curve. The two are
            # different facts about different things: real items print `Flaming
            # Blast` with no number, and the crafting table prints 4..7 by ML.
            # The bench used to take the first as proof of the second's absence
            # and say "no bonus type or value". The affix stays a flag for the
            # solver — that is how the catalog buckets it and nothing here can
            # rank the number — but the record now SAYS the table has a value.
            # Dice are #835's branch; a constant curve (`Vorpal`, 1 at every
            # level) is genuinely on/off and is counted, not marked.
            part = {"stat": stat, "source_stat": raw_stat,
                    "source_bonus_type": source_bonus,
                    "quarantined": raw_stat in quarantined,
                    "bonus_type": bonus,
                    "type_sourced": bonus is not None,
                    "magnitude_sourced": curve is not None,
                    "sourced": bonus is not None and curve is not None,
                    "unit": unit, "min_ml": floor}
            if curve is not None:
                part["magnitude_from"] = "ddowiki" if reconstruct and name in WIKI_RECONSTRUCTED_RECIPES else "yourddo"
                part["values_by_ml"] = curve
            if reconstruct and raw_stat == "Sneak Attack Attack" and name in WIKI_DEFENSE_RECIPES:
                part["effect_detail"] = ("Enhancement to hit and damage only on qualifying sneak attacks. "
                                         "Damage at ML20–36: " + ", ".join(map(str, U81_DECEPTION_DAMAGE)) + ".")
            scoped_save = COMPOUND_SAVE_SCOPES.get(name) if reconstruct else None
            if scoped_save and raw_stat == scoped_save[0]:
                part.update(stat=scoped_save[1], source_stat=scoped_save[1], quarantined=True,
                            effect_detail="Applies only against the stated spell or school.")
            if reconstruct and name in {"Slaying", "Soul Capturing"} and raw_stat.endswith("Spell Power"):
                part["effect_detail"] = ("Force, physical and untyped spell damage." if name == "Slaying"
                                         else "Negative and poison spell damage.")
            if reconstruct and name in POISON_RESISTANCE_HOLDS and raw_stat != "Poison Resistance":
                part["magnitude_from"] = "ddowiki"
            if reconstruct and (name in POISON_RESISTANCE_HOLDS or name == "Poisonwarded") and raw_stat in {
                "Fortitude Save vs Poison", "Fortitude Save vs Disease",
            }:
                condition = "poison" if raw_stat.endswith("Poison") else "disease"
                target = "Saves against magical " + condition
                part.update(stat=target, source_stat=target, quarantined=True,
                            effect_detail=f"Natural {condition} immunity. A natural 1 does not automatically fail against magical {condition}.")
            if reconstruct and name == "Warded":
                scoped = {"Deflection AC": "Armor Class against evil monsters",
                          "Fortitude Save": "Saves against evil monsters",
                          "Curse Resistance": "Saves against curses"}[raw_stat]
                part.update(stat=scoped, source_stat=scoped, quarantined=True,
                            effect_detail="Applies only against the stated opponent or effect.")
            if reconstruct and name in MIXED_PROC_ROWS and not parts:
                part.update(unit="proc", effect_detail="Conditional weapon effect", magnitude_sourced=True,
                            magnitude_from="ddowiki", values_by_ml=weapon_proc_values(MIXED_PROC_ROWS[name], wiki_point_rows))
            if reconstruct and name == "Silver Flame (New)":
                scoped = {"Hallowed": "Maximum Hit Dice turned", "Sacred": "Effective turning level"}[raw_stat]
                part.update(stat=scoped, quarantined=True, effect_detail="Requires Turn Undead.")
            if reconstruct and name in TENDON_RECIPES:
                durations = wiki_point_rows[TENDON_RECIPES[name]]
                part.update(quarantined=True, unit="proc", magnitude_sourced=True, magnitude_from="ddowiki",
                            evidence_status="descriptive", effect_detail="On hit: 6% chance to slow target movement by 50%.",
                            values_by_ml=[str(value) + " seconds" if ml >= floor else None
                                          for ml, value in enumerate(durations, 1)])
            if reconstruct and name == "Armor Destroying":
                part["unquantified_effect"] = "Destruction"
            parts.append(part)

        if reconstruct and name.endswith(" Damaging Effect") and name.removesuffix(" Damaging Effect") in ABILITY_CRITICAL_EFFECTS and parts:
            parts[0]["effect_detail"] = "Ability damage on a critical hit; does not function on ranged attacks."

        proc_parts = WIKI_WEAPON_PROC_PARTS.get(name)
        if proc_parts and reconstruct:
            for part, stat in zip(parts, proc_parts, strict=True):
                if part["source_stat"] != stat:
                    raise EssenceSourceError(f"Unexpected component order for {name!r}")
                part.update(min_ml=20, unit="proc", effect_detail="conditional effect", magnitude_sourced=True,
                            magnitude_from="ddowiki", values_by_ml=weapon_proc_values(stat, wiki_point_rows))

        if reconstruct and name == "Blasphemous":
            parts[1]["effect_detail"] = ("Chaos damage on hit. Chaotic-aligned; "
                                         "a lawful wielder suffers one negative level.")
        if name in WIKI_DICE_ROWS and wiki_point_rows is not None:
            parts[0].update(values_by_ml=list(wiki_point_rows[WIKI_DICE_ROWS[name]]), unit="dice",
                            magnitude_sourced=True, magnitude_from="ddowiki")

        if name in WIKI_HIT_EFFECTS and wiki_point_rows is not None:
            channel = name.removesuffix(" Effect").lower()
            if channel == "bludgeon":
                channel = "bludgeoning"
            detail = f"Deals additional {channel} damage on hit."
            if name in WIKI_ALIGNMENT_EFFECTS:
                aligned, opposed = WIKI_ALIGNMENT_EFFECTS[name]
                detail += f" The weapon is {aligned}. A {opposed} wielder suffers one negative level."
            parts[0]["effect_detail"] = detail

        # The three dice effects keep the wiki's richer magnitude.
        if name in WIKI_MAGNITUDE and name in wiki_curves:
            for part in parts:
                part.update({"values_by_ml": list(wiki_curves[name]),
                             "unit": "dice", "magnitude_sourced": True,
                             "magnitude_from": "ddowiki"})
            coverage["wiki_magnitude"] += 1

        # A recipe whose every enchantment was withheld as an umbrella is NOT an
        # on/off flag — upstream gave it effects and we dropped them. Publishing
        # it as a flag would name the umbrella as the stat, which is the very
        # thing the withholding above is for. It is withheld whole.
        if ench and not parts:
            coverage["umbrella_only_withheld"] += 1
            umbrella_effects.add(name)
            continue
        rankable = (not parts) or any(p["stat"] in stats for p in parts)
        # (group, menu) placements from yourddo, then the wiki's menu substituted
        # for the pairs in WIKI_PLACEMENT_OVERRIDES. De-duplicated, because an
        # override can fold two of yourddo's menus onto one of the wiki's.
        pairs = []
        for key, menu in MENUS.items():
            for slot in (r.get(key) or []):
                for group in SLOT_GROUPS[slot]:
                    pairs.append((group, menu))
        if wiki_groups is not None:
            fixed = []
            for group, menu in pairs:
                ov = WIKI_PLACEMENT_OVERRIDES.get((name, group))
                if ov is not None and ov != menu:
                    coverage["wiki_placement_overrides"] += 1
                    menu = ov
                if (group, menu) not in fixed:
                    fixed.append((group, menu))
            pairs = merge_recipe_placements(fixed, verified_placements.get(name, []) + host_placements.get(name, []))
        for group, menu in pairs:
                if True:
                    rec = {"effect": name, "recipe": name, "menu": menu,
                           # The recipe cannot be crafted below the highest
                           # floor any of its enchantments carries.
                           "min_ml": max([r.get("minItemLevel") or 1]
                                         + [p["min_ml"] for p in parts]),
                           "rankable": rankable}
                    old_receipt = (group, menu) in verified_placements.get(name, [])
                    host_receipt = (group, menu) in host_placements.get(name, [])
                    parts_for_count = len(parts)
                    if wiki_point_rows is not None and name in WIKI_CONDITIONAL_SAVES:
                        stat, bonus, curve, detail = WIKI_CONDITIONAL_SAVES[name]
                        rec.update(stat=stat, source_stat=stat, bonus_type=bonus, source_bonus_type=bonus,
                                   quarantined=True, rankable=False, min_ml=10 if bonus == "Insight" else 1, type_sourced=True,
                                   sourced=True, magnitude_sourced=True, magnitude_from="ddowiki",
                                   unit="flat", values_by_ml=list(map(int, wiki_point_rows[curve])),
                                   effect_detail=detail)
                    elif not parts:
                        rec["flag"] = True
                        rec["stat"] = name
                        if name in WIKI_FIXED_EFFECT_DETAILS:
                            rec["effect_detail"] = WIKI_FIXED_EFFECT_DETAILS[name]
                    elif len(parts) == 1:
                        rec.update({k: v for k, v in parts[0].items()
                                    if v is not None})
                    else:
                        rec["parts"] = parts
                        if wiki_point_rows is not None and (old_receipt or host_receipt):
                            rec["parts"] = wiki_spellpower_parts(name, parts, wiki_point_rows,
                                                                  not ench[0].get("modifiers"))
                            rec["parts"] = wiki_weapon_or_shield_implement(name, group, menu, rec["parts"], wiki_point_rows)
                        if name in combined and old_receipt:
                            rec["parts"] = wiki_combined_ability_parts(combined[name], group, menu, parts, wiki_point_rows)
                        if name in DEFENSE_RECIPES and not (reconstruct and name in WIKI_DEFENSE_RECIPES) and old_receipt and wiki_point_rows is not None:
                            rec["parts"] = defense_parts(name, group, menu, parts, wiki_point_rows)
                        if wiki_point_rows is not None:
                            rec["parts"] = wiki_spellpower_primary(name, rec["parts"], wiki_point_rows)
                        for i, component in enumerate(rec["parts"]):
                            orb = reconstruct and group == "Orbs" and name in partial and component["source_stat"] == "Spellcasting Implement"
                            poison = reconstruct and name in POISON_RESISTANCE_HOLDS and component["source_stat"] == "Poison Resistance"
                            if poison:
                                # Proof Against Poison rev474480 distinguishes the saving throw
                                # from flat damage reduction. U81 gives no amount for the latter.
                                rec["descriptive_craft"] = True
                            if orb or poison:
                                value = dict(component, quarantined=True, sourced=False, magnitude_sourced=False,
                                             evidence_status="unknown", effect_detail=(
                                                 "Automatic Implement eligibility on a crafted Orb is unconfirmed." if orb else
                                                 "The tooltip lists additional poison resistance. Its amount is unknown and receives no credit." ))
                                value.pop("values_by_ml", None)
                                value.pop("magnitude_from", None)
                                rec["parts"] = [*rec["parts"][:i], value, *rec["parts"][i+1:]]
                        rec["stat"] = parts[0]["stat"]
                        # U81 explicitly shows one line on ordinary Suffix and Insightful Extra.
                        # This removes a spurious recipe grant, independently of host automatic bonuses.
                        base = name.removeprefix("Insightful ")
                        if wiki_point_rows is not None and base in WIKI_WEAPON_SPELLPOWER and (
                            (name == base and menu == "Prefix" and group in {"Armors", "Gloves", "Trinkets"})
                            or (name == base and menu == "Suffix" and group in {"Necklaces", "Rings", "Trinkets", "Rune Arms"})
                            or (name != base and menu == "Extra" and group in {"Gloves", "Rings", "Trinkets", "Rune Arms"})
                        ):
                            primary = rec.pop("parts")[0]
                            rec.update(primary)
                            parts_for_count = 1
                        else:
                            parts_for_count = len(parts)
                    if (wiki_point_rows is not None and name in WIKI_POINT_CURVES
                            and (old_receipt or (host_receipt and group == "Orbs"
                                                 and WIKI_POINT_CURVES[name][-1] == "Resistance"))
                            # Deadly rev 682765 lists Weapon and Trinket for the Insightful extra.
                            and (name != "Insightful Deadly" or group in {"Melee weapons", "Ranged weapons", "Trinkets"})):
                        component, stat, bonus, floor, row = WIKI_POINT_CURVES[name]
                        signature = (rec.get("source_stat"), rec.get("stat"), rec.get("bonus_type"),
                                     rec.get("min_ml"), rec.get("unit"))
                        missing = not ench[0].get("modifiers")
                        if (len(ench) == 1 and signature[:4] == (component, stat, bonus, floor)
                                and (signature[4] == "flat" or (missing and signature[4] is None))):
                            rec = wiki_point_values(name, rec, wiki_point_rows[row], missing)
                    if reconstruct and name in {"Slaying", "Soul Capturing"} and group == "Shields":
                        # Crafting rev739382: the automatic bonus is based on item ML.
                        rec["parts"] = [*rec["parts"], {
                            "stat": "Spellcasting Implement", "source_stat": "Spellcasting Implement",
                            "bonus_type": "Implement", "source_bonus_type": "Implement", "unit": "flat",
                            "min_ml": 20, "values_by_ml": [None] * 19 + list(range(20, 37)),
                            "magnitude_from": "ddowiki", "magnitude_sourced": True,
                            "type_sourced": True, "sourced": True, "quarantined": True}]
                    groups.setdefault(group, {}).setdefault(menu, []).append(rec)
                    coverage["placements"] += 1
                    coverage["single" if name in WIKI_CONDITIONAL_SAVES and wiki_point_rows is not None else
                             "flags" if not parts else
                             "single" if parts_for_count == 1 else "compound"] += 1
                    if not rankable:
                        coverage["unrankable"] += 1

    for group in groups:
        for menu in MENUS.values():
            groups[group].setdefault(menu, [])
            groups[group][menu].sort(key=lambda x: x["effect"])

    if not coverage["placements"]:
        raise EssenceSourceError(
            "refusing to emit an empty placement catalog: 368 recipes produced "
            "no placement, which means the join broke rather than that the game "
            "changed")
    coverage["umbrella_effects"] = sorted(umbrella_effects)
    coverage["type_no_bucket"] = sorted(no_bucket_types)
    if wiki_groups is not None:
        independent = ({name: verified_placements[name] for name in WIKI_STANDALONE_RECIPES}
                       if wiki_point_rows is not None else {})
        assert_wiki_overrides_are_live(recipes, wiki_groups, independent)
        # This coverage field includes the historic corrections still reflected
        # in the served menus, including recipes reconstructed directly from Wiki.
        coverage["wiki_placement_overrides"] += sum(name in independent for name, _ in WIKI_PLACEMENT_OVERRIDES)

    if wiki_groups is not None and wiki_point_rows is not None:
        # Preserve the published bench display order independently of which
        # recipe first introduces a host during reconstruction.
        host_order = ("Necklaces", "Armors", "Rings", "Belts", "Shields", "Trinkets",
                      "Rune Arms", "Orbs", "Headgear", "Gloves", "Bracers", "Cloaks",
                      "Boots", "Goggles", "Melee weapons", "Ranged weapons")
        suffix_first = {*host_order[:8], "Melee weapons", "Ranged weapons"}
        ordered = {}
        for group in dict.fromkeys((*host_order, *groups)):
            if group in groups:
                menus = groups[group]
                order = ("Suffix", "Prefix", "Extra") if group in suffix_first else ("Prefix", "Suffix", "Extra")
                ordered[group] = {m: menus[m] for m in dict.fromkeys((*order, *menus)) if m in menus}
        groups = ordered

    if catalog_types is not None:
        assert_every_minted_type_has_a_bucket(groups, catalog_types)
    if wiki_only:
        # Potency has two documented menus but its sole universal component
        # is deliberately withheld by the established applicability rule.
        served = {r["effect"] for menus in groups.values() for rows in menus.values() for r in rows}
        if (independent_descriptors - served != {"Potency"} or served - independent_descriptors
                or coverage["umbrella_only_withheld"] != 1
                or set(verified_placements["Potency"]) != {("Gloves", "Suffix"), ("Trinkets", "Suffix")}):
            raise EssenceSourceError("A reconstructed recipe has no evidenced menu")
        origin = {"source": "ddowiki", "upstream_commit": None}
    else:
        origin = provenance()
    return {"groups": groups, "coverage": coverage, "recipe_names": sorted(recipe_names),
            "source": origin["source"], "source_commit": origin["upstream_commit"]}
