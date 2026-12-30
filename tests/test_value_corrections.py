"""#207 — wiki-sourced value corrections and their stale guard.

The guard is the reason this mechanism is safe to have at all: a correction that
silently pins a number over a source that has since moved is how the value being
corrected here went wrong in the first place. These tests prove the guard fires.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import value_corrections  # noqa: E402

SHARD = os.path.join(ROOT, "data", "seed", "compendium", "item_value_corrections.json")

DATASET = os.path.join(ROOT, "web", "data", "items.json")

def _rec(name, affixes):
    return {"name": name, "affixes": affixes}


def _corr(name="Spell Focus Mastery", type_="Equipment", frm="5", to="8"):
    return {"name": name, "type": type_, "from": frm, "to": to}


def test_a_matching_correction_overwrites_the_value():
    records = [_rec("Ring", [{"name": "Spell Focus Mastery", "type": "Equipment", "value": "5"}])]
    cov = value_corrections.apply(records, {"Ring": [_corr()]})
    assert records[0]["affixes"][0]["value"] == "8"
    assert cov == {"items_corrected": 1, "values_changed": 1, "hit_names": ["Ring"]}


def test_other_affixes_on_the_item_are_untouched():
    records = [_rec("Ring", [
        {"name": "Spell Focus Mastery", "type": "Equipment", "value": "5"},
        {"name": "Wizardry", "type": "Insight", "value": "155"},
    ])]
    value_corrections.apply(records, {"Ring": [_corr()]})
    assert records[0]["affixes"][1]["value"] == "155"


def test_a_different_bonus_type_is_not_corrected():
    # Sacred Spell Focus Mastery is a separate affix and must not be swept up.
    records = [_rec("Ring", [{"name": "Spell Focus Mastery", "type": "Sacred", "value": "3"}])]
    try:
        value_corrections.apply(records, {"Ring": [_corr()]})
    except SystemExit:
        pass          # correct: no Equipment-typed affix to correct
    assert records[0]["affixes"][0]["value"] == "3"


def test_stale_from_value_fails_the_build():
    """The load-bearing guard: upstream moved, so the correction must be re-verified."""
    records = [_rec("Ring", [{"name": "Spell Focus Mastery", "type": "Equipment", "value": "7"}])]
    try:
        value_corrections.apply(records, {"Ring": [_corr(frm="5")]})
    except SystemExit as e:
        assert "re-verify" in str(e), str(e)
        assert records[0]["affixes"][0]["value"] == "7", "nothing was written on a stale entry"
        return
    raise AssertionError("a stale `from` value must fail the build, not pin a number over it")


def test_a_vanished_affix_fails_the_build():
    records = [_rec("Ring", [{"name": "Wizardry", "type": "Insight", "value": "155"}])]
    try:
        value_corrections.apply(records, {"Ring": [_corr()]})
    except SystemExit as e:
        assert "no 'Spell Focus Mastery'" in str(e) or "re-verify" in str(e), str(e)
        return
    raise AssertionError("a correction targeting an absent affix must fail the build")


def test_an_item_absent_from_the_roster_is_a_silent_no_op():
    # The roster varies with the harvest; a correction waiting for an item to
    # reappear is not an error.
    records = [_rec("Other", [{"name": "Wizardry", "type": "Insight", "value": "10"}])]
    cov = value_corrections.apply(records, {"Ring": [_corr()]})
    assert cov == {"items_corrected": 0, "values_changed": 0, "hit_names": []}


def test_missing_shard_file_yields_no_corrections():
    assert value_corrections.load(os.path.join(ROOT, "does", "not", "exist.json")) == {}


def test_meta_keys_are_stripped_from_the_shard():
    loaded = value_corrections.load(SHARD)
    assert not any(str(k).startswith("_") for k in loaded)


# --- #374/U4: the shard is retired, and a retirement has to prove itself -------
#
# The 2026-08-18 gear-planner refresh ADOPTED every correction in this shard, so
# the live payload is empty and all 17 entries moved into `_retired_2026_08_18`.
# That is the #207 staleness rule working as designed — the corrections' premise
# was "upstream is wrong", and it stopped being true. The tests below keep the
# coverage that the live entries used to carry by asserting it against the
# retirement block instead, which is now the thing that can silently go wrong:
# retirement is the one exit from this shard that no build guard watches.

def _retired():
    with open(SHARD, encoding="utf-8") as fh:
        return json.load(fh).get("_retired_2026_08_18") or {}


def _retired_entries():
    return _retired().get("entries") or {}


def _raw_affixes(record):
    """The `{name, type, value}` dicts on the NAMED record across all three raw
    channels. Scoped deliberately: a global walk finds some other record carrying
    the corrected number and would wave through a bogus retirement."""
    from src import vocabulary

    def _named(obj):
        out = []
        if isinstance(obj, dict):
            if obj.get("name") == record and "affixes" in obj:
                out.append(obj)
            else:
                for v in obj.values():
                    out += _named(v)
        elif isinstance(obj, list):
            for v in obj:
                out += _named(v)
        return out

    seen = []
    for path in (vocabulary.ITEMS_PATH, vocabulary.CRAFTING_PATH, vocabulary.SETS_PATH):
        seen += [a for r in _named(vocabulary._load(path))
                 for a in vocabulary.iter_affixes(r)]
    return seen


def _flip(name):
    """Our canon -> upstream's spelling, from the shipped canon-defence shard.
    Two retired entries are keyed on a name upstream renamed in the same refresh
    (`Impulse`/`Force Spell Power`, `Corrosion`/`Acid Spell Power`), so the
    adoption check has to look for the value under BOTH spellings."""
    shard = os.path.join(ROOT, "data", "seed", "compendium",
                         "affix_name_corrections.json")
    with open(shard, encoding="utf-8") as fh:
        corr = json.load(fh)["corrections"]
    return {c["canonical_name"]: c["source_name"] for c in corr}.get(name)


def _retyped_to(item, affix):
    """The bonus type a RETIRED `affix_type_corrections` entry moved this affix to,
    if any. `Juiblex's Reign / Acid Absorption` was corrected on both axes and
    upstream adopted both, so the value now lives under the corrected TYPE."""
    path = os.path.join(ROOT, "data", "seed", "compendium",
                        "affix_type_corrections.json")
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    pools = [doc, (doc.get("_retired_2026_08_18") or {}).get("entries") or {}]
    for pool in pools:
        for e in pool.get(item) or []:
            if isinstance(e, dict) and e.get("name") == affix:
                return str(e["to"])
    return None


#: The live corrections in this shard, pinned by NAME rather than by count so a
#: stray entry fails here instead of riding in behind a bumped number. It has
#: already caught one arrival it was meant to (#632's three items).
#:
#: #619 — the eight {{Power Store}} carriers.
LIVE_619 = {
    "Cormyrian Green Dragonhide Armor", "Cormyrian Green Dragonplate Armor",
    "Cormyrian Green Dragonscale Armor", "Cormyrian Green Dragonscale Docent",
    "Cormyrian Green Dragonscale Robe", "Green Dragonscale Bracers",
    "Legendary Green Dragonscale Bracers", "Staff of the Petitioner",
}
#: #632 — the three carriers whose unconsciousness-range magnitude was Bool-flattened.
#: `Weighty Asset` (+100) and `Holding On` (+40) are stated on the wiki's Unconscious
#: page, which also groups them with `Undying` as one stat — hence the merge.
LIVE_632 = {"Stone Shoes", "Legendary Stone Shoes", "Ward Token"}
#: #615 — the cursed-item carriers. The wiki's `Cursed` page rules each `Curse of
#: X` a "-1 Penalty" to a named ability, so these 19 items carry a real signed
#: penalty where they carried an unrankable `Bool | 1`.
LIVE_615 = {
    "-1 Quarterstaff of Lesser Halfling Bane",
    "Accomplice",
    "Amulet of the Brute",
    "Black Lace Blindfold",
    "Brawn's Spirits",
    "Epic Black Lace Blindfold",
    "Epic Brawn's Spirits",
    "Epic Linen Wraps",
    "Epic Ring of Baphomet",
    "Epic Stinkpelt's Hide",
    "Girdle of Giants' Brawn (level 14)",
    "Legendary Brawn's Spirits",
    "Legendary Ring of Baphomet",
    "Legendary Stinkpelt's Hide",
    "Linen Wraps",
    "Piledriver",
    "Ring of Baphomet",
    "Stinkpelt's Hide",
    "Tchurvul's Kukri",
}
#: #639 — the two recoverable drawbacks. `Mind Drain` is -5% of max spell points;
#: `Power Drain` is -30 flat. Upstream already separates the beneficial reading by
#: name (`Power Drain clicky` on Vile Blasphemy), so the merge cannot collide with it.
LIVE_639 = {
    "Baphomet's Reign",
    "Clouded Dreams",
    "Fleshshaper's Brigandine",
    "Fleshshaper's Docent",
    "Infused Chaos Docent",
    "Infused Chaosrobe",
    "Legendary Lucid Dreams",
    "Lucid Dreams",
}
#: #879 — the `[Upgraded]` twin of a #619 carrier. A correction is keyed on the
#: record name; the upgrade leaves Power Store alone, so the evidence is #619's.
LIVE_879 = {"Staff of the Petitioner [Upgraded]"}
LIVE_1192 = {
    'Arcane Shard',
    'Blood-Red Lenses',
    'Blurfingered Gloves',
    'Conduit of the Arcane',
    'Defiled Reliquary Blessed Sceptre',
    'Defiled Reliquary Booming Sceptre',
    'Defiled Reliquary Burning Sceptre',
    'Defiled Reliquary Caustic Sceptre',
    'Defiled Reliquary Deathly Sceptre',
    'Defiled Reliquary Freezing Sceptre',
    'Defiled Reliquary Gleaming Sceptre',
    'Defiled Reliquary Kinetic Sceptre',
    'Defiled Reliquary Mending Sceptre',
    'Defiled Reliquary Shocking Sceptre',
    'Disordered Vision',
    'Dusk Lenses',
    'Epic Ornamented Dagger (legacy) (level 20)',
    'Epic Ornamented Dagger (legacy) (level 24)',
    'Epic Ring of the Red Abishai',
    "Epic Shaman's Beads",
    'Epic Staff of Arcane Power',
    'Epic Vulkoorim Dervish Robe',
    'Gloves of the Glacier',
    'Greater Cunning Trinket',
    'Helm of the Artblade',
    'Legendary Blurfingered Gloves',
    'Legendary Conduit of the Arcane',
    'Legendary Defiled Reliquary Blessed Sceptre',
    'Legendary Defiled Reliquary Booming Sceptre',
    'Legendary Defiled Reliquary Burning Sceptre',
    'Legendary Defiled Reliquary Caustic Sceptre',
    'Legendary Defiled Reliquary Deathly Sceptre',
    'Legendary Defiled Reliquary Freezing Sceptre',
    'Legendary Defiled Reliquary Gleaming Sceptre',
    'Legendary Defiled Reliquary Kinetic Sceptre',
    'Legendary Defiled Reliquary Mending Sceptre',
    'Legendary Defiled Reliquary Shocking Sceptre',
    'Legendary Dusk Lenses',
    'Legendary Gloves of the Glacier',
    'Legendary Helm of the Artblade',
    'Legendary Ring of the Red Abishai',
    "Legendary Shaman's Beads",
    'Legendary Staff of Arcane Power',
    'Legendary Storm Signet',
    "Legendary Vizeran's Band",
    'Legendary Vulkoorim Dervish Robe',
    'Mantle of the Deep',
    'Plume of Adherence',
    'Ring of the Red Abishai',
    'Storm Signet',
    "Vizeran's Band",
    'Vulkoorim Dervish Robe',
}
LIVE = LIVE_1192 | LIVE_619 | LIVE_632 | LIVE_615 | LIVE_639 | LIVE_879


def test_the_only_live_corrections_are_declared_and_the_retirement_is_on_the_record():
    """The #288 payload is still retired; the shard is no longer empty.

    It WAS empty, and this test asserted exactly that. #619 landed the first live
    corrections since the #288 batch retired — eight items whose `Magical
    Efficiency` magnitude gear-planner cannot read, because {{Power Store}} keeps
    its number in the template body rather than a parameter.

    So the assertion moves from "nothing is live" to "these eight are, by name".
    That keeps what the original was protecting — an unexplained correction
    reappearing — while admitting the one that has its evidence recorded.
    """
    live = set(value_corrections.load(SHARD))
    assert live == LIVE, (
        f"unexpected live correction(s): {sorted(live - LIVE)}; "
        f"missing: {sorted(LIVE - live)}. A live correction needs its own "
        "wiki evidence and its own entry in this set, not a silent arrival.")
    block = _retired()
    assert (block.get("why") or "").strip(), "a retirement with no stated reason"
    assert "767a7f747d0e7d211a702b8c456348e1c36ba699" in (block.get("verified") or ""), \
        "a retirement must name the upstream commit it was verified against"
    assert sum(len(v) for v in _retired_entries().values()) == 17, \
        "all 17 corrections retired together; a partial move loses the evidence"


def test_the_shipped_shard_carries_its_wiki_evidence():
    """Every correction states the rendered tooltip it came from, not just a
    number — asserted over live entries AND retired ones, so retirement cannot be
    used to smuggle an entry past the evidence rule."""
    with open(SHARD, encoding="utf-8") as fh:
        raw = json.load(fh)
    live = [(k, v) for k, v in raw.items() if not str(k).startswith("_")]
    seen = 0
    for item, entries in live + list(_retired_entries().items()):
        for e in entries:
            seen += 1
            for field in ("name", "type", "from", "to", "tooltip", "wiki_url", "verified"):
                assert e.get(field), f"{item}: correction is missing {field!r}"
            assert str(e["to"]) in e["tooltip"], (
                f"{item}: the corrected value {e['to']!r} does not appear in the "
                f"recorded tooltip — the evidence does not support the number")
    # #632 — 28: 17 retired (#288) + 8 live (#619) + 3 live (#632, the two Stone
    # Shoes and Ward Token, whose Bool-flattened magnitudes the Unconscious page states).
    # #615 — 54: 17 retired (#288) + 8 live (#619) + 3 (#632) + 26 (#615, the
    # cursed-item carriers, one entry per curse per item).
    # #639 — 62: +8, the Mind Drain (4) and Power Drain (4) carriers.
    # #879 — 63: +1, the `[Upgraded]` Staff of the Petitioner.
    # Facet of Condensed Power now comes directly from its Wiki item record.
    assert seen == 63 + 52, seen


def test_a_retired_correction_is_one_upstream_actually_adopted():
    """The claim a retirement makes, checked against the data rather than taken on
    the note's word: upstream must now read our corrected `to` value on that exact
    record, and must no longer read the `from` value we were correcting away.

    This is the guard the retirement itself did not have. Its sibling shard
    (`affix_type_corrections.json`) was retired in the same migration with a note
    that justified one of its three entries; the other two were still live. Nothing
    catches that except a per-entry comparison against raw.
    """
    checked = 0
    for item, entries in _retired_entries().items():
        raw = _raw_affixes(item)
        # These exact refreshed values now come from item-specific Wiki receipts.
        lore_sources = {
            "Zuggtmoy's Reign": ("fixed_wards_lore.csv", "Acid Lore", "703584", "/page/Item:Zuggtmoy%27s_Reign"),
            "Fraz-Urb'luu's Reign": ("fixed_equipment_lore.csv", "Kinetic Lore", "703551", "/page/Item:Fraz-Urb%27luu%27s_Reign"),
        }
        if item in lore_sources:
            import csv
            filename, effect, revision, path = lore_sources[item]
            seed = os.path.join(ROOT, "data", "seed", "compendium")
            with open(os.path.join(seed, filename), newline="") as stream:
                receipt, = [r for r in csv.DictReader(stream)
                            if r["catalog_name"] == item and r["effect"] == effect]
            assert receipt["revision"] == revision and receipt["item_path"] == path
            raw.append({"name": receipt["effect"], "type": receipt["bonus_type"], "value": receipt["printed"]})
        assert raw, f"{item}: no such record in the refreshed raw to verify against"
        for e in entries:
            names = {e["name"], _flip(e["name"])} - {None}
            # a correction targets ONE (name, type) pair — `Legendary Argonnessen
            # Eye Band` carries both Equipment and Sacred `Spell Focus Mastery`,
            # so matching on name alone reads the wrong affix.
            types = {str(e["type"]), _retyped_to(item, e["name"])} - {None}
            hits = [a for a in raw if a.get("name") in names
                    and str(a.get("type")) in types]
            assert hits, (item, e["name"], e["type"],
                          "affix vanished upstream — not an adoption")
            values = {str(a.get("value")) for a in hits}
            assert values == {str(e["to"])}, (
                f"{item} / {e['name']} / {e['type']}: retired on the premise that "
                f"upstream adopted {e['to']!r}, but raw reads {sorted(values)}. A "
                f"correction upstream has not adopted is still live and must not "
                f"be retired")
            checked += 1
    assert checked == 17, checked


def test_the_288_batch_is_retired_intact_and_still_names_no_verified_unchanged_item():
    """The #288 U81 Reign pull-back batch, re-ratified onto the retirement block.

    Same two claims as before — the seven drifted Reigns each carry their exact
    entry count, and the artifacts verified as matching the wiki carry none — so
    a retirement that quietly drops or invents an item is still caught.
    """
    entries = _retired_entries()
    reigns = {"Orcus' Reign": 1, "Juiblex's Reign": 3, "Demogorgon's Reign": 2,
              "Fraz-Urb'luu's Reign": 4, "Zuggtmoy's Reign": 4,
              "Lolth's Reign": 1, "Graz'zt's Reign": 1}
    for item, n in reigns.items():
        assert len(entries.get(item) or []) == n, (item, len(entries.get(item) or []))
    # Verified-and-unchanged artifacts must NOT carry entries: Baphomet's and
    # Yeenoghu's Reigns match the wiki, as do all six ML32 Unholy Defiler
    # artifacts (swept 2026-08-13).
    for item in ("Baphomet's Reign", "Yeenoghu's Reign", "Beltstrap of Forbidden Tomes",
                 "Blade-Barbed Bandolier", "Buckle of Assimilation",
                 "Desolation Spectacles", "Eyes of Defilement", "Misery Monocle"):
        assert item not in entries, f"{item} was verified unchanged — no entry belongs"


def test_the_argonnessen_correction_is_the_one_we_verified():
    """Re-ratified onto the retirement block: the entry is unchanged, it has simply
    moved, and the wiki value it established (Equipment Spell Focus Mastery 8) is
    what upstream now ships natively."""
    entry = _retired_entries()["Legendary Argonnessen Eye Band"][0]
    assert (entry["name"], entry["type"], entry["from"], entry["to"]) == (
        "Spell Focus Mastery", "Equipment", "5", "8")
    assert [a for a in _raw_affixes("Legendary Argonnessen Eye Band")
            if a.get("name") == "Spell Focus Mastery"
            and a.get("type") == "Equipment" and str(a.get("value")) == "8"]


def test_the_built_reigns_score_the_wiki_values():
    path = os.path.join(os.path.dirname(__file__), "..", "web", "data", "items.json")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as fh:
        items = {i["variant_id"]: i for i in json.load(fh)["items"]}

    def aff(item, name, type_):
        return next(a for a in items[item]["affixes"]
                    if a["name"] == name and a["type"] == type_)

    assert aff("Orcus' Reign", "Necromancy Focus", "Insight")["value"] == "8"
    # The gap entry: the pull-back ADDED Quality False Life +15 to Orcus.
    assert aff("Orcus' Reign", "False Life", "Quality")["value"] == "15"
    # ... and rebuilding is idempotent about it: exactly one such affix.
    assert sum(1 for a in items["Orcus' Reign"]["affixes"]
               if a["name"] == "False Life") == 1
    assert aff("Juiblex's Reign", "Sheltering", "Insight")["value"] == "21"
    assert aff("Juiblex's Reign", "False Life", "Profane")["value"] == "56"
    # Value AND type corrected, in that order (16->15 at Enhancement, then
    # Enhancement->Insight): the tooltip states an Insight bonus.
    assert aff("Juiblex's Reign", "Acid Absorption", "Insight")["value"] == "15"
    assert not any(a["name"] == "Acid Absorption" and a["type"] == "Enhancement"
                   for a in items["Juiblex's Reign"]["affixes"])
    assert aff("Demogorgon's Reign", "Fortification", "Insight")["value"] == "87"
    # #192 — the corrected Command +8 lands BEFORE the Command expansion, so it
    # surfaces as six Competence skill affixes (and a Hide penalty) carrying the
    # engraved name on `via`; the folded `Command` affix no longer exists.
    umd = aff("Fraz-Urb'luu's Reign", "Use Magic Device", "Competence")
    assert umd["value"] == "8" and umd.get("via") == "Command"
    assert not any(a["name"] == "Command" for a in items["Fraz-Urb'luu's Reign"]["affixes"])
    assert aff("Fraz-Urb'luu's Reign", "Evocation Focus", "Equipment")["value"] == "16"
    assert aff("Zuggtmoy's Reign", "Corrosion", "Quality")["value"] == "43"
    assert aff("Lolth's Reign", "Sheltering", "Insight")["value"] == "21"
    assert aff("Graz'zt's Reign", "Armor Class", "Natural")["value"] == "16"
    # Demogorgon's Potency 31->30 lands pre-expansion, so it surfaces as the ten
    # element spellpowers at the corrected value (#290 interaction).
    assert aff("Demogorgon's Reign", "Nullification", "Quality")["value"] == "30"
    # The verified-unchanged control pair really is unchanged.
    assert aff("Baphomet's Reign", "Sheltering", "Quality")["value"] == "11"
    assert aff("Yeenoghu's Reign", "Deadly", "Quality")["value"] == "4"


# ---- #861 — the augment channel, and the any-channel guard --------------------------

def test_an_entry_reaching_no_channel_fails_the_build():
    """Per-channel absence is a no-op by design; absence from EVERY channel is a
    renamed or dropped record, and must not pin nothing in silence."""
    items = value_corrections.apply([_rec("Other", [])], {"Ring": [_corr()]})
    augs = value_corrections.apply([_rec("Gem", [])], {"Ring": [_corr()]})
    try:
        value_corrections.assert_all_reached({"Ring": [_corr()]}, items, augs)
    except SystemExit as e:
        assert "'Ring'" in str(e)
    else:
        raise AssertionError("an entry no channel reached must fail the build")
    reached = value_corrections.apply(
        [_rec("Ring", [{"name": "Spell Focus Mastery", "type": "Equipment", "value": "5"}])],
        {"Ring": [_corr()]})
    value_corrections.assert_all_reached({"Ring": [_corr()]}, items, reached)  # one channel suffices


def test_the_built_augment_carries_the_wiki_magnitude():
    """#861 — Facet of Condensed Power credits the 10% its page states, not 1."""
    if not os.path.exists(DATASET):
        return
    with open(DATASET, encoding="utf-8") as fh:
        data = json.load(fh)
    got = [(a["name"], a["type"], a["value"]) for v in data["items"]
           if v["source_item"] == "Facet of Condensed Power" for a in v["affixes"]]
    assert got == [("Magical Efficiency", "Enhancement", "10%")], got
    assert data["metadata"]["value_corrections_coverage_augments"]["hit_names"] == []


def test_legendary_null_blade_exported_weapon_bonus():
    with open(DATASET, encoding="utf-8") as source:
        items = json.load(source)["items"]
    blade, = (item for item in items if item["source_item"] == "Legendary Null Blade")
    assert blade["affixes"][0] == {
        "name": "Enhancement Bonus (Weapon)", "type": "Enhancement",
        "value": "16", "eligible": True,
    }


def test_null_blade_correction_rejects_stale_identity_position_type_and_value():
    from unittest import TestCase
    check = TestCase()
    affix = {"name": "Enhancement Bonus (Weapon)", "type": "Enhancement", "value": "+16"}
    host = {"name": "Legendary Null Blade", "url": "/page/Item:Legendary_Null_Blade",
            "ml": 35, "type": "Short Swords", "slot": "Weapon", "affixes": [affix]}
    for changes in ({"ml": 34}, {"affixes": [affix, affix]},
                    {"affixes": [{"name": "Other"}, affix]},
                    {"affixes": [{**affix, "type": "Insight"}]},
                    {"affixes": [{**affix, "value": "5"}]}):
        with check.assertRaises(ValueError):
            value_corrections.correct_legendary_null_blade([{**host, **changes}])
    with check.assertRaises(ValueError):
        value_corrections.correct_legendary_null_blade([host, host])
    assert affix["value"] == "+16"
    value_corrections.correct_legendary_null_blade([host])
    assert affix["value"] == "16"


def test_quiver_sneak_damage_requires_exact_host_revision_and_existing_attack():
    from copy import deepcopy
    from unittest import TestCase

    name = "Epic Quiver of Alacrity"
    meta = {name: {"revid": 717902}}
    attack = {"name": "Deception", "type": "Insight", "value": "4"}
    damage = {"name": "Sneak Attack Damage", "type": "Insight", "value": "6",
                       "via": "Insightful Sneak Attack Bonus +4"}
    host = {"name": name, "url": "/page/Item:Epic_Quiver_of_Alacrity", "ml": 20,
            "slot": "Quiver", "type": "Quiver items",
            "affixes": [{"name": "Concentration"}, {"name": "Speed"}, {"name": "Stealth Strike"},
                        attack, {"name": "Doubleshot"}]}
    restore = value_corrections.restore_quiver_sneak_damage
    check = TestCase()
    other = {**host, "name": "Other quiver"}
    rows = [deepcopy(host), deepcopy(other)]
    restore(rows, meta)
    assert rows[0]["affixes"] == host["affixes"][:4] + [damage] + host["affixes"][4:]
    assert rows[1] == other
    for changes in ({"ml": 19}, {"slot": "Trinket"}, {"type": "Trinket items"}, {"url": "/other"},
                    {"affixes": [*host["affixes"], damage]},
                    {"affixes": [attack, *host["affixes"][:3], host["affixes"][4]]},
                    {"affixes": [*host["affixes"][:3], {**attack, "type": "Equipment"}, host["affixes"][4]]},
                    {"affixes": [*host["affixes"][:3], {**attack, "value": "6"}, host["affixes"][4]]}):
        with check.assertRaises(ValueError):
            restore([{**host, **changes}], meta)
    for population, metadata in (([other], meta), ([host, host], meta), ([host], {name: {"revid": 717901}})):
        with check.assertRaises(ValueError):
            restore(population, metadata)


def test_fixed_negative_absorption_units_and_stale_guards():
    from copy import deepcopy
    from unittest import TestCase
    from src import harvest_meta

    # Independent reviewed positions in the public export. Undo the six units
    # in a private copy to exercise the planner correction in both directions.
    expected = {
        "Belt of Thoughtful Rememberance": (2, "20"),
        "Carved Bone Shield": (3, "20"),
        "First Light (level 10)": (1, "20"),
        "Fleshshaper's Brigandine": (2, "20"),
        "Fleshshaper's Docent": (1, "20"),
        "Ir'Kesslan's Most Prescient Lens": (4, "37"),
    }
    with open(DATASET, encoding="utf-8") as stream:
        items = json.load(stream)["items"]
    meta = harvest_meta.load()["records"]
    records = []
    for name, (pos, amount) in expected.items():
        host, = [v for v in items if v["variant_id"] == name]
        affixes = [{k: a[k] for k in ("name", "type", "value")} for a in host["affixes"]]
        assert affixes[pos] == dict(name="Negative Energy Absorption", type="Enhancement", value=amount + "%")
        records.append(dict(name=name, url=host["wiki_url"].removeprefix("https://ddowiki.com"),
                            ml=host["ml"], slot=host["slot"], type=host["type"], affixes=affixes))
    correct = value_corrections.correct_fixed_negative_units
    original = deepcopy(records)
    for host in original:
        pos, amount = expected[host["name"]]
        host["affixes"][pos]["value"] = amount
    restored = deepcopy(original)
    correct(restored, meta)
    assert restored == records

    def reject(rows, metadata=meta):
        before = deepcopy(rows)
        with TestCase().assertRaises(ValueError):
            correct(rows, metadata)
        assert rows == before

    reject(records)
    reject(original[:-1])
    reject(original + [original[0]])
    for i, host in enumerate(original):
        name = host["name"]
        pos, _ = expected[name]
        reject(original, {**meta, name: dict(meta[name], revid=0)})
        for key in ("name", "url", "ml", "slot", "type"):
            bad = deepcopy(original)
            bad[i][key] = "Other"
            reject(bad)
        bad = deepcopy(original)
        affixes = bad[i]["affixes"]
        affixes.insert(0, affixes.pop(pos))
        reject(bad)
        bad = deepcopy(original)
        bad[i]["affixes"].append(bad[i]["affixes"][pos])
        reject(bad)
        for change in (dict(value="21"), dict(type="Insight"), dict(name="Negative Resistance"),
                       dict(name="Negative Energy Absorption clicky"), dict(via="Other")):
            bad = deepcopy(original)
            bad[i]["affixes"][pos].update(change)
            reject(bad)


def test_first_light_retained_percent_and_order_guards():
    from copy import deepcopy
    from unittest import TestCase
    from src import harvest_meta

    with open(DATASET, encoding="utf-8") as stream:
        items = json.load(stream)["items"]
    with open(os.path.join(os.path.dirname(SHARD), "passive_item_prefix_rows.json"), encoding="utf-8") as stream:
        prefixes = json.load(stream)["records"]
    meta = harvest_meta.load()["records"]
    correct = value_corrections.correct_first_light_units
    records = []
    for ml, amount, resistance in [(5, 16, 14), (15, 24, 29), (20, 27, 36), (25, 31, 44), (30, 35, 51)]:
        name = f"First Light (level {ml})"
        item, = [v for v in items if v["variant_id"] == name]
        assert item["acquisition_routes"] == ["event"]
        assert item["affixes"][1]["value"] == f"{amount}%"
        assert item["affixes"][2]["value"] == str(resistance)
        host = {k: item[k] for k in ("ml", "slot", "type", "crafting", "augment_slots")}
        host.update(name=name, url=item["wiki_url"].removeprefix("https://ddowiki.com"),
                    quests=[item["location_quest"]],
                    affixes=[{k: a[k] for k in ("name", "type", "value")} for a in item["affixes"]])
        # Undo export formatting to reproduce the signed planner grants.
        host["affixes"][0]["value"] = "+" + host["affixes"][0]["value"]
        for grant in host["affixes"][3:]:
            grant["value"] = int(grant["value"])
        records.append(host)

    original = deepcopy(records)
    for host in original:
        host["affixes"][1]["value"] = host["affixes"][1]["value"].removesuffix("%")
    restored = deepcopy(original)
    correct(restored, meta, prefixes)
    assert restored == records

    def reject(rows, metadata=meta, sources=prefixes):
        before = deepcopy(rows)
        with TestCase().assertRaises(ValueError):
            correct(rows, metadata, sources)
        assert rows == before

    reject(records)
    reject(original[:-1])
    reject(original + [original[0]])
    for i, host in enumerate(original):
        name = host["name"]
        reject(original, {**meta, name: dict(meta[name], revid=0)})
        for key in ("name", "url", "ml", "slot", "type", "quests", "crafting", "augment_slots"):
            bad = deepcopy(original)
            bad[i][key] = "Other"
            reject(bad)
        for key in ("name", "url", "ml", "slot", "type", "item_revision", "category_revision"):
            reject(original, sources={**prefixes, name: {**prefixes[name], key: "Other"}})
        for pos in range(5):
            source = deepcopy(prefixes[name])
            source["lines"][pos] += "?"
            reject(original, sources={**prefixes, name: source})
            bad = deepcopy(original)
            bad[i]["affixes"][pos]["value"] = "99"
            reject(bad)
        for mutate in (lambda a: a.append(a[1]), lambda a: a.insert(2, a.pop(1)),
                       lambda a: a[1].update(type="Insight"), lambda a: a[2].update(type="Insight")):
            bad = deepcopy(original)
            mutate(bad[i]["affixes"])
            reject(bad)
