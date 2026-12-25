"""U2 — native crafting-pool catalog reader (both shapes, loud errors, no gate)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src import crafting_catalog as CC  # noqa: E402


def _raises(exc, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc:
        return True
    raise AssertionError(f"expected {exc.__name__} to be raised")


def test_remaining_upstream_pool_inventory():
    cat = CC.load_catalog()
    assert isinstance(cat, dict)
    assert len(cat) == 31
    assert {"Slaver's Bonus Slot", "Legendary Slaver's Bonus Slot"}.isdisjoint(cat)
    assert {k for k in cat if k.endswith("(Accessory) (artifact)")} == {
        "Horn (Accessory) (artifact)",
    }
    assert not any(k.startswith("Random set ") or "Lost Purpose" in k or "Set Bonus" in k
                   for k in cat)
    assert not any(key.startswith("Sealed in ") for key in cat)


def test_menu_pool_shape_parses():
    cat = CC.load_catalog()
    key = "Slaver's Suffix Slot"
    assert CC.is_menu(key, cat)
    opts = CC.menu_options(key, cat)
    assert len(opts) == 2
    triples = {(a["name"], a["type"], str(a["value"]))
               for o in opts for a in CC.iter_affixes(o)}
    assert ("Deception", "Enhancement", "3") in triples


def test_per_item_pool_shape_parses():
    cat = {"Nearly Finished": {"Black Satin Waist": [{"affixes": []}], "Other host": []}}
    assert CC.is_menu("Nearly Finished", cat) is False
    hosts = CC.peritem_options("Nearly Finished", cat)
    assert isinstance(hosts, dict) and len(hosts) > 1
    assert "Black Satin Waist" in hosts, "Nearly Finished is keyed by host name"
    # options_for flattens a per-item pool
    flat = CC.options_for("Nearly Finished", cat)
    assert len(flat) == sum(len(v) for v in hosts.values())


def test_nc_category_pool_vs_per_item_not_conflated():
    # The six category menus now come from the Wiki seed.
    # "Nearly Finished" / "Almost There" are PER-ITEM pools (host-name path). They
    # are distinct mechanics and must dispatch differently (review F5).
    cat = CC.load_catalog()
    assert not any(k.startswith("Nearly Complete: ") for k in cat)
    assert {"Nearly Finished", "Almost There"}.isdisjoint(cat)
    # calling the wrong accessor on either shape errors loudly, not silently empty
    _raises(CC.CraftingCatalogError, CC.peritem_options, "Slaver's Suffix Slot", cat)
    _raises(CC.CraftingCatalogError, CC.menu_options, "Nearly Finished", cat)


def test_malformed_or_unknown_key_errors_loudly():
    cat = CC.load_catalog()
    # absent key -> loud error (never a silent empty pool)
    _raises(CC.CraftingCatalogError, CC.menu_options, "No Such Pool Zzz", cat)
    _raises(CC.CraftingCatalogError, CC.options_for, "No Such Pool Zzz", cat)
    # a non-dict pool payload is malformed
    _raises(CC.CraftingCatalogError, CC.menu_options, "bad", {"bad": ["not", "a", "dict"]})


def test_value_coercion_percent_and_flat():
    assert CC.coerce_value("15") == (15, "flat")
    assert CC.coerce_value("9%") == (9, "pct")
    assert CC.coerce_value("-10") == (-10, "flat")
    assert CC.coerce_value(3) == (3, "flat")
    assert CC.coerce_value(1) == (1, "flat")  # Bool value


def test_legacy_affix_projection_no_remap():
    # name->stat, type->bonus_type VERBATIM (no remap), value coerced.
    proj = CC.legacy_affix({"name": "Charisma", "type": "Insight", "value": "7"})
    assert proj == {"stat": "Charisma", "bonus_type": "Insight", "value": 7, "unit": "flat"}


def test_legendary_green_steel_records_resolve_natively():
    # #687 — ONE builder over the six T<n> (Equipment|Weapon) menus, keyed by
    # (item_class, tier). #194 — records are ATOMIC: stats live in `affixes`.
    recs = CC.legendary_green_steel_records()
    # 397c673 — upstream grew Legendary Green Steel 116 -> 156 by adding skill-group
    # variants (accessory 81 unchanged, weapon 35 -> 75). Re-ratified against the
    # refreshed snapshot, not bumped to silence a red.
    assert len(recs) == 156, "81 accessory + 75 weapon options"
    stats = {a["stat"] for r in recs for a in r["affixes"]}
    assert "Acid Resistance" in stats or "Acid Intensity" in stats
    assert {(r["item_class"], r["tier"]) for r in recs} == set(CC.LEGENDARY_GREEN_STEEL_KEYS)
    assert all(r["tier_key"] == CC.LEGENDARY_GREEN_STEEL_KEYS[(r["item_class"], r["tier"])] for r in recs)
    for legacy in ("green_steel_records", "thunder_forged_records", "GREEN_STEEL_KEYS", "THUNDER_FORGED_KEYS"):
        assert not hasattr(CC, legacy), f"{legacy} must be gone — one family, one builder"



def test_native_mixed_color_augment_membership_and_ownership():
    import json
    from src import mixed_augments
    with open(CC.CRAFTING_PATH, encoding="utf-8") as fh:
        raw = json.load(fh)
    catalog = CC.load_catalog()
    for color, total, held in [
        ("Purple", 5, set()),
        ("Orange", 8, set()),
        ("Green", 16, set()),
    ]:
        key = color + " Augment Slot"
        assert (key in raw) == bool(held)
        assert {opt["name"] for opt in raw.get(key, {}).get("*", [])} == held
        rows = catalog[key]["*"]
        assert len(rows) == len({opt["name"] for opt in rows}) == total
        for name, rev, ml, quest, *_ in mixed_augments.POOLS[color]:
            opt = next(o for o in rows if o["name"] == name)
            assert (opt["wiki_url"], opt["ml"], opt["quests"]) == (
                "https://ddowiki.com/?oldid=" + str(rev), ml, [quest])


def test_ml36_menu_matches_complete_wiki_inventory_with_six_standard_table_receipts():
    import json
    from src import ml36_stones
    root = os.path.join(os.path.dirname(__file__), "..")
    with open(os.path.join(root, "docs/wiki-evidence/ml36-augment-tier-harvest.json")) as fh:
        harvest = json.load(fh)["harvested"]
    with open(CC.CRAFTING_PATH) as fh:
        raw = json.load(fh)
    cat = CC.load_catalog()
    owned = {name: rev for _, name, rev, *_ in ml36_stones.rows()}
    standard = {"Sapphire of Protection +12"} | {
        f"Topaz of {element} Resistance 50" for element in ("Acid", "Cold", "Electric", "Fire", "Sonic")}
    assert len(owned) == len(set(owned.values())) == 57
    assert set(owned) == set(harvest) - standard
    locations = set()
    for color in ("Colorless", "Red", "Blue", "Yellow"):
        key = color + " Augment Slot"
        menu = cat[key]["*"]
        assert [o["name"] for o in menu] == sorted(o["name"] for o in menu)
        actual = [o for o in menu if o.get("ml") == 36 and o["name"] in harvest]
        assert len(actual) == sum(x["color"] == color for x in harvest.values())
        assert {o["name"] for o in raw[key]["*"]}.isdisjoint(set(owned) | standard)
        for opt in actual:
            name = opt["name"]
            assert harvest[name]["color"] == color
            if name in owned:
                assert opt["wiki_url"] == f"https://ddowiki.com/?oldid={owned[name]}"
            if name in standard:
                assert opt["wiki_url"] == "https://ddowiki.com/page/Augment_Slot"
            if opt.get("quests"):
                assert opt["quests"] == ["Randall Lyric (Gravenhollow)"]
                locations.add(name)
    assert locations == ml36_stones.RANDALL | {"Topaz of Fire Resistance 50", "Topaz of Sonic Resistance 50"}


def test_ml36_dodge_preserves_seven_essence_choices_and_percentage_curves():
    import json
    path = os.path.join(os.path.dirname(__file__), "..", "web", "data", "items.json")
    with open(path) as fh:
        built = json.load(fh)
    found = set()
    for row in built["essence_crafting"]:
        for affix in row["affixes"]:
            if affix["stat"] == "Dodge":
                assert affix["unit"] == "pct" and len(affix["values_by_ml"]) == 36
                found.add((row["family"], row["menu"], row["effect"]))
    assert found == {
        ("Trinket", "Prefix", "Captain's"), ("Trinket", "Prefix", "Dodge Bonus"),
        ("Trinket", "Extra", "Insightful Dodge Bonus"),
        ("Trinket", "Suffix", "Dodge Bonus"), ("Ring", "Prefix", "Evasive"),
        ("Ring", "Prefix", "Keen-Eyed"), ("Ring", "Prefix", "Lucky"),
    }


def test_essence_lore_recipes_keep_their_placements_after_pomura_unit_correction():
    import json
    path = os.path.join(os.path.dirname(__file__), "..", "web", "data", "items.json")
    with open(path) as fh:
        built = json.load(fh)
    lore = {"Acid Lore", "Fire Lore", "Repair Lore", "Sonic Lore"}
    expected = {(family, menu, stat) for family, menu in
                [("Trinket", "Prefix"), ("Rune Arm", "Prefix"), ("Ring", "Prefix"), ("Melee", "Suffix")]
                for stat in lore}
    expected.add(("Melee", "Prefix", "Resonant"))
    seen = set()
    for row in built["essence_crafting"]:
        key = row["family"], row["menu"], row["effect"]
        if key in expected:
            parts = [a for a in row["affixes"] if a["stat"] in lore]
            assert len(parts) == 1 and parts[0]["unit"] == "pct"
            assert len(parts[0]["values_by_ml"]) == 36
            seen.add(key)
    assert seen == expected


def test_belashyrra_bundles_preserve_single_draw_order_and_host():
    from unittest import TestCase
    from src import named_item_rolls
    host = "Belashyrra's Cleansed Scepter"
    label = "One of the following combinations"
    receipt = dict(revid=690948, ml=16, type="Light Hammers", slot="Weapon")
    catalog = {label: {}}
    named_item_rolls.belashyrra_combinations(catalog, receipt)
    groups = [[(a["name"], a["type"], a["value"]) for a in option["affixes"]] for option in catalog[label][host]]
    assert groups[:2] == [[("Evocation Focus", "Equipment", "2"), ("Kinetic Lore", "Equipment", "15")],
                          [("Necromancy Focus", "Equipment", "2"), ("Negative Lore", "Equipment", "15")]]
    assert all(g[0] == ("Universal Spell Power", "Implement", "15") for g in groups[2:])
    assert [g[1:] for g in groups[2:]] == [
        [("Radiance", "Equipment", "84"), ("Greater Regeneration", "Bool", 1)],
        [("Fire Spell Power", "Equipment", "84"), ("Fire Lore", "Equipment", "15")],
        [("Cold Spell Power", "Equipment", "84"), ("Cold Lore", "Equipment", "15")]]
    for pool, rec in ((catalog[label], receipt), ({"*": []}, receipt), ({}, dict(receipt, revid=0)),
                      ({}, dict(receipt, ml=15)), ({}, dict(receipt, type="Clubs"))):
        with TestCase().assertRaises(ValueError):
            named_item_rolls.belashyrra_combinations({label: pool}, rec)


def test_item_receipted_presence_choices_preserve_one_draw_and_reject_drift():
    from unittest import TestCase
    from src import harvest_meta, named_item_rolls as rolls
    receipts = harvest_meta.load()["records"]
    choices = list(rolls.reviewed_presence_choices())
    assert len(choices) == 20
    catalog = CC.load_catalog()
    for pool, host, _, _, _, _, label in choices:
        assert catalog[pool][host].count(rolls.presences([label])[0]) == 1
    pool, host, *_ = choices[0]
    empty = lambda: {key: {} for key in {choice[0] for choice in choices}}
    for change in ({"ml": 99}, {"revid": 1}, {"slot": "Armor"}, {"type": "Orbs"}):
        with TestCase().assertRaises(ValueError):
            rolls.apply_reviewed_presence_choices(empty(), receipts | {host: receipts[host] | change})
    for entry in ({host: rolls.presences(["Ghostbane"])}, {"*": []}):
        candidate = empty()
        candidate[pool].update(entry)
        with TestCase().assertRaises(ValueError):
            rolls.apply_reviewed_presence_choices(candidate, receipts)

def test_dream_edge_vorpal_is_one_reviewed_random_effect_without_extra_grants():
    import json
    from pathlib import Path
    from unittest import TestCase
    from src import harvest_meta, named_item_rolls as rolls, roll_groups

    host, pool = "Dream Edge", rolls.RANDOM
    receipts = harvest_meta.load()["records"]
    receipt = receipts[host]
    assert (pool, host, 18, "Kamas", "Weapon", 722354, "Vorpal") in rolls.reviewed_presence_choices()
    raw = json.loads(Path(CC.CRAFTING_PATH).read_text())[pool][host]
    assert len(raw) == 9 and rolls.presences(["Vorpal"])[0] not in raw
    for held in ("Absolute Law", "True Law", "Greater Good", "Pure Good"):
        assert raw.count(rolls.presences([held])[0]) == 1
    catalog = CC.load_catalog()
    host_options = catalog[pool][host]
    assert len(host_options) == 42 and host_options[41] == rolls.presences(["Vorpal"])[0]
    assert host_options[13] == rolls.presences(["Finesse"])[0]
    [group] = roll_groups.build(catalog)["by_host"][host]
    assert group["raw"] == pool and group["source"] == "roll" and len(group["options"]) == 42
    assert group["options"][41] == dict(stat="Vorpal", bonus_type="Bool", value=1, unit="flat", raw=pool)
    def empty():
        return {label: {} for label, *_ in rolls.reviewed_presence_choices()}

    for changed in ({"ml": 17}, {"revid": 722355}, {"slot": "Offhand"}, {"type": "Long Swords"}):
        with TestCase().assertRaisesRegex(ValueError, "Dream Edge: changed item receipt"):
            rolls.apply_reviewed_presence_choices(empty(), receipts | {host: receipt | changed})
    duplicate = empty()
    duplicate[pool][host] = rolls.presences(["Vorpal"])
    with TestCase().assertRaisesRegex(ValueError, "Dream Edge: duplicate Vorpal choice"):
        rolls.apply_reviewed_presence_choices(duplicate, receipts)
