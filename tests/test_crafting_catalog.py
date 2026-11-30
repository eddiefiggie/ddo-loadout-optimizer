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
    assert len(cat) == 41
    assert {k for k in cat if k.endswith("(Accessory) (artifact)")} == {
        "Fang (Accessory) (artifact)", "Horn (Accessory) (artifact)",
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
        ("Purple", 5, {"The Blackstone Liturgy"}),
        ("Orange", 8, {"Facet of Psionic Intrusion"}),
        ("Green", 16, {"Essence of Pomura's Memento", "Facet of Condensed Power"}),
    ]:
        key = color + " Augment Slot"
        assert {opt["name"] for opt in raw[key]["*"]} == held
        rows = catalog[key]["*"]
        assert len(rows) == len({opt["name"] for opt in rows}) == total
        for name, rev, ml, quest, *_ in mixed_augments.POOLS[color]:
            opt = next(o for o in rows if o["name"] == name)
            assert (opt["wiki_url"], opt["ml"], opt["quests"]) == (
                "https://ddowiki.com/?oldid=" + str(rev), ml, [quest])
