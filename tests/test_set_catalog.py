"""Tests for src.set_catalog — the enriched-gear set-definition catalog (U1)."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import set_catalog as SC
from src import set_parser


def _catalog():
    return SC.load_catalog()


def test_canonical_normalizes_set_infix_only():
    assert SC.canonical("Adherent of the Mists Set (Legendary)") == "Adherent of the Mists (Legendary)"
    assert SC.canonical("Dread Stalker Set") == "Dread Stalker"
    # tier prefixes are NOT stripped — genuine tiers stay distinct
    assert SC.canonical("Legendary Flamecleansed Fury") == "Legendary Flamecleansed Fury"
    assert SC.canonical("The Legendary Dread Isle's Curse") == "The Legendary Dread Isle's Curse"


def test_catalog_def_round_trips_through_set_parser():
    cat = _catalog()
    entry = cat["The Legendary Dread Isle's Curse"]["set_bonus"]
    assert entry and entry["set"] == "The Legendary Dread Isle's Curse"
    parsed = set_parser.parse_set_bonuses([entry])
    tier = next(t for t in parsed if t["pieces_required"] == 5)
    stats = {(a["stat"], a["bonus_type"], a["value"]) for a in tier["affixes"]}
    # from sets.json: Profane Melee Power +15, Ranged Power +15, Universal Spell Power +25 ...
    assert ("Melee Power", "Profane", 15) in stats
    assert ("Ranged Power", "Profane", 15) in stats
    assert not tier["flagged"], f"no clause should flag for a clean set: {tier['flagged']}"


def test_adamancy_luck_round_trips_from_the_real_catalog():
    # Source: Template:Named item sets rev 723530, rechecked 2026-11-01.
    entry = _catalog()["Unbreakable Adamancy"]
    assert entry["set_bonus"] is not None, entry["flagged"]
    assert entry["flagged"] == []
    tiers = set_parser.parse_set_bonuses([entry["set_bonus"]])
    assert len(tiers) == 1
    tier = tiers[0]
    assert tier["pieces_required"] == 2
    assert tier["flagged"] == []
    assert [(a["stat"], a["bonus_type"], a["value"], a["unit"])
            for a in tier["affixes"]] == [("Sheltering", "Luck", 5, "flat")]


def test_wiki_adamancy_survives_missing_and_conflicting_planner_definitions():
    name = "Unbreakable Adamancy"
    planner = SC.load_raw()
    assert name not in planner
    expected = SC.catalog_from_raw(planner)[name]
    assert expected["set_bonus"]["wiki_url"].endswith("oldid=723530")
    assert "DDO Wiki" in expected["set_bonus"]["source"]
    wrong = [{"threshold": 1, "affixes": [{"name": "Strength", "type": "Artifact", "value": 99}]}]
    for key in (name, name + " Set"):
        assert SC.catalog_from_raw({key: wrong})[name] == expected


def test_unknown_bonus_type_is_flagged_not_minted():
    # The provenance gate (KTD5): an unknown type must be flagged, never folded into
    # the stat as a bogus 'Deflection bonus to Armor Class'.
    text, reason = SC._clause({"name": "Armor Class", "type": "Deflection", "value": "10"})
    assert text is None and "unknown bonus type" in reason
    # a Bool proc flags (not a magnitude)
    text2, reason2 = SC._clause({"name": "Acid", "type": "Bool", "value": 1})
    assert text2 is None and "proc/flag" in reason2
    # a known type renders
    text3, _ = SC._clause({"name": "Melee Power", "type": "Profane", "value": "15"})
    assert text3 == "+15 Profane bonus to Melee Power"


def test_percent_untyped_and_signed_rendering():
    # Percent stats ("Stat (%)") render as +N% Stat and parse to unit=pct on the real stat.
    text, _ = SC._clause({"name": "Armor Class (%)", "type": "Artifact", "value": "15"})
    assert text == "+15% Artifact bonus to Armor Class"
    parsed, flagged = set_parser.parse_piece_text(text)
    assert not flagged and parsed[0]["stat"] == "Armor Class" and parsed[0]["unit"] == "pct"
    # "Untyped" is the catalog's no-type marker -> rendered untyped, not flagged.
    text2, reason2 = SC._clause({"name": "Doublestrike", "type": "Untyped", "value": "5"})
    assert text2 == "+5 bonus to Doublestrike" and reason2 is None
    # negative values keep their sign
    text3, _ = SC._clause({"name": "Threat", "type": "Enhancement", "value": -5})
    assert text3 == "-5 bonus to Threat"


def test_definition_for_resolves_name_drift_against_catalog():
    # The base seed was purged (U7); all defs come from the gear-planner catalog.
    # The " Set" infix drift still canonicalizes into the catalog def.
    base = {}
    cat = _catalog()
    d = SC.definition_for("Adherent of the Mists Set (Legendary)", base, cat)
    assert d is not None
    assert d["set"] == "Adherent of the Mists (Legendary)"


def test_definition_for_none_for_unknown_set():
    base = {}  # base seed purged (U7)
    cat = _catalog()
    assert SC.definition_for("Unknown novelty set", base, cat) is None


def test_reconciliation_audit_flags_unresolvable_and_passes_real_data():
    cat = _catalog()
    base = {}
    # An enriched set name that resolves to no def anywhere (and isn't known-undefined) flags.
    problems = SC.reconciliation_audit(base, cat, ["Totally Nonexistent Cabal (Legendary)"])
    assert any(p["canonical"] == "Totally Nonexistent Cabal (Legendary)" for p in problems)
    # The real Adherent " Set" drift canonicalizes into a catalog def -> NOT flagged.
    assert SC.reconciliation_audit(base, cat, ["Adherent of the Mists Set (Legendary)"]) == []
    # The Wiki category capitalization resolves to the catalog identity.
    assert SC.reconciliation_audit(base, cat, ["Legendary Cooking By the Book"]) == []


def test_parse_rate_reports_applied_and_membership_only():
    cat = _catalog()
    cat["Unknown novelty set"] = {"set_bonus": None, "flagged": []}
    r = SC.parse_rate(cat, ["The Legendary Dread Isle's Curse", "Unknown novelty set"])
    assert r["sets_with_applied_affixes"] >= 1
    assert "Unknown novelty set" in r["membership_only_sets"]


# ---------------------------------------------------------------------------
# #374 — the sets channel is only reachable on the RAW catalog.
# ---------------------------------------------------------------------------

def test_374_load_raw_exposes_the_affix_dicts_that_load_catalog_synthesizes_away():
    """`load_catalog` renders `piece_bonuses` TEXT, so a pipeline rename applied to
    its output finds no `affixes` list and is a permanent silent no-op. The remaining
    planner affixes are reachable only here."""
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
    from src import name_corrections

    raw = SC.load_raw()
    expected = [affix for tiers in raw.values() for tier in tiers for affix in tier["affixes"]]
    assert expected
    assert sorted(map(id, name_corrections._iter_affix_dicts(raw))) == sorted(map(id, expected))
    assert list(name_corrections._iter_affix_dicts(SC.load_catalog())) == []


def test_374_catalog_from_raw_reads_the_corrected_raw_not_the_file():
    # The Mountainskin grants are Wiki-owned. Nullification still exercises the
    # legacy-to-canonical conversion on a real remaining raw set.
    import sys as _sys, os as _os
    _sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
    import json as _json
    with open(_os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))),
                            "data", "seed", "compendium",
                            "affix_name_corrections.json"), encoding="utf-8") as fh:
        probe = next(c["source_name"] for c in _json.load(fh)["corrections"]
                     if c["canonical_name"] == "Nullification")

    raw = SC.load_raw()
    hits = 0
    for tiers in raw.values():
        for tier in tiers:
            for a in tier.get("affixes") or []:
                if a.get("name") == probe:
                    a["name"] = "Renamed In Memory"
                    hits += 1
    assert hits, f"{probe!r} occurs nowhere in the raw sets — the fixture mutated nothing"
    text = " ".join(t for e in SC.catalog_from_raw(raw).values() if e["set_bonus"]
                    for t in e["set_bonus"]["piece_bonuses"].values())
    assert "Renamed In Memory" in text
    assert f"bonus to {probe}" not in text
    # `load_catalog` still reads the file, so it is unaffected.
    fresh = " ".join(t for e in SC.load_catalog().values() if e["set_bonus"]
                     for t in e["set_bonus"]["piece_bonuses"].values())
    assert "Renamed In Memory" not in fresh
    assert f"bonus to {probe}" in fresh


def test_captain_and_griffon_tiers_are_independent_of_planner():
    # These names are canonical catalog keys. Source item memberships retain " Set".
    for name, value, stat in [("Captain's", 1, "Strength"), ("Epic Captain's", 2, "Strength"),
                              ("Griffon", 1, "Constitution"), ("Epic Griffon", 2, "Constitution")]:
        assert name + " Set" not in SC.load_raw()
        forged = [{"threshold": 1, "affixes": [{"name": "Dexterity", "type": "Quality", "value": "99"}]}]
        entry = SC.catalog_from_raw({name + " Set": forged})[name]
        assert entry == SC.catalog_from_raw({})[name]
        assert entry["set_bonus"]["piece_bonuses"] == {"2 Pieces": f"+{value} Quality bonus to {stat}"}
        assert "723530" in entry["set_bonus"]["wiki_url"]


def test_physical_planner_remainder_has_no_wiki_or_augment_owned_definitions():
    with open(SC.CATALOG_PATH, encoding="utf-8") as fh:
        physical = json.load(fh)
    assert physical
    assert physical == SC.load_raw()


def test_companion_only_tiers_are_defined_without_player_affix_credit():
    names = ["Deadly Diabolist", "Epic Deadly Diabolist", "Legendary Deadly Diabolist"]
    coverage = SC.parse_rate(SC.catalog_from_raw({}), names)
    assert coverage["sets_total"] == 3
    assert coverage["sets_with_applied_affixes"] == coverage["affixes_applied"] == 0
    assert coverage["membership_only_sets"] == []


def test_wiki_flag_only_sets_keep_every_effect_as_a_non_scoring_threshold():
    wiki = SC.load_wiki_definitions()
    catalog = SC.catalog_from_raw({})
    for name, thresholds in {
        "Corsair's Cunning": [2, 3], "Pain and Suffering": [2],
        "One with the Swarm": [2], "Ravager": [2], "Wild Mage": [2],
    }.items():
        effects = wiki[name]["non_scoring_effects"]
        assert wiki[name]["wiki_url"].endswith("oldid=739434")
        assert [effect["pieces"] for effect in effects] == thresholds
        assert catalog[name]["set_bonus"] is None
        assert [(flag["threshold"], flag["affix"]) for flag in catalog[name]["flagged"]] == [
            (effect["pieces"], {"name": effect["text"], "type": "Bool", "value": 1}) for effect in effects]
        assert name not in SC.load_raw()


def test_korthos_receipts_preserve_corrected_two_piece_channels():
    cat = _catalog()
    for name, expected, revisions in (
        ("Arcane Mind", "+24 Equipment bonus to Potency", ("628287", "628288")),
        ("Devoted Heart", "+36 Equipment bonus to Devotion", ("629456", "629457")),
    ):
        entry = cat[name]["set_bonus"]
        assert entry["piece_bonuses"] == {"2 Pieces": expected}
        assert "Universal Spell Power" not in str(entry["piece_bonuses"])
        assert "required_items" not in entry
        assert entry["wiki_url"].endswith("oldid=739434")
        assert all(rev in entry["source"] for rev in revisions)


def test_two_piece_member_receipts_preserve_charges_crit_and_conditional_stoneskin():
    catalog = _catalog()
    for name, first, second, grant in (
        ("Archmage", 634111, 668589, "+1 Artifact bonus to Universal Spell Lore"),
        ("Dragonmark Heir", 629613, 629614, "+2 bonus to Greater Dragonmark Charges"),
        ("Exorcist of the Silver Flame", 628238, 628239, "+3 bonus to Turn Undead Charge"),
        ("Spell Singer", 634703, 634704, "+2 bonus to Bard Song Charge"),
        ("Mountainskin", 628739, 689051, "+30 Artifact bonus to Corrosion; +6 Artifact bonus to Acid Lore"),
    ):
        entry = catalog[name]["set_bonus"]
        assert entry["piece_bonuses"] == {"2 Pieces": grant}
        assert all(str(rev) in entry["source"] for rev in (first, second))
        assert entry["wiki_url"].endswith("oldid=" + str(first))
        assert "Stoneskin" not in str(entry["piece_bonuses"])
    flags = catalog["Mountainskin"]["flagged"]
    assert [(flag["threshold"], flag["affix"]) for flag in flags] == [
        (2, {"name": "When struck, you will occasionally have the Stoneskin spell cast on you.", "type": "Bool", "value": 1})
    ]


def test_henshin_two_piece_damage_remains_a_non_scoring_flag():
    entry = _catalog()["Henshin Mystic"]
    assert entry["set_bonus"] is None
    flags = [(r["threshold"], r["affix"]) for r in entry["flagged"]]
    assert flags == [(2, {"type": "Bool", "value": 1, "name":
                          "1d6 Fire Damage per Attack, extra damage is also applied to glancing blows"})]
    assert "Henshin Mystic" not in SC.load_raw()


def test_red_fens_conditional_tiers_use_verified_member_receipts_without_planner():
    wiki = SC.load_wiki_definitions()
    catalog = SC.catalog_from_raw({})
    for name, revisions in {
        "Epic Siren's Ward": (667962, 630430), "Legendary Siren's Ward": (632938, 632939),
        "Vulkoor's Cunning": (633676, 634272, 684173),
        "Epic Vulkoor's Cunning": (630256, 630327), "Legendary Vulkoor's Cunning": (632637, 632764),
    }.items():
        assert name not in SC.load_raw()
        assert wiki[name]["wiki_url"].endswith("oldid=739434")
        assert all(str(rev) in wiki[name]["source"] for rev in revisions)
        entry = catalog[name]
        assert list(entry["set_bonus"]["piece_bonuses"]) == ["2 Pieces"]
        assert [flag["threshold"] for flag in entry["flagged"]] == [2]
        assert SC.catalog_from_raw({name: [{"threshold": 1, "affixes": []}]})[name] == entry


def test_risk_and_reward_wiki_tooltip_retains_two_piece_non_scoring_effect():
    name = "Risk and Reward"
    definition = SC.load_wiki_definitions()[name]
    entry = SC.catalog_from_raw({})[name]
    assert name not in SC.load_raw()
    assert definition["wiki_url"].endswith("oldid=671158")
    assert "671157" in definition["source"] and "740739" in definition["source"]
    text = ("While both items from this set are equipped, your melee attacks deal an "
            "additional +0.5[W] damage dice. Your attacks also gain a 5% Chance on Hit "
            "to Bluff your target for four seconds. (Bluffed enemies can be affected "
            "by Sneak Attacks even while targeting you.)")
    assert definition["non_scoring_effects"] == [{"pieces": 2, "text": text}]
    assert entry["set_bonus"] is None
    assert [(f["threshold"], f["affix"]) for f in entry["flagged"]] == [
        (2, {"name": text, "type": "Bool", "value": 1})
    ]


def test_heroic_curse_necromancer_two_piece_passive_and_separate_curse():
    name = "Curse Necromancer"
    # Read the physical fallback too. load_raw filters duplicates by design.
    with open(SC.CATALOG_PATH, encoding="utf-8") as source:
        raw = {SC.canonical(k) for k in json.load(source)}
    assert name not in raw and "Curse Necromancer (Legendary)" in raw
    entry = SC.catalog_from_raw({})[name]
    assert entry["set_bonus"] == {
        "set": name, "type": "set",
        "source": "DDO Wiki: Cursed Skull revision 690850 and Cursekeeper revision 629275",
        "wiki_url": "https://ddowiki.com/index.php?title=Item:Cursed_Skull&oldid=690850",
        "piece_bonuses": {"2 Pieces": "+5 Artifact bonus to Negative Amplification"},
    }
    text = ("Whenever you cast a Negative or Poison spell, you have a chance to apply a "
            "stack of Dreadful Curse, reducing the enemy's Fortitude by 1. This can stack "
            "up to 3 times, and each stack lasts 30 seconds.")
    assert [(f["threshold"], f["affix"]) for f in entry["flagged"]] == [
        (2, {"name": text, "type": "Bool", "value": 1})
    ]
