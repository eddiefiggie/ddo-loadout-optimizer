"""#227 — wiki-sourced affix NAME corrections and their two stale guards.

The rename is what makes `Enhanced Ki` rankable at all: the picker canonicalizes a
typed name, but the solver matches item affixes by name, so a canonical the data
does not carry scores zero. The guards are what keep the rename from rotting —
one fires when the source name disappears upstream, the other when the canonical
name arrives upstream natively. These tests prove both fire.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import name_corrections  # noqa: E402
from src import vocabulary  # noqa: E402

SHARD = os.path.join(ROOT, "data", "seed", "compendium", "affix_name_corrections.json")
ALIASES = os.path.join(ROOT, "data", "seed", "compendium", "affix_aliases.json")


def _rec(name, affixes):
    return {"name": name, "affixes": affixes}


def _corr(source="Ki", canonical="Enhanced Ki"):
    return {"source_name": source, "canonical_name": canonical}


def _raises(exc, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc as e:
        return e
    raise AssertionError(f"expected {exc.__name__}, nothing raised")


# --------------------------------------------------------------------- rename

def test_the_rename_applies_to_every_occurrence():
    records = [
        _rec("Icewalkers", [{"name": "Ki", "value": "1"}]),
        _rec("Legendary Icewalkers", [{"name": "Ki", "value": "5"}]),
    ]
    cov = name_corrections.apply(records, [_corr()])
    assert [r["affixes"][0]["name"] for r in records] == ["Enhanced Ki", "Enhanced Ki"]
    assert cov == {"names_corrected": 1, "affixes_renamed": 2, "hit_names": ["Ki"]}


def test_the_rename_preserves_the_value_and_the_absent_type():
    records = [_rec("Legendary Icewalkers", [{"name": "Ki", "value": "5"}])]
    name_corrections.apply(records, [_corr()])
    affix = records[0]["affixes"][0]
    assert affix["value"] == "5"
    assert "type" not in affix


def test_other_affixes_are_untouched():
    records = [_rec("Legendary Icewalkers", [
        {"name": "Ki", "value": "5"},
        {"name": "Superior Reinforced Fists", "type": "Bool", "value": 1},
    ])]
    name_corrections.apply(records, [_corr()])
    assert records[0]["affixes"][1]["name"] == "Superior Reinforced Fists"


def test_the_rename_reaches_an_untyped_affix_AND_SO_DOES_THE_GATE_NOW():
    # This used to pin the opposite: `vocabulary.iter_affixes` required
    # name+type+value together, so it yielded an untyped affix not at all, and the
    # assertion here was `== []`. The rename deliberately did not inherit that
    # blindness — which is the only reason this enchantment was reachable.
    #
    # #229 closed the gap at the source, so the walk now sees it too. Both halves
    # are asserted together on purpose: the rename must keep working, AND the gate
    # must no longer be the one place that cannot see what the rename can.
    records = [_rec("Icewalkers", [{"name": "Ki", "value": "1"}])]
    assert [a["name"] for a in vocabulary.iter_affixes(records)] == ["Ki"], \
        "the registry gate's walk must see an untyped affix (#229)"
    name_corrections.apply(records, [_corr()])
    assert records[0]["affixes"][0]["name"] == "Enhanced Ki"


def test_an_item_named_like_the_source_affix_is_not_renamed():
    # An item record carries a `name` too. Matching on the key alone renamed the
    # 8,188 item names alongside the affixes, so a future correction whose source
    # collides with an item name would silently rewrite items.
    records = [_rec("Ki", [{"name": "Ki", "value": "1"}]),
               _rec("Icewalkers", [{"name": "Ki", "value": "1"}])]
    name_corrections.apply(records, [_corr()])
    assert records[0]["name"] == "Ki", "the ITEM keeps its name"
    assert records[0]["affixes"][0]["name"] == "Enhanced Ki", "the AFFIX is renamed"


def test_an_item_named_like_the_canonical_does_not_trip_the_collision_guard():
    # `present` was built from every dict with a `name`, so an item named like the
    # canonical failed the build claiming gear-planner emits it as an affix.
    records = [_rec("Enhanced Ki", [{"name": "Reinforced Fists", "type": "Bool", "value": 1}]),
               _rec("Icewalkers", [{"name": "Ki", "value": "1"}]),
               _rec("Moonrise Bracers", [{"name": "Ki", "value": "3"}])]
    cov = name_corrections.apply(records, [_corr()])
    assert cov["affixes_renamed"] == 2
    assert records[0]["name"] == "Enhanced Ki"


def test_the_real_roster_yields_only_affixes_never_item_records():
    records = vocabulary._load(vocabulary.ITEMS_PATH)
    yielded = list(name_corrections._iter_affix_dicts(records))
    assert yielded, "refuses to inspect nothing"
    assert not any("slot" in d or "affixes" in d for d in yielded), \
        "an item record must never be treated as an affix"


def test_no_corrections_is_a_no_op():
    records = [_rec("Icewalkers", [{"name": "Ki", "value": "1"}])]
    cov = name_corrections.apply(records, [])
    assert records[0]["affixes"][0]["name"] == "Ki"
    assert cov == {"names_corrected": 0, "affixes_renamed": 0}


def test_a_missing_shard_loads_empty():
    assert name_corrections.load(os.path.join(ROOT, "does", "not", "exist.json")) == []


# ---------------------------------------------------------------------- guards

def test_guard_fires_when_the_source_name_is_gone_from_EVERY_channel():
    """#376 moved this guard, it did not remove it.

    Once the family has more than one channel, a per-channel miss is expected —
    an augment-pool name is absent from the item roster by design — so `apply`
    is silent and `assert_all_reached` owns staleness after every channel has
    run. The rot this guards against (a correction nobody applies) is unchanged.
    """
    records = [_rec("Icewalkers", [{"name": "Reinforced Fists", "type": "Bool", "value": 1}])]
    cov = name_corrections.apply(records, [_corr()])      # silent per-channel
    assert cov["affixes_renamed"] == 0 and cov["hit_names"] == []
    err = _raises(SystemExit, name_corrections.assert_all_reached, [_corr()], cov)
    assert "'Ki'" in str(err)
    assert "reached no record in any channel" in str(err)


def test_guard_fires_when_the_canonical_name_arrives_upstream_natively():
    records = [
        _rec("Icewalkers", [{"name": "Ki", "value": "1"}]),
        _rec("Some New Item", [{"name": "Enhanced Ki", "value": "3"}]),
    ]
    err = _raises(SystemExit, name_corrections.apply, records, [_corr()])
    assert "'Enhanced Ki'" in str(err)
    assert "already a native" in str(err)


def test_guard_refuses_to_inspect_zero_records():
    err = _raises(SystemExit, name_corrections.apply, [], [_corr()])
    assert "empty record set" in str(err)


def test_a_malformed_correction_fails_rather_than_being_skipped():
    records = [_rec("Icewalkers", [{"name": "Ki", "value": "1"}])]
    err = _raises(SystemExit, name_corrections.apply, records, [{"source_name": "Ki"}])
    assert "malformed" in str(err)


# ------------------------------------------------------------- shipping shard

def test_the_shipping_shard_renames_ki_and_cites_the_wiki():
    entries = name_corrections.load(SHARD)
    # #376 added a second entry on the AUGMENT channel (False Life (%) ->
    # Conditioning). Assert this one by name rather than by position, so a third
    # entry does not silently re-point the assertion at someone else.
    # #374 added the eleven canon-defence entries (ten spell-power/lore flips plus
    # the helpless-family consolidation), taking the shard to 13.
    # #632 took it to 15 with two entries of a different KIND: evidence-bound
    # merges of `Weighty Asset` and `Holding On` into `Undying`, which the wiki
    # groups with it as one stat. They are asserted separately below; this count
    # covers both kinds, which is why it is not the canon-defence count.
    # #672 — 24. `Spell Intensity` -> `Spell Critical Damage`: the wiki's name for the
    # enchantment the three Solar Gems carry, which five set tiers already stored under
    # the canonical. Not canon defence (upstream did not drift off our canon; we were
    # never on the wiki name here) and not a merge_into_existing (the two names live in
    # #769 — 25. `Spell Saves` -> `Spell Save`: the SET channel's spelling of the
    # enchantment 93 item affixes engrave in the singular. It became rankable only
    # when #769 stopped the Slaver's Set Bonus pool dropping `Slave's Endurance` —
    # those two set tiers are the plural's only carriers in the corpus — and the
    # umbrella detector flagged it immediately. Neither canon defence nor a merge:
    # the canonical is absent from the sets channel, so nothing collapses.
    #
    # 397c673 — 25 -> 30. Five entries arrived with the U81.3 refresh, all folds
    # restoring one bucket that upstream had split, all with ZERO same-item
    # co-occurrence (the rule that separates a spelling from a merge):
    #   `Power Store` -> `Magical Efficiency`, restoring the fold upstream itself
    #     carried until 767a7f7 and dropped at 397c673; both wiki pages define one
    #     mechanic (an Enhancement %% spell-point-cost discount).
    #   `Inherent {Acid,Cold,Electric,Fire} Resistance -` -> the plain resistance
    #     stat. Upstream's T2/T3 (Equipment) pools carry the engraved label with the
    #     magnitude stripped, leaving a trailing " -"; the wiki sentence names the
    #     stat outright ("...provides a +5 Insight bonus to your Acid Resistance").
    assert len(entries) == 25
    e = next(x for x in entries if x["source_name"] == "Ki")
    assert e["source_name"] == "Ki"
    assert e["canonical_name"] == "Enhanced Ki"
    assert e["wiki_url"].endswith("/Enhanced_Ki")
    assert e["evidence"]


def test_every_correction_has_a_matching_alias_so_the_upstream_name_still_resolves():
    # The rename makes the wiki name canonical; without the alias, a player typing
    # the gear-planner name they saw elsewhere would be told it is not a real affix.
    alias_map, _ = vocabulary.load_affix_aliases(ALIASES)
    for e in name_corrections.load(SHARD):
        assert alias_map.get(e["source_name"]) == e["canonical_name"], (
            f"{e['source_name']!r} is renamed but not aliased")


def test_the_shipping_shard_applies_cleanly_to_the_real_roster():
    from src.harvest_meta import load_structural_roster
    records = load_structural_roster(vocabulary.ITEMS_PATH)
    raw_names = {a.get("name") for a in name_corrections._iter_affix_dicts(records)}
    cov = name_corrections.apply(records, name_corrections.load(SHARD))
    # #374/U4 — re-ratified. Pre-refresh only `Ki` had carriers in the ITEM roster
    # (19 affixes): `False Life (%)` was augment-pool-only (#376) and the eleven
    # canon-defence entries were armed by a snapshot this tree had not vendored.
    # The refresh vendors it, so upstream's generic spellings are now IN the roster
    # and twelve of the thirteen corrections fire here. Derived, not hand-counted:
    # the hit set must be exactly the shard entries whose source_name occurs in raw.
    # #632 — 15: the 13 canon-defence renames plus the two merges into `Undying`.
    # #672 — 24. `Spell Intensity` -> `Spell Critical Damage`: the wiki's name for the
    # enchantment the three Solar Gems carry, which five set tiers already stored under
    # the canonical. Not canon defence (upstream did not drift off our canon; we were
    # never on the wiki name here) and not a merge_into_existing (the two names live in
    # #769 — 25. `Spell Saves` -> `Spell Save`: the SET channel's spelling of the
    # enchantment 93 item affixes engrave in the singular. It became rankable only
    # when #769 stopped the Slaver's Set Bonus pool dropping `Slave's Endurance` —
    # those two set tiers are the plural's only carriers in the corpus — and the
    # umbrella detector flagged it immediately. Neither canon defence nor a merge:
    # the canonical is absent from the sets channel, so nothing collapses.
    # 397c673 — 30, which is the SHARD SIZE: `names_corrected` counts declared
    # corrections, not the subset that hit this channel (`hit_names` is that, and
    # it is asserted just below). Of the five new entries only `Power Store` reaches
    # items; the four `Inherent <element> Resistance -` folds are crafting-only,
    # which assert_all_reached covers across channels.
    assert cov["names_corrected"] == 25
    shard = name_corrections.load(SHARD)
    assert cov["hit_names"] == sorted(
        e["source_name"] for e in shard if e["source_name"] in raw_names)
    # `Damage vs. the Helpless` is the one entry with no ITEM-roster carrier — it
    # lives in the sets/crafting channels, the per-channel miss #376 made silent.
    # #672 — `Spell Intensity` joins it: the three Solar Gems it renames live in the
    # crafting/augment channel, so like `Damage vs. the Helpless` it legitimately
    # reaches nothing in the ITEM roster.
    # #769 — `Spell Saves` is the third: it occurs FOUR times in the whole corpus,
    # all of them inside the two `Slave's Endurance` set tiers, so the sets channel
    # is the only one it can reach.
    # 397c673 — the four `Inherent <element> Resistance -` folds join the
    # not-on-the-item-roster set: upstream carries them only in the T2/T3 (Equipment)
    # CRAFTING pools, never on an item. assert_all_reached is what proves they reach
    # a channel at all; a per-channel miss is expected and by design.
    assert set(cov["hit_names"]) == {e["source_name"] for e in shard} - \
        {"Damage vs. the Helpless", "Spell Intensity"}
    # #632 — 1,394: +3, the two `Weighty Asset` carriers (Stone Shoes, Legendary
    # Stone Shoes) and the one `Holding On` carrier (Ward Token), merged into
    # `Undying`. A rename count is the right place to notice a merge reaching more
    # records than its evidence covers, so it is stated as a derived +3 rather than
    # a new total.
    # #615 — 1,420: +26, the cursed-item carriers merged into the five abilities
    # the wiki says each curse penalises. One rename per curse per item.
    # #639 — 1,428: +8, the Mind Drain (4) and Power Drain (4) carriers merged into
    # the spell-point pool they drain.
    # 1428 -> 1440: #649 renames the 12 item records engraved `Undying` onto the
    # mechanic name. (The two `Undying Sapphire` augments are moved by the
    # crafting channel, not this one, so they are not in this count.)
    # 397c673 — 1450, and the +10 is itemised rather than read off the build:
    #   +8  `Power Store`, brand new to the roster (0 -> 8). Upstream dropped its own
    #       fold to `Magical Efficiency`, so our canon rename now does that work.
    #   -1  `Mind Drain` (4 -> 3): the `[Crafted]` collapse cost `Lucid Dreams` its
    #       copy. gap_corrections restores the affix, but AFTER this call.
    #   -1  `Fire Spell Power` (177 -> 176) and -1 `Force Spell Power` (120 -> 119),
    #       both the same collapse.
    #   +1  `Acid Spell Power` (135 -> 136), +1 `Cold Lore` (83 -> 84),
    #       +2  `Negative Spell Power` (153 -> 155), +1 `False Life (%)` (34 -> 35):
    #       new carriers, the last of them `The Prince of Demons`.
    #   ----
    #   +10 net, 1440 -> 1450.
    # c36b45e (#871) — 1454, +4 itemised: +2 `Negative Lore` (92 -> 94) and +2
    #   `Negative Spell Power` (155 -> 157), new carriers in the U81.4 Night Revels
    #   gear. No other source name moved.
    # The Wiki layers restore 11 Cold Lore and three Negative Lore placements after the raw-only census.
    # #1190 moved twelve raw Negative Lore rows to the fixed Equipment receipt layer.
    assert cov["affixes_renamed"] == 1428, cov["affixes_renamed"]
    # whatever the count, no source spelling may survive the pass
    for e in shard:
        assert not any(a.get("name") == e["source_name"]
                       for r in records for a in (r.get("affixes") or [])), e["source_name"]


# ---------------------------------------------------------------------------
# #376 — the augment channel. Both `Solar Gem of Enduring` stones live in the
# augment pool, not the item roster, so a correction can legitimately reach one
# channel and not the other. Per-channel misses became silent; `assert_all_reached`
# is what keeps the family from rotting.
# ---------------------------------------------------------------------------

def test_376_a_per_channel_miss_is_silent_not_fatal():
    """An augment-pool name is absent from the item roster BY DESIGN."""
    corr = [{"source_name": "False Life (%)", "canonical_name": "Legendary Conditioning"}]
    items_only = [{"affixes": [{"name": "Deadly", "type": "Enhancement", "value": 3}]}]
    cov = name_corrections.apply(items_only, corr)   # must not raise
    assert cov["affixes_renamed"] == 0
    assert cov["hit_names"] == []


def test_376_assert_all_reached_fails_when_no_channel_matched():
    corr = [{"source_name": "Nowhere At All", "canonical_name": "X"}]
    empty = {"hit_names": []}
    try:
        name_corrections.assert_all_reached(corr, empty, empty)
    except SystemExit as exc:
        assert "reached no record in any channel" in str(exc)
        assert "Nowhere At All" in str(exc)
    else:
        raise AssertionError("a correction matching no channel must fail the build")


def test_376_assert_all_reached_passes_when_one_channel_matched():
    corr = [{"source_name": "False Life (%)", "canonical_name": "Legendary Conditioning"}]
    name_corrections.assert_all_reached(
        corr, {"hit_names": []}, {"hit_names": ["False Life (%)"]})   # must not raise


def test_376_the_shipped_shard_folds_the_hp_percent_pair():
    """The wiki ruling, pinned: Conditioning and False Life (%) are one mechanic
    (both a Legendary-typed % bonus to Maximum Hit Points), so they must share a
    bucket. Flat False Life is a different enchantment and must NOT be folded."""
    shard = name_corrections.load(SHARD)
    pairs = {(c["source_name"], c["canonical_name"]) for c in shard}
    assert ("False Life (%)", "Legendary Conditioning") in pairs
    assert not any(c["source_name"] == "False Life" for c in shard), \
        "flat False Life is a different enchantment (no percentage variant) — never fold it"


def test_376_the_built_dataset_lands_both_gems_in_the_conditioning_bucket():
    """End-to-end: the correction is only worth anything if it survives the whole
    pipeline. Both Solar Gem of Enduring stones must arrive as Conditioning at type
    Legendary — the same bucket the 34 worn carriers land in — and the upstream
    name must be gone entirely, since a survivor would be an invisible second
    bucket that scores zero against a `Conditioning` priority.
    """
    path = os.path.join(ROOT, "web", "data", "items.json")
    if not os.path.exists(path):
        return
    with open(path) as fh:
        data = json.load(fh)
    survivors = [
        (it.get("variant_id"), a)
        for it in data["items"]
        for a in (it.get("affixes") or [])
        if a.get("name") == "False Life (%)"
    ]
    assert survivors == [], survivors
    gems = {
        it["source_item"]: [(a["name"], a.get("type")) for a in (it.get("affixes") or [])]
        for it in data["items"]
        if str(it.get("source_item", "")).startswith("Solar Gem of Enduring")
    }
    assert len(gems) == 2, gems
    for name, affixes in gems.items():
        assert ("Conditioning", "Legendary") in affixes, (name, affixes)


# ---------------------------------------------------------------------------
# #374 — defending our canon through every channel.
#
# Upstream generalized its affix vocabulary (`Combustion` -> `Fire Spell Power`)
# and we keep ours (KTD1). These tests run against a SYNTHETIC refreshed snapshot:
# the real raw files with our canon flipped to upstream's spelling, exactly the
# state U4 will vendor. The pre-refresh tree cannot exercise the renames any other
# way — every one of them is correctly inert against today's data.
# ---------------------------------------------------------------------------

from src import crafting_catalog  # noqa: E402
from src import set_catalog  # noqa: E402
from src.affix_parser import BONUS_TYPES, _split_type  # noqa: E402

# The flip upstream made, measured against its master on 2026-08-18.
FLIPPED = {
    "Combustion": "Fire Spell Power",
    "Devotion": "Positive Spell Power",
    "Nullification": "Negative Spell Power",
    "Glaciation": "Cold Spell Power",
    "Impulse": "Force Spell Power",
    "Magnetism": "Electric Spell Power",
    "Resonance": "Sonic Spell Power",
    "Corrosion": "Acid Spell Power",
    "Void Lore": "Negative Lore",
    "Ice Lore": "Cold Lore",
    "Damage to helpless enemies": "Damage vs. the Helpless",
}


def _flip(obj):
    """Rewrite every affix name in a raw structure to upstream's spelling."""
    for a in name_corrections._iter_affix_dicts(obj):
        nm = a.get("name")
        if nm in FLIPPED:
            a["name"] = FLIPPED[nm]
    return obj


def _names(obj):
    return [a.get("name") for a in name_corrections._iter_affix_dicts(obj)]


def _shard():
    return name_corrections.load(SHARD)


def test_374_the_shard_declares_thirteen_and_marks_the_canon_defence():
    entries = _shard()
    # #632 — 15, not 13. The shard now carries two KINDS of correction and the
    # distinction is asserted below rather than folded into one number:
    #   13  upstream-spelling corrections (#374 canon defence) — our canon is the
    #       in-game name and upstream drifted off it.
    #    2  evidence-bound MERGES — `Weighty Asset` and `Holding On` are separate
    #       enchantments the wiki says grant one stat, renamed into `Undying` so
    #       they share its bucket instead of summing beside it. They carry
    #       `merge_into_existing`, cite the page, and are NOT canon defence.
    # #672 — 24. `Spell Intensity` -> `Spell Critical Damage`: the wiki's name for the
    # enchantment the three Solar Gems carry, which five set tiers already stored under
    # the canonical. Not canon defence (upstream did not drift off our canon; we were
    # never on the wiki name here) and not a merge_into_existing (the two names live in
    # #769 — 25. `Spell Saves` -> `Spell Save`: the SET channel's spelling of the
    # enchantment 93 item affixes engrave in the singular. It became rankable only
    # when #769 stopped the Slaver's Set Bonus pool dropping `Slave's Endurance` —
    # those two set tiers are the plural's only carriers in the corpus — and the
    # umbrella detector flagged it immediately. Neither canon defence nor a merge:
    # the canonical is absent from the sets channel, so nothing collapses.
    assert len(entries) == 25
    merges = [e for e in entries if e.get("merge_into_existing")]
    # #649 added `Undying` itself, so the three unconsciousness sources are all
    # merges now rather than two merges into a native third.
    # 397c673 — 15: all five new entries are merges (`Power Store` and the four
    # `Inherent <element> Resistance -` folds), each restoring one bucket upstream
    # had split and each carrying the wiki evidence the merge path requires.
    assert len(merges) == 11, [e["source_name"] for e in merges]
    # 397c673 — an entry can now be BOTH, and three are. `merge_into_existing` says
    # the canonical was native when the entry was written; `canon_defense` says
    # upstream has since stopped emitting it. Those are claims about different
    # moments, and the refresh made both true of the `Unconsciousness Range` trio:
    # upstream carried the canonical in its crafting dump at 767a7f7 (3 occurrences,
    # which is why they were written as merges) and carries it nowhere at 397c673
    # while still emitting all three variants. The merge flag is kept and is
    # currently inert — it re-applies the moment upstream reintroduces the canonical.
    BOTH_MERGE_AND_DEFENCE = {"Weighty Asset", "Holding On", "Undying", "Mind Drain"}
    for m in merges:
        assert m.get("evidence"), f"{m['source_name']}: a merge must cite its wiki evidence"
        if m["source_name"] in BOTH_MERGE_AND_DEFENCE:
            assert m.get("canon_defense") and m.get("canon_defense_note"), (
                f"{m['source_name']}: declared both a merge and a canon defence, so it must "
                "record WHY the canonical stopped being native")
            continue
        assert not m.get("canon_defense"), (
            f"{m['source_name']} is a merge, not canon defence — upstream is not "
            "misspelling our canon, it is keeping two names the game treats as one")
    defence = [e for e in entries if e.get("canon_defense")]
    # #374/U4 — re-ratified 11 -> 13, and the marker assertion inverted.
    #
    # The shard size did NOT move; what moved is how many of its entries are canon
    # defence. The two pre-#374 entries (`Ki`, `False Life (%)`) were plain wiki-name
    # corrections against names upstream still emitted natively. The refresh flipped
    # both into the same hazard as the other eleven — upstream stopped emitting
    # `Enhanced Ki` (typing `Ki` instead, 0 -> 20 gate-visible) and folded
    # `Legendary Conditioning` away into `False Life (%)` (34 -> 0) — so they now
    # carry `canon_defense` on their own merits, and `armed_canon_variants()` arms
    # all thirteen. See docs/reports/2026-08-18-gear-planner-canon-migration.md §6.1.
    #
    # 397c673 — 13 -> 16. Upstream stopped emitting `Unconsciousness Range`
    # entirely (3 occurrences in the 767a7f7 crafting dump, 0 at 397c673) while
    # still emitting all three variants, so the `Weighty Asset` / `Holding On` /
    # `Undying` renames stopped being tidy-ups and became load-bearing canon
    # defences. `armed_canon_variants()` arms all sixteen.
    assert len(defence) == 17, [e["source_name"] for e in defence]
    # Spring supplied the last raw structured occurrence of this spelling.
    assert [e["source_name"] for e in defence if name_corrections.is_pending(e)] == [
        "Damage vs. the Helpless"]
    # `Force Lore` must NOT be declared: it has zero occurrences in refreshed raw,
    # so a correction for it would be a rename nobody applies. `Kinetic Lore`
    # survives natively.
    assert "Force Lore" not in {e["source_name"] for e in entries}
    # The two pre-#374 entries are still present, by name — the count above cannot
    # tell a re-pointed entry from a new one.
    assert {"Ki", "False Life (%)"} <= {e["source_name"] for e in entries}


def test_374_every_canonical_survives_split_type_with_a_stat_left():
    """`_split_type` peels a leading bonus-type word — a canonical whose first word
    is a bonus type and which is one word long would be peeled to `stat=""`, minting
    a nameless affix. Checked per canonical, never in aggregate."""
    canonicals = {e["canonical_name"] for e in _shard()}
    # #632 — `Undying` joins as the target of the two merges. It is the only
    # canonical in this shard that ALREADY existed natively (14 records), which is
    # exactly what makes those entries merges rather than renames, and why they
    # carry `merge_into_existing` to pass the collision guard deliberately.
    # #615 — the five ability scores join as merge targets. `Curse of Foolishness`
    # and its siblings are not stats; the wiki's `Cursed` page rules each a "-1
    # Penalty" to a named ability, so each merges into that ability and the
    # engraved curse name rides on `via`. Every one of these already existed
    # natively, which is what makes them merges.
    ABILITY_MERGES = {"Strength", "Dexterity", "Intelligence", "Wisdom", "Charisma"}
    # #639 — the spell-point pool joins as a merge target twice, in its two units.
    # `Mind Drain` is -5% of max SP and `Power Drain` is -30 flat, and flat/percent
    # are deliberately distinct stats, so they land in different canonicals rather
    # than one. Both already existed natively, which is what makes them merges.
    SP_MERGES = {"Wizardry", "Maximum Spell Points (%)"}
    # #649 — `Unconsciousness Range` replaces `Undying` here, and it is the one
    # canonical in this set that did NOT already exist natively: it is the wiki's
    # name for the mechanic rather than any enchantment's, coined precisely so it
    # cannot be mistaken for one of the four sources feeding it. The three
    # engraved names all merge into it, so all three still carry
    # `merge_into_existing` and all three still stamp `via`.
    # #672 — `Spell Critical Damage` is the wiki's name for the Solar Gem enchantment
    # gear-planner engraves `Spell Intensity`. It already existed natively in the SETS
    # channel, which is the point of the fold: five set tiers and three gems now share
    # one bucket instead of summing at the same bonus type.
    # #769 — `Spell Save` is the wiki's title for the enchantment the SETS channel
    # spells `Spell Saves` (the singular is where `Spell Save` redirects, and 93 item
    # affixes engrave it). The mirror image of `Spell Critical Damage` above: there the
    # canonical pre-existed in the sets channel, here it pre-exists in the items
    # channel, so neither entry is a merge — each rename lands a channel's lone
    # spelling onto the name every other channel already uses.
    # 397c673 adds `Magical Efficiency` (the Power Store refold) and the four plain
    # elemental resistances (the `Inherent <element> Resistance -` folds).
    assert canonicals == (set(FLIPPED) | {"Enhanced Ki", "Legendary Conditioning",
                                          "Unconsciousness Range", "Spell Critical Damage",
                                          "Magical Efficiency"}
                          | ABILITY_MERGES | SP_MERGES), sorted(canonicals)
    for e in _shard():
        canonical = e["canonical_name"]
        btype, stat = _split_type(canonical)
        assert stat, f"{canonical!r} peels to an empty stat"
        if canonical == "Legendary Conditioning":
            # The one deliberate peel: legendary_fold owns this name and the
            # `Legendary` type is the point of it.
            assert (btype, stat) == ("Legendary", "Conditioning")
        else:
            assert stat == canonical, (canonical, btype, stat)
            assert canonical.split()[0] not in BONUS_TYPES


# --- per-channel reach: never asserted in aggregate --------------------------

def test_374_the_items_channel_renames_every_flipped_name():
    from src.harvest_meta import load_structural_roster
    # #1471 moved the last raw Negative Lore into a Wiki receipt. Exercise
    # the same restored item input as the build and the end-to-end test below.
    items = _flip(load_structural_roster(vocabulary.ITEMS_PATH))
    before = set(_names(items)) & set(FLIPPED.values())
    assert before, "the synthetic refreshed items must carry upstream's spelling"
    name_corrections.apply(items, _shard())
    after = set(_names(items)) & set(FLIPPED.values())
    assert after == set(), sorted(after)
    restored = set(_names(items)) & set(FLIPPED)
    assert restored == {c for c, u in FLIPPED.items() if u in before}


def test_374_the_crafting_channel_renames_every_flipped_name():
    """Retained raw recipes still need the crafting-channel name correction.

    Wiki-owned Viktranium and Weapon Claw rows supply canonical names directly.
    Eight Weapon Claw spell-power aliases no longer reach this correction.
    """
    crafting = _flip(crafting_catalog.load_catalog())
    before = [n for n in _names(crafting) if n in set(FLIPPED.values())]
    assert len(before) == 160, len(before)
    cov = name_corrections.apply(crafting, _shard())
    assert [n for n in _names(crafting) if n in set(FLIPPED.values())] == []
    assert cov["affixes_renamed"] == 172  # Also includes twelve other corrections from the shard.


def test_374_the_augment_pool_inherits_the_crafting_rename():
    """One call at the catalog load point covers every pool derived from it — the
    augment pool is asserted on its own records, not on the catalog it came from."""
    crafting = _flip(crafting_catalog.load_catalog())
    name_corrections.apply(crafting, _shard())
    pool = crafting_catalog.augment_pool_records(crafting)
    survivors = [n for n in _names(pool) if n in set(FLIPPED.values())]
    assert survivors == [], sorted(set(survivors))
    assert any(n in FLIPPED for n in _names(pool)), "the augment pool must carry canon"


def test_374_the_dino_pool_inherits_the_crafting_rename():
    from src import dino as dino_mod
    from src import dino_native
    crafting = _flip(crafting_catalog.load_catalog())
    name_corrections.apply(crafting, _shard())
    blanks, inserts, sets_, cov = dino_mod.build_dino(
        dino_native.native_dino_seed(), crafting)
    for label, pool in (("inserts", inserts), ("dino_sets", sets_), ("blanks", blanks)):
        stats = [a.get("stat") for r in pool for a in (r.get("affixes") or [])]
        stats += [n for n in _names(pool)]
        assert not (set(stats) & set(FLIPPED.values())), (
            label, sorted(set(stats) & set(FLIPPED.values())))


def test_374_the_sets_channel_renames_every_flipped_name():
    """Protected-name occurrences in the remaining planner definitions. Applied to the
    RAW catalog — `load_catalog` returns synthesized TEXT, so a rename on its output
    would be a permanent no-op (the seam the first design missed)."""
    raw = _flip(set_catalog.load_raw())
    before = [n for n in _names(raw) if n in set(FLIPPED.values())]
    assert before, "the remaining planner catalog must exercise the rename"
    coverage = name_corrections.apply(raw, _shard())
    assert coverage["affixes_renamed"] >= len(before)
    assert [n for n in _names(raw) if n in set(FLIPPED.values())] == []
    # And the rename reaches the synthesized text every downstream consumer reads.
    catalog = set_catalog.catalog_from_raw(raw)
    text = " || ".join(
        t for entry in catalog.values() if entry.get("set_bonus")
        for t in entry["set_bonus"]["piece_bonuses"].values())
    assert "Combustion" in text
    for upstream in FLIPPED.values():
        assert upstream not in text, upstream


# --- the staleness / honesty guards ------------------------------------------

def test_374_a_pending_entry_is_exempt_from_the_reached_guard():
    """A canon-defence entry is written one unit before the data that arms it, so
    it reaches nothing by construction. Without the exemption the build dies on a
    correction that is right and simply early."""
    pending = {"source_name": "Fire Spell Power", "canonical_name": "Combustion",
               "pending_upstream": True, "pending_reason": "armed by the U4 refresh"}
    name_corrections.assert_all_reached([pending], {"hit_names": []})  # must not raise
    live = dict(pending)
    live.pop("pending_upstream")
    try:
        name_corrections.assert_all_reached([live], {"hit_names": []})
    except SystemExit as e:
        assert "reached no record in any channel" in str(e)
    else:
        raise AssertionError("a non-pending entry reaching nothing must fail")


def test_374_a_pending_entry_without_a_reason_fails():
    bare = {"source_name": "Fire Spell Power", "canonical_name": "Combustion",
            "pending_upstream": True}
    try:
        name_corrections.assert_all_reached([bare], {"hit_names": ["Fire Spell Power"]})
    except SystemExit as e:
        assert "without a pending_reason" in str(e)
    else:
        raise AssertionError("an unexplained exemption must fail")


def test_374_assert_canon_defense_fails_when_an_armed_variant_has_no_live_rename():
    """The `a fourteenth arrived upstream` event a hand-list would miss."""
    try:
        name_corrections.assert_canon_defense(
            _shard(), {"Vitality": "False Life"})
    except SystemExit as e:
        assert "'Vitality' is ARMED upstream" in str(e)
        assert "score zero" in str(e)
    else:
        raise AssertionError("an armed variant with no live rename must fail")


def test_374_assert_canon_defense_fails_when_a_live_defence_is_not_armed():
    live = [{"source_name": "Fire Spell Power", "canonical_name": "Combustion",
             "canon_defense": True}]
    try:
        name_corrections.assert_canon_defense(live, {})
    except SystemExit as e:
        assert "declares a live canon_defense but the raw data does not arm it" in str(e)
    else:
        raise AssertionError("an inert live defence must fail")


def test_374_assert_canon_defense_fires_when_a_landed_entry_keeps_its_marker():
    """The exemption is self-retiring: once the refresh arms an entry, the marker
    must go in the same commit or the build is red.

    #374/U4 — the fixture was read off the shipped shard, which carried the marker
    on every canon-defence entry pre-refresh. The refresh armed all thirteen and
    this very guard forced every marker off, so the scenario is now constructed by
    putting one marker BACK. Same claim, and strictly stronger as a regression
    test: it no longer depends on a transient state of the file, and it proves the
    guard would have caught U4 landing the data while leaving a marker behind.
    """
    shard = _shard()
    assert not name_corrections.is_pending(next(e for e in shard if e["source_name"] == "Fire Spell Power"))
    relapsed = [dict(e, pending_upstream=True,
                     pending_reason="marker left behind by a landed refresh")
                if e["source_name"] == "Fire Spell Power" else e
                for e in shard]
    assert name_corrections.is_pending(
        next(e for e in relapsed if e["source_name"] == "Fire Spell Power"))
    try:
        name_corrections.assert_canon_defense(
            relapsed, {"Fire Spell Power": "Combustion"})
    except SystemExit as e:
        assert "'Fire Spell Power' is ARMED upstream" in str(e)
    else:
        raise AssertionError("a landed pending entry must fail until retired")


def test_374_assert_canon_defense_passes_on_the_refreshed_tree():
    """Was `…_on_the_pre_refresh_tree`, where both sides were empty: nothing armed,
    no defence claiming to be live. U4 vendored the snapshot that arms the flips, so
    the guard now has to hold with both sides POPULATED and equal — the direction it
    was actually written to defend, and no longer a vacuous pass. It is also not
    vacuous in the other sense: the four tests above show it firing both ways.
    """
    armed = vocabulary.armed_canon_variants()
    # 397c673 — 16: the three `Unconsciousness Range` renames armed when upstream
    # stopped emitting our canonical. See the sibling shard test for the evidence.
    assert len(armed) == 16 and "Damage vs. the Helpless" not in armed, armed
    name_corrections.assert_canon_defense(_shard(), armed)
    # the equality is real, checked from the declared side too
    declared = {c["source_name"] for c in _shard()
                if c.get("canon_defense") and not name_corrections.is_pending(c)}
    assert declared == set(armed), {"declared_only": declared - set(armed),
                                    "armed_only": set(armed) - declared}


def test_374_the_real_shard_applies_cleanly_to_a_synthetic_refreshed_snapshot():
    """End-to-end honesty: with the refresh vendored, every one of the eleven
    canon-defence entries reaches a channel, so `assert_all_reached` would pass on
    its own merits rather than on the pending exemption."""
    shard = _shard()
    from src.harvest_meta import load_structural_roster
    # Simulate the spelling refresh after Wiki-owned occurrences are restored.
    items = _flip(load_structural_roster(vocabulary.ITEMS_PATH))
    crafting = _flip(crafting_catalog.load_catalog())
    sets_raw = _flip(set_catalog.load_raw())
    covs = [name_corrections.apply(o, shard) for o in (items, crafting, sets_raw)]
    reached = set()
    for c in covs:
        reached.update(c["hit_names"])
    missing = set(FLIPPED.values()) - reached
    assert missing == set(), sorted(missing)
    retired = [dict(e, pending_upstream=False) for e in shard]
    # `Ki` and `False Life (%)` live in the item roster / augment pool, which the
    # three catalogs above do not fully cover, so feed their real coverage in.
    name_corrections.assert_all_reached(
        retired, *covs, {"hit_names": ["Ki", "False Life (%)"]})
