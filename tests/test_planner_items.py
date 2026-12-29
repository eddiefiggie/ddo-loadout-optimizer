"""gear-planner raw-dump reader — NATIVE schema + native host-marker surfacing.

The reader emits gear-planner's own record shape (native `affixes` block
verbatim) and surfaces every host choice-slot marker (augment / seal / lamordia /
nearly-complete / lost-purpose) NATIVELY from `crafting[]`. The legacy internal
remap + structured_affixes/boolean-allowlist were purged in U7."""
import json
import os
import sys
from functools import cache

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src import planner_items as P  # noqa: E402
from src import harvest_meta as HM  # noqa: E402

HERE = os.path.dirname(__file__)
RAW = os.path.join(HERE, "..", "data", "seed", "compendium", "raw", "gearplanner_items.json")


@cache
def _default_snapshot():
    # Share only immutable text across the read-only default-input tests.
    pair = P.load_planner_items()
    snapshot = json.dumps(pair)
    assert tuple(json.loads(snapshot)) == pair, "planner fixture lost data during serialization"
    return snapshot


def _records():
    return tuple(json.loads(_default_snapshot()))


def _by_name(recs, name):
    for r in recs:
        if r["name"] == name:
            return r
    raise AssertionError(f"{name} not produced by reader")


def test_known_item_maps_slot_ml_augments_and_set():
    recs, _ = _records()
    r = _by_name(recs, "Absorption Gauntlet")
    assert r["slot"] == "Gloves"
    assert r["minimum_level"] == 18
    assert r["augment_slots"] == ["Yellow"]
    assert "Forbidden Knowledge (set)" in r["enhancements"]
    aff = {a["name"]: a for a in r["affixes"]}
    assert "Magical Sheltering" in aff
    assert aff["Magical Sheltering"]["type"] == "Insight"


def test_slot_names_normalized_to_pipeline_vocab():
    recs, _ = _records()
    slots = {r["slot"] for r in recs}
    assert "Helmet" in slots and "Helm" not in slots
    assert "Off Hand" in slots and "Offhand" not in slots


def test_native_block_emitted_verbatim_from_dump():
    recs, _ = _records()
    r = _by_name(recs, "Absorption Gauntlet")
    assert r["type"] == "Hand items"        # native item type, not "weapon"/"item"
    assert r["ml"] == 18
    assert r["url"] == "/page/Item:Absorption_Gauntlet"
    assert r["sets"] == ["Forbidden Knowledge"]   # raw set names, no "(set)" marker
    assert r["artifact"] is False
    aff = {a["name"]: a for a in r["affixes"]}
    assert "Magical Sheltering" in aff
    assert aff["Magical Sheltering"]["type"] == "Insight"
    assert aff["Magical Sheltering"]["value"] == "10"   # verbatim string, not int
    assert set(aff["Magical Sheltering"].keys()) == {"name", "type", "value"}


def test_native_affixes_include_procs_verbatim():
    # The native `affixes` block is a clean passthrough — weapon/alignment procs the
    # old remap quarantined (e.g. "Holy") ARE present natively (no quarantine).
    recs, _ = _records()
    native = {a["name"] for r in recs for a in r["affixes"]}
    assert "Holy" in native


def test_native_artifact_flag_present_on_artifact_item():
    recs, _ = _records()
    r = _by_name(recs, "Band of Diani ir'Wynarn")
    assert r["artifact"] is True


def test_seal_hosts_recovered_when_seal_type_verified():
    recs_on, stats_on = P.load_planner_items(verified_seal_types={"Undeath"})
    hosts = [r for r in recs_on if r.get("seal_slots")]
    assert stats_on["planner_seal_hosts"] == len(hosts) >= 1
    host = _by_name(recs_on, "Bauble of Draconic Resistance")
    assert host["seal_slots"] == [{"seal_type": "Undeath", "category": host["slot"]}]
    # Unverified seal types (Mist/Gloom/Fire) yield no seal host.
    _, stats_off = P.load_planner_items(verified_seal_types=set())
    assert stats_off["planner_seal_hosts"] == 0


def test_host_pipeline_names_excluded():
    recs, stats = P.load_planner_items(
        exclude_names={"Dinosaur Bone Belt", "Dinosaur Bone Ring"})
    names = {r["name"] for r in recs}
    assert "Dinosaur Bone Belt" not in names and "Dinosaur Bone Ring" not in names
    assert stats["planner_host_pipeline_names_excluded"] == 2


def test_intra_dump_name_collisions_collapsed_and_reported():
    recs, stats = _records()
    names = [r["name"] for r in recs]
    assert len(names) == len(set(names)), "reader must not emit duplicate names"
    assert stats["planner_name_collisions_collapsed"] >= 100


# --- native host-marker extraction (from crafting[]) ------------------------

def test_lamordia_slots_extracted_and_deduped():
    it = {"name": "L", "slot": "Weapon", "ml": 34, "affixes": [],
          "crafting": ["Dolorous (Weapon)", "Dolorous (Weapon) (quarterstaff)",
                       "Melancholic (Weapon)", "Red Augment Slot"]}
    rec = P._record(it, set())
    assert rec["lamordia_slots"] == [
        {"type": "Dolorous", "category": "Weapon"},
        {"type": "Melancholic", "category": "Weapon"}]  # dedup drops the quarterstaff dup


def test_nearly_complete_marker_extracted():
    it = {"name": "N", "slot": "Trinket", "ml": 34, "affixes": [],
          "crafting": ["Nearly Complete: Quality Ability Score"]}
    assert P._record(it, set())["nearly_complete"] == "Quality Ability Score"


def test_lost_purpose_tier_extracted():
    assert P._record({"name": "A", "slot": "Ring", "ml": 34, "affixes": [],
                      "crafting": ["Legendary Lost Purpose"]}, set())["lost_purpose"] == "legendary"
    assert P._record({"name": "B", "slot": "Ring", "ml": 8, "affixes": [],
                      "crafting": ["Lost Purpose"]}, set())["lost_purpose"] == "heroic"


def test_marker_host_counts_reported():
    _, stats = _records()
    assert stats["planner_lamordia_hosts"] >= 100
    assert stats["planner_nearly_complete_hosts"] >= 100
    assert stats["planner_lost_purpose_hosts"] >= 40


# --- #194: Legendary Green Steel tier markers, read from crafting[] -------------

def test_lgs_tiers_extracted_by_item_class():
    """`T<n> (Equipment)` -> accessory slots, `T<n> (Weapon)` -> weapon slots, on ONE
    marker (#687). One slot per DECLARED tier, in tier order, class on each slot."""
    acc = P._record({"name": "A", "slot": "Belt", "ml": 26, "affixes": [],
                     "crafting": ["T3 (Equipment)", "T1 (Equipment)", "T2 (Equipment)"]}, set())
    assert acc["legendary_green_steel_tiers"] == [
        {"tier": 1, "item_class": "accessory"}, {"tier": 2, "item_class": "accessory"},
        {"tier": 3, "item_class": "accessory"}]
    wpn = P._record({"name": "W", "slot": "Weapon", "ml": 26, "affixes": [],
                     "crafting": ["T1 (Weapon)", "T2 (Weapon)", "T3 (Weapon)", "T1 (Weapon)"]}, set())
    assert wpn["legendary_green_steel_tiers"] == [
        {"tier": 1, "item_class": "weapon"}, {"tier": 2, "item_class": "weapon"},
        {"tier": 3, "item_class": "weapon"}]
    # Only the tiers the item declares — never all three on the strength of one.
    two = P._record({"name": "T", "slot": "Belt", "ml": 26, "affixes": [],
                     "crafting": ["T1 (Equipment)", "T2 (Equipment)"]}, set())
    assert two["legendary_green_steel_tiers"] == [
        {"tier": 1, "item_class": "accessory"}, {"tier": 2, "item_class": "accessory"}]
    # A real Thunder-Forged item declares no tier label and must get nothing.
    tfa = P._record({"name": "Thunder-Forged Alloy Longsword", "slot": "Weapon", "ml": 22,
                     "affixes": [], "crafting": ["Red Augment Slot"]}, set())
    assert "legendary_green_steel_tiers" not in tfa
    for legacy in ("thunder_forged_tiers", "green_steel_tiers"):
        assert legacy not in acc and legacy not in wpn and legacy not in tfa


def test_lgs_hosts_are_the_legendary_blanks_and_counted():
    """The population, measured: 8 accessory blanks and 40 weapon blanks, all ML 26,
    all named `Legendary Green Steel *`. The 47 heroic `Green Steel *` blanks
    declare no tier label and carry no marker."""
    recs, stats = _records()
    hosts = [r for r in recs if r.get("legendary_green_steel_tiers")]
    acc = [r for r in hosts if r["legendary_green_steel_tiers"][0]["item_class"] == "accessory"]
    wpn = [r for r in hosts if r["legendary_green_steel_tiers"][0]["item_class"] == "weapon"]
    assert stats["planner_legendary_green_steel_hosts"] == {"accessory": 8, "weapon": 40}
    assert (len(acc), len(wpn)) == (8, 40)
    for r in hosts:
        assert r["name"].startswith("Legendary Green Steel"), r["name"]
        assert r["ml"] == 26, (r["name"], r["ml"])
        cls = r["legendary_green_steel_tiers"][0]["item_class"]
        assert r["legendary_green_steel_tiers"] == [{"tier": t, "item_class": cls} for t in (1, 2, 3)]
    heroic = [r for r in recs if r["name"].startswith("Green Steel")]
    assert len(heroic) >= 40
    assert not any(r.get("legendary_green_steel_tiers") for r in heroic)


# --- #371: the per-item Nearly Complete host gate ------------------------------

_NF_ITEM = {"name": "Legendary Alchemist's Crown", "slot": "Helm", "ml": 29,
            "affixes": [], "crafting": ["Nearly Finished", "Green Augment Slot"]}


def test_per_item_nearly_complete_marker_gated_on_the_pool_covering_this_host():
    """The seal gate's shape, one family over: a host is marked only when the
    per-item pool actually carries options for it. Ungated, the 22 declarers
    upstream never sourced would each grow a slot the solver cannot fill —
    exactly the inert slot #371 exists to remove."""
    covered = P._record(dict(_NF_ITEM), set(),
                        {"Nearly Finished": {"Legendary Alchemist's Crown"}})
    assert covered["nc_per_item_slots"] == [{"pool": "Nearly Finished"}]

    # Same item, pool has no entry for it -> no marker at all (not an empty list).
    uncovered = P._record(dict(_NF_ITEM), set(), {"Nearly Finished": {"Someone Else"}})
    assert "nc_per_item_slots" not in uncovered

    # No pool threaded at all -> the pre-#371 behavior, marker absent.
    assert "nc_per_item_slots" not in P._record(dict(_NF_ITEM), set(), None)


def test_a_host_declaring_both_per_item_pools_gets_both_slots():
    """`Collective Sight` declares `Almost There` AND `Nearly Finished`. They are
    two INDEPENDENT choices in game, so they must surface as two slots — one
    merged marker would silently halve what the item can craft."""
    it = {"name": "Collective Sight", "slot": "Goggles", "ml": 15, "affixes": [],
          "crafting": ["Almost There", "Nearly Finished", "Blue Augment Slot"]}
    rec = P._record(it, set(), {"Nearly Finished": {"Collective Sight"},
                                "Almost There": {"Collective Sight"}})
    assert rec["nc_per_item_slots"] == [{"pool": "Almost There"},
                                        {"pool": "Nearly Finished"}]


def test_per_item_host_count_reported_and_matches_the_live_pool():
    from src import nearly_complete as NC
    hosts = NC.per_item_hosts()
    recs, stats = P.load_planner_items(nc_per_item_hosts=hosts)
    marked = [r for r in recs if r.get("nc_per_item_slots")]
    assert stats["planner_nc_per_item_hosts"] == len(marked) == 43
    # And the gate is what produced that: with no pool threaded, zero hosts.
    _, off = P.load_planner_items()
    assert off["planner_nc_per_item_hosts"] == 0


def test_915_a_dual_slot_item_carries_its_other_slot():
    r = _by_name(P.load_planner_items(harvest_meta=(HM.load(), HM.load_rulings()))[0], "Chains")
    assert (r["slot"], r["alt_slots"]) == ("Necklace", ["Belt"])
    # Read independently after the custom harvest to catch leaked state.
    plain = _by_name(P.load_planner_items()[0], "Chains")
    assert "alt_slots" not in plain, "without the harvest there is no tips read, so no second slot"


def _dual_raw(tmp, slots):
    rec = {"name": "Chains", "ml": 8, "type": "x", "url": "/page/Item:Chains", "affixes": [], "crafting": []}
    path = os.path.join(tmp, "raw.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump([dict(rec, slot=s) for s in slots], fh)
    return path


def test_915_the_wiki_tips_and_gear_planners_per_slot_pair_must_agree():
    import tempfile
    tmp = tempfile.mkdtemp()
    shard = {"records": {"Chains": {"slot": "Necklace", "worn_slots": ["Necklace", "Belt"]}}}
    ok = P.load_planner_items(_dual_raw(tmp, ["Belt", "Necklace"]), harvest_meta=(shard, {}), ml_corrections={})[0]
    assert ok[0]["alt_slots"] == ["Belt"]
    try:
        P.load_planner_items(_dual_raw(tmp, ["Boots", "Necklace"]), harvest_meta=(shard, {}), ml_corrections={})
    except SystemExit as e:
        assert "disagree" in str(e) and "Chains" in str(e)
    else:
        raise AssertionError("a gear-planner pair the tips do not state must fail the build")
    try:
        P.load_planner_items(_dual_raw(tmp, ["Belt", "Necklace"]),
                             harvest_meta=({"records": {"Chains": {"slot": "Necklace"}}}, {}), ml_corrections={})
    except SystemExit as e:
        assert "disagree" in str(e)
    else:
        raise AssertionError("a gear-planner pair with no tips read must fail the build")
    one = P.load_planner_items(_dual_raw(tmp, ["Necklace"]), harvest_meta=(shard, {}), ml_corrections={})[0]
    assert one[0]["alt_slots"] == ["Belt"], "once gear-planner ships one record, the tips alone decide"
