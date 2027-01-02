"""U8 semantic invariant guards for the gear-planner native-schema overhaul.

Complements the behavioral golden guard (tests/solver_golden.test.js) with three
structural invariants asserted directly against the built web/data/items.json:

  1. NO legacy affix keys survive at rest — item affixes carry ONLY
     name/type/value (+ the eligible flag); stat/bonus_type/unit are gone.
  2. Ophael's Cincture carries its 6 base-ability +15 Enhancement affixes — the
     one sanctioned KTD4 gap-fill (gap_corrections overlay) is intact.
  3. The stacking-equivalence collapse is embedded (Insight Natural -> Insight,
     Primal Natural -> Primal) so the solver buckets equivalent types as one.
     (Behavioral proof of the collapse lives in solver.test.js U4b-i.)

Discovered + run by tests/run_tests.py.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET = os.path.join(ROOT, "web", "data", "items.json")

sys.path.insert(0, ROOT)
from src import vocabulary  # noqa: E402

_LEGACY_AFFIX_KEYS = {"stat", "bonus_type", "unit", "minimum_level"}
# `via` names the enchantment an EXPANDED affix came from — "Sacred Spell Focus
# Mastery" (#205), and since R12 every other expansion family too ("Profane Well
# Rounded", "Parrying", "Speed", "Heightened Awareness"). It is display
# provenance, not a legacy key: the solver never reads it, but the proof panel
# and share exports must show what is engraved on the item rather than the stat
# the value was credited to. Already allowed here, so R12 needed no widening —
# the coverage test below is what proves every family actually writes it.
# #928: origin_stat is the exact compound source identity, separate from the
# engraved via label. Saved source/type exclusions use it without suppressing
# native component bonuses. It is intentional native metadata, not a legacy key.
_ALLOWED_AFFIX_KEYS = {"name", "type", "value", "eligible", "via", "origin_stat"}


def _load():
    with open(DATASET, "r", encoding="utf-8") as fh:
        return json.load(fh)


# Exact passive charge receipts from #1322 and #1323.
_PASSIVE_SHIELD_CHARGES = {
    "Palisade, the Ward of Karliath": (33, "Curse Absorption", 10, 10),
    "Shield of Reflecting": (10, "Absorb Petrification", 5, 5),
}


def _verified_passive_charge_affix(item):
    receipt = _PASSIVE_SHIELD_CHARGES.get(item["variant_id"])
    if receipt is None:
        return None
    level, effect, charges, daily = receipt
    assert item["source_item"] == item["variant_id"]
    assert item["ml"] == item["minimum_level"] == level
    assert item["slot"] == "Off Hand"
    matching = [affix for affix in item["affixes"]
                if affix["name"] in (effect, effect + " clicky")]
    assert len(matching) == 1
    affix = matching[0]
    assert affix == {"name": effect, "type": "Bool", "value": "1", "eligible": True,
                     "charges": charges, "recharge_per_day": daily}
    assert affix["eligible"] is True
    assert type(affix["charges"]) is int and type(affix["recharge_per_day"]) is int
    return affix


def test_passive_shield_charge_receipts_reject_drift():
    from unittest import TestCase

    hosts = {item["variant_id"]: item for item in _load()["items"]
             if item["variant_id"] in _PASSIVE_SHIELD_CHARGES}
    assert hosts.keys() == _PASSIVE_SHIELD_CHARGES.keys()
    for host in hosts.values():
        affix = _verified_passive_charge_affix(host)
        assert _verified_passive_charge_affix(dict(host, variant_id="Other shield")) is None
        for field in ("ml", "minimum_level", "source_item", "slot"):
            with TestCase().assertRaises(AssertionError):
                _verified_passive_charge_affix(dict(host, **{field: None}))
        for change in ({"charges": 1}, {"recharge_per_day": 0}, {"name": affix["name"] + " clicky"},
                       {"type": "Enhancement"}, {"value": "5"}, {"activation": "clicky"}):
            with TestCase().assertRaises(AssertionError):
                _verified_passive_charge_affix(dict(host, affixes=[dict(affix, **change)]))
        for effects in ([], [affix, affix]):
            with TestCase().assertRaises(AssertionError):
                _verified_passive_charge_affix(dict(host, affixes=effects))


# #1432 — the old priority is an alternate lookup only on these reviewed receipts.
_CHARGED_ABSORPTION = {
    "Legendary Shield of Reflecting": (31, "Off Hand", "Absorb Petrification", 5, 5, "passive"),
    "Dream of the Worldshaper": (11, "Cloak", "Spell Absorption", 5, 1, "passive"),
    "Legendary Dream of the Worldshaper": (35, "Cloak", "Spell Absorption", 20, 5, "passive"),
    "Crystalline Gauntlets": (29, "Gloves", "Spell Absorption", 20, 10, "passive"),
    "Demogorgon's Reign": (35, "Trinket", "Curse Absorption", 10, 10, "unspecified"),
    "Epic Phiarlan Mirror Cloak": (20, "Cloak", "Spell Absorption", 5, 1, "passive"),
    "Legendary Phiarlan Mirror Cloak": (30, "Cloak", "Spell Absorption", 20, 5, "passive"),
    "Jeweled Cloak (level 13)": (13, "Cloak", "Spell Absorption", 5, 5, "passive"),
    "Jeweled Cloak (level 14)": (14, "Cloak", "Spell Absorption", 8, 8, "passive"),
    "Jeweled Cloak (level 23)": (23, "Cloak", "Spell Absorption", 20, 10, "passive"),
    "Jeweled Cloak (level 23) [End chest]": (23, "Cloak", "Spell Absorption", 20, 10, "passive"),
    "Jeweled Cloak (level 23) [Chain end reward]": (23, "Cloak", "Spell Absorption", 20, 10, "passive"),
    "Jeweled Cloak (level 24)": (24, "Cloak", "Spell Absorption", 20, 10, "passive"),
    "Jeweled Cloak (level 25)": (25, "Cloak", "Spell Absorption", 25, 10, "passive"),
    "The Two-Headed Platinum Piece": (29, "Trinket", "Spell Absorption", 50, 10, "passive"),
    "Mantle of the Worldshaper": (5, "Cloak", "Spell Absorption", 5, 1, "passive"),
}


def _verified_absorption_affix(item):
    name = item["variant_id"]
    if name not in _CHARGED_ABSORPTION:
        return None
    level, slot, effect, charges, daily, mode = _CHARGED_ABSORPTION[name]
    assert item["source_item"] == name and item["slot"] == slot
    assert item["ml"] == item["minimum_level"] == level
    affix, = [a for a in item["affixes"] if a["name"] in (effect, effect + " clicky")]
    assert affix == dict(name=effect, type="Bool", value="1", eligible=True, charges=charges,
                         recharge_per_day=daily, activation=mode, legacy_clicky=True)
    assert affix["legacy_clicky"] is True and affix["eligible"] is True
    assert type(affix["charges"]) is int and type(affix["recharge_per_day"]) is int
    return affix


def test_no_legacy_affix_keys_at_rest():
    """Every item affix carries only native keys; no stat/bonus_type/unit."""
    data = _load()
    items = data["items"]
    # 9108 = 9045 + the 63 wiki-sourced ML36 augments (#260), re-ratified 2026-08-12.
    #
    # #374/U4 — re-ratified 9108 -> 9110. The whole delta is upstream's scraper
    # moving its ROSTER (raw item records 8188 -> 8190); nothing in this repo's
    # pipeline changed how many variants an item yields. Attributed name by name,
    # and each of the 26 moved items yields exactly one variant, so the built
    # delta equals the raw delta:
    #
    #   +14  7 new `Flame Blade (level N)` tiers, and 7 items that upstream
    #        RENAMED into the existing `… of the Oozing Hunger` family
    #        (`… of Doublestrike N` -> `… of the Oozing Hunger`)
    #   -12  the 8 `… of Doublestrike N` names those renames vacated, the
    #        de-duplicated `Legendary Dart of the Oozing Hunger of the Oozing
    #        Hunger`, and 3 retired names (`Allegiance (historic)`,
    #        `Legendary Sceptre`, `Potent 49 Sceptre`)
    #   ----
    #    +2  net
    #
    # The Oozing Hunger renames are a rename, not a loss: every Legendary tier of
    # that family was already in the roster before the refresh.
    # #631 — re-ratified 9110 -> 9191. PLUS 81, and every one is an Epic (ML 20)
    # Lunar/Solar gem the upstream crafting dump does not carry: the wiki lists 103
    # gem families at three tiers, upstream had 103 Heroic, 103 Legendary and 17
    # Epic, and current upstream master carries the same 17 — so this is a hole, not
    # a stale snapshot. Unlike the #374 delta above, NOTHING moved upstream; the
    # roster is unchanged at 8,036 and the whole gain is the tier-gap shard.
    #
    # 81 rather than 86: three families have no Epic tier on the wiki at all
    # (Lunar Accuracy, Lunar Natural Armor, Solar Enduring), `Solar Gem of Arcana`
    # has no upstream record at any tier to derive a shape from, and `Lunar Gem of
    # Weapon Damage` is deliberately excluded — its Heroic value disagrees with the
    # wiki, so it failed the cross-check that validates every other Epic value.
    # #640 — 9,194: +3, the `Solar Gem of Arcana` family. Upstream carries it at NO
    # tier, so unlike #631's Epic-only gap this adds a whole family rather than a
    # missing tier of an existing one.
    # 397c673 — 9208 not 9194: the refreshed snapshot adds 60 genuinely new items
    # (20 Terror of the Demon Lords raid + 40 others) and renames 60 more; one
    # upstream placeholder (`Leaves of the Forest`, the family index page) is
    # dropped in build_dataset, hence 9209 - 1.
    # c36b45e (#871) — 9225: +13 gear-planner records (8050 -> 8063), all U81.4
    # Night Revels / Lahar arrivals, plus their extra variants.
    # #879 — 9249: +24 `[Upgraded]` twins of the Stormreaver / Black Abbot raid
    # items (src/upgraded_items.py); Litany of the Dead's upgrade changes no stat.
    # #874 — 9255: +6, the ML32/36 Spectral Great Axe / Great Crossbow / Warhammer
    # from the interim wiki supplement (src/wiki_supplement.py) while upstream is down.
    # #901 — 9173: -82, the whole #631/#640 tier-gap shard retired. Every one of its
    # Epic (ML 20) Lunar/Solar gems is a red link in the ML20 column of the wiki's
    # Lunar_and_Solar_Gems tables, which the page defines as "not yet released".
    assert len(items) == 9232, f"expected 9232 items, saw {len(items)}"
    gems = [it for it in items
            if "(Epic)" in (it.get("source_item") or "")
            and (it.get("source_item", "").startswith("Lunar Gem")
                 or it.get("source_item", "").startswith("Solar Gem"))]
    # #901 — 17: exactly the released Epic gems (the wiki's blue links), all upstream.
    assert len(gems) == 17, (
        f"expected 17 Epic Lunar/Solar gems (upstream's, the released set), saw "
        f"{len(gems)} — a coincidental count from an unrelated cause would satisfy "
        "the total alone.")
    # the +2 is those 26 items and nothing else — a coincidental +2 from an
    # unrelated cause would satisfy the count alone.
    by_name = {it.get("source_item") for it in items}
    for name in ("Flame Blade (level 1)", "Flame Blade (level 30)",
                 "Buckler of the Oozing Hunger", "Sceptre of the Oozing Hunger"):
        assert name in by_name, name
    for name in ("Buckler of Doublestrike 4", "Legendary Sceptre",
                 "Potent 49 Sceptre", "Allegiance (historic)",
                 "Legendary Dart of the Oozing Hunger of the Oozing Hunger"):
        assert name not in by_name, name
    assert _CHARGED_ABSORPTION.keys() <= by_name
    offenders = []
    extra = set()
    for it in items:
        passive_charge_affix = _verified_passive_charge_affix(it)
        absorption = _verified_absorption_affix(it)
        for a in it.get("affixes") or []:
            keys = set(a.keys())
            if keys & _LEGACY_AFFIX_KEYS:
                offenders.append((it.get("source_item"), sorted(keys)))
            allowed = _ALLOWED_AFFIX_KEYS
            if "stack_group" in a:
                group, value = {
                    "War Wizard's Amulet": ("Greater Elemental Spell Power", "100"),
                    "War Wizard's Bracers": ("Elemental Spell Power", "50"),
                }[it["variant_id"]]
                assert a == dict(name="Wizardry", type=None, value=value, eligible=True, stack_group=group)
                allowed = allowed | {"stack_group"}
            if a is absorption:
                allowed = allowed | {"charges", "recharge_per_day", "activation", "legacy_clicky"}
            if a is passive_charge_affix:
                allowed = allowed | {"charges", "recharge_per_day"}
            if (a.get("name") == "Absorb Enchantment Spells" and it["variant_id"] in {
                    "Battered Phiarlan Shield (angular)", "Battered Phiarlan Shield (round)",
                    "Enhanced Phiarlan Veil Shield (angular)", "Enhanced Phiarlan Veil Shield (round)"}):
                assert (a.get("charges"), a.get("recharge_per_day")) == (5, 5)
                allowed = allowed | {"charges", "recharge_per_day"}
            if it.get("acquisition_origin") and a.get("name") in {"Spell Absorption", "Spell Absorption clicky"}:
                base = it.get("acquisition_base", it["variant_id"])
                charges = {"Jeweled Cloak (level 12)": (5, 5), "Jeweled Cloak (level 23)": (20, 10)}
                assert (a.get("charges"), a.get("recharge_per_day")) == charges[base]
                allowed = allowed | {"charges", "recharge_per_day"}
            extra |= keys - allowed
    assert not offenders, f"{len(offenders)} item(s) still carry legacy affix keys: {offenders[:5]}"
    assert not extra, f"unexpected non-native affix keys at rest: {sorted(extra)}"


# --------------------------------------------------------------- R12: provenance at rest
#
# An expansion turns one enchantment the player sees engraved on the item into
# several concrete affixes the solver can match. Every build-time expansion
# family stamps the originating name under `via` so a consumer can collapse the
# group back to the one line the item bears — and the stamp has to SURVIVE, past
# `src/variants.py`'s affix rebuild and past `build_dataset._native_affix`.
# Spell focus alone escaped the first of those only because it expands after it.
#
# The two browser-side families (bare Sheltering, boolean composites) expand at
# load time in `web/dataset.js` and so are absent here by construction; they are
# covered by `tests/dataset.test.js`.

_EXPANSION_FAMILIES_AT_REST = {
    # family -> a predicate over the `via` string it stamps
    "spell focus": lambda s: s.endswith("Spell Focus Mastery") or s.endswith("Spell Focus"),
    "umbrella": lambda s: s.endswith("Well Rounded") or s.endswith("All Ability Scores"),
    "parrying": lambda s: s == "Parrying",
    "speed": lambda s: s == "Speed",
    "heightened awareness": lambda s: s == "Heightened Awareness",
    # #249 — the compound absorptions stamp at BIRTH rather than by retrofit, so
    # this entry is the only thing that would catch the stamp being dropped on the
    # newest family. Bare, like parrying and speed: the wiki's visible cell reads
    # "Fire and Cold Absorption +22%" with the bonus type only in the tooltip.
    "compound absorption": lambda s: s in (
        "Fire and Cold Absorption", "Electricity and Acid Absorption",
        "Elemental Absorption"),
}


def test_every_build_time_expansion_family_stamps_provenance_at_rest():
    data = _load()
    seen = {name: 0 for name in _EXPANSION_FAMILIES_AT_REST}
    for it in data["items"]:
        for a in it.get("affixes") or []:
            label = a.get("via")
            if not label:
                continue
            for name, matches in _EXPANSION_FAMILIES_AT_REST.items():
                if matches(label):
                    seen[name] += 1
    missing = sorted(n for n, count in seen.items() if count == 0)
    assert not missing, (
        "these expansion families ship no provenance stamp at rest — the key was "
        f"dropped between the expansion and the built dataset: {missing} (counts: {seen})")


def test_a_native_school_specific_affix_carries_no_provenance():
    """Presence of `via` is what tells an expanded affix from a native one. A
    school focus the item really bears must claim no originating enchantment,
    or the discriminator is worthless."""
    data = _load()
    natives = 0
    for it in data["items"]:
        for a in it.get("affixes") or []:
            if a.get("name") == "Necromancy Focus" and not a.get("via"):
                natives += 1
    assert natives > 0, ("no unstamped native Necromancy Focus affix remains — either "
                         "the dataset changed or the stamp is being applied to natives")


def test_ophaels_cincture_abilities_are_seal_only():
    """Ophael's ability scores are the single-pick 'Sealed in Undeath' pool, NOT flat
    affixes. The prior gap-fill wrongly appended all 18 Undeath seal outcomes as
    all-apply affixes, so a solve credited +15/+7/+3 to EVERY ability score
    (fixed 2026-08-02: the gap-fill was a misread of the seal pool)."""
    data = _load()
    oph = next((it for it in data["items"] if (it.get("source_item") or "") == "Ophael's Cincture"), None)
    assert oph is not None, "Ophael's Cincture must be present in the dataset"
    abilities = {"Strength", "Constitution", "Dexterity", "Intelligence", "Wisdom", "Charisma"}
    have = {(a.get("name"), a.get("type"), str(a.get("value"))) for a in oph.get("affixes") or []}
    leaked = [a for a in have if a[0] in abilities]
    assert not leaked, f"ability scores must come from the seal, not flat affixes: {leaked}"
    # Deception/Seeker (gear-planner native) still present.
    assert ("Seeker", "Enhancement", "15") in have, "native Seeker +15 must remain"
    assert ("Deception", "Enhancement", "12") in have, "native Deception +12 must remain"
    # The single-pick 'Sealed in Undeath' slot (the real source of the ability bonus).
    assert any(s.get("seal_type") == "Undeath" for s in oph.get("seal_slots") or []), \
        "Ophael must keep its 'Sealed in Undeath' single-pick slot"


def test_stacking_equivalence_collapse_embedded():
    """The dataset carries the curated stacking-equivalence map the solver installs."""
    data = _load()
    equiv = data["metadata"].get("stacking_equivalence") or {}
    assert equiv.get("Insight Natural") == "Insight", \
        "Insight Natural must bucket as Insight (stacking-equivalence collapse)"
    assert equiv.get("Primal Natural") == "Primal", \
        "Primal Natural must bucket as Primal (stacking-equivalence collapse)"


# --------------------------------------------------------------- U6: synonym-collision gate
#
# Upstream folds distinct game mechanics under one affix name via its
# affix-synonyms table (`Speed` <- `Striding` is the one that produced #154:
# Striding grants movement only, the Speed enchantment also grants melee/ranged
# attack speed, and collapsing them lost the attack-speed half). The gate diffs
# the vendored upstream table against a frozen registry so a future re-import
# that changes a fold fails the build instead of silently re-merging mechanics.

def test_affix_synonyms_frozen_matches_upstream():
    """The frozen registry matches the vendored upstream table (no drift at rest)."""
    checked = vocabulary.check_affix_synonyms(
        vocabulary.load_live_affix_synonyms(),
        vocabulary._load(vocabulary.AFFIX_SYNONYMS_REGISTRY_PATH))
    assert checked > 0, "gate must validate at least one mapping"


def test_affix_synonyms_registry_records_the_speed_fold():
    """The Speed <- Striding fold is frozen — the case the gate exists to have caught."""
    frozen = vocabulary._load(vocabulary.AFFIX_SYNONYMS_REGISTRY_PATH)
    syns = {e["name"]: set(e["synonyms"]) for e in frozen["affix_synonyms"]}
    assert "Striding" in syns.get("Speed", set()), \
        "Speed <- Striding must be frozen; it is the fold that produced #154"


def test_affix_synonyms_gate_flags_added_mapping():
    """A synonym upstream did not fold before fails the build, naming both sides."""
    frozen = vocabulary._load(vocabulary.AFFIX_SYNONYMS_REGISTRY_PATH)
    live = [dict(e, synonyms=list(e["synonyms"])) for e in frozen["affix_synonyms"]]
    live[0]["synonyms"].append("Zzz Invented Stat")
    try:
        vocabulary.check_affix_synonyms(live, frozen)
    except vocabulary.IntegrityError as exc:
        assert "Zzz Invented Stat" in str(exc) and live[0]["name"] in str(exc), \
            f"message must name both sides of the fold, got: {exc}"
    else:
        raise AssertionError("an added synonym must raise IntegrityError")


def test_affix_synonyms_gate_flags_removed_mapping():
    """A synonym upstream stopped folding fails the build."""
    frozen = vocabulary._load(vocabulary.AFFIX_SYNONYMS_REGISTRY_PATH)
    live = [dict(e, synonyms=list(e["synonyms"])) for e in frozen["affix_synonyms"]]
    dropped = live[0]["synonyms"].pop()
    try:
        vocabulary.check_affix_synonyms(live, frozen)
    except vocabulary.IntegrityError as exc:
        assert dropped in str(exc), f"message must name the removed synonym, got: {exc}"
    else:
        raise AssertionError("a removed synonym must raise IntegrityError")


def test_affix_synonyms_gate_flags_repointed_synonym():
    """A synonym re-pointed to a different canonical name fails the build.

    The nastiest shape: the mapping count is unchanged, so a count-only check
    would pass while the mechanic quietly moved under a different stat.
    """
    frozen = vocabulary._load(vocabulary.AFFIX_SYNONYMS_REGISTRY_PATH)
    live = [dict(e, synonyms=list(e["synonyms"])) for e in frozen["affix_synonyms"]]
    moved = live[0]["synonyms"].pop()
    live[1]["synonyms"].append(moved)
    try:
        vocabulary.check_affix_synonyms(live, frozen)
    except vocabulary.IntegrityError as exc:
        assert moved in str(exc), f"message must name the re-pointed synonym, got: {exc}"
    else:
        raise AssertionError("a re-pointed synonym must raise IntegrityError")


def test_reflecting_shields_reject_wrong_revision_ordinal_or_ownership():
    from copy import deepcopy
    from unittest import TestCase
    from src import harvest_meta, wiki_armor_effects as effects

    meta = harvest_meta.load()["records"]
    raw = json.loads((effects.SHARD.parent / "raw/gearplanner_items.json").read_bytes())
    old = dict(name="Absorb Petrification clicky", type="Bool", value=1)
    assert raw[5038]["name"] == "Legendary Shield of Reflecting" and raw[5038]["affixes"] == []
    hosts = []
    for name, ml, rev, guard in (
        ("Shield of Reflecting", 10, 634637, "Stone Prison Guard"),
        ("Legendary Shield of Reflecting", 31, 632848, "Legendary Stone Guard"),
    ):
        assert meta[name]["revid"] == rev
        hosts.append(dict(name=name, ml=ml, slot="Off Hand", type="Large shields",
                          url="/page/Item:" + name.replace(" ", "_"),
                          affixes=[dict(name=k) for k in ("Armor Class", "Enhancement Bonus (Armor)",
                                                         "Parrying", "Physical Sheltering")]
                          + [old.copy(), dict(name=guard)]))
    pristine = deepcopy(hosts)
    effects.correct_reflecting_absorption(hosts, meta)
    for host in hosts:
        assert host["affixes"][4] == dict(old, name="Absorb Petrification")
    for host in pristine:
        name = host["name"]
        with TestCase().assertRaises(ValueError):
            effects.correct_reflecting_absorption(deepcopy(pristine), {**meta, name: dict(meta[name], revid=0)})
        affixes = host["affixes"]
        for change in (dict(ml=0), dict(slot="Ring"), dict(type="Small shields"), dict(url="other"),
                       dict(affixes=affixes + [old]), dict(affixes=affixes[:3] + affixes[4:5] + affixes[3:4] + affixes[5:]),
                       dict(affixes=[*affixes[:4], dict(old, type="Enhancement"), affixes[5]]),
                       dict(affixes=[*affixes[:4], dict(old, value=5), affixes[5]])):
            changed = [dict(r, **change) if r["name"] == name else r for r in pristine]
            with TestCase().assertRaises(ValueError):
                effects.correct_reflecting_absorption(deepcopy(changed), meta)
