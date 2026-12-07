"""The location list is evidence for all routes, including an alternative or unknown one."""
from src.acquisition_filters import apply


def test_augment_alternate_routes_are_never_discarded():
    def augment(name, places):
        return {"variant_id": name, "category": "augment",
                "augment_locations": [{"place": p} for p in places]}

    rows = [augment("mixed", ["Plane of Night", "The Night Revels"]),
            augment("other last", ["The Night Revels", "Ordinary vendor"]),
            augment("unknown first", ["Unknown", "The Night Revels"]), augment("unknown", [])]
    apply(rows, {}, {"The Night Revels": {"kind": "event"}}, {
        "recipe": {"drop_site": "Plane of Night", "original_item": "Original"}})
    assert rows[0]["acquisition_routes"] == ["event", "raid"]
    assert all("acquisition_routes" not in v for v in rows[1:])


def test_wiki_named_source_agreement_and_alternate_gear_routes():
    records = [
        ("cove", "Treasure of Crystal Cove", ["Treasure of Crystal Cove"]),
        ("party", "Anniversary Party", ["Anniversary Party"]),
        ("vendor recipe", "The Night Revels", []),
        ("raid item", "Threats Old and New", ["Threats Old and New"]),
        ("generic", "Special event items", ["Special event items"]),
        ("exchange", "Timeline Fragment Exchange", ["Timeline Fragment Exchange"]),
        ("conflicting", "Mimic Hunt", ["Other quest"]),
        ("alternative", "Anniversary Party", ["Anniversary Party", "Other quest"]),
        ("predecessor", "Threats Old and New", ["Threats Old and New"]),
    ]
    variants = [{"variant_id": name, "location_quest": emitted} for name, emitted, _ in records]
    variants[-1]["location_lineage"] = "An available predecessor"
    item_meta = {name: {"quests": quests} for name, _, quests in records}
    apply(variants, item_meta, {}, {}, {"vendor recipe": {"quests": ["The Night Revels"]}})
    assert [v.get("acquisition_routes") for v in variants] == [
        ["event"], ["event"], ["event"], ["raid"], None, None, None, None, None]


def test_revels_rewards_preserve_alternate_routes_and_check_predecessors():
    name = "Crystallized Eternity (level 8)"
    def reward(predecessor):
        return {"variant_id": name, "location_quest": "The Night Revels",
                "location_lineage": {"from": predecessor}}
    rows = [reward("Crystallized Eternity (level 4)"), reward("Unknown item")]
    apply(rows, {}, {}, {})
    assert rows[0]["acquisition_routes"] == ["event"]
    assert "acquisition_routes" not in rows[1]
    alternate = reward("Crystallized Eternity (level 4)")
    apply([alternate], {name: {"quests": ["The Night Revels", "Other quest"]}}, {}, {})
    assert "acquisition_routes" not in alternate


def test_fixed_state_inherits_only_established_base_routes():
    def state(base):
        return {"variant_id": base + " state", "upgraded_from": {"item": base}}
    states = [state(base) for base in ("mixed", "accessible", "unknown")]
    bases = [{"variant_id": name, "category": "augment",
              "augment_locations": [{"place": place} for place in places]}
             for name, places in (("mixed", ["Plane of Night", "The Night Revels"]),
                                  ("accessible", ["Plane of Night", "Other vendor"]))]
    apply(states + bases, {}, {"The Night Revels": {"kind": "event"}}, {})
    assert states[0]["acquisition_routes"] == ["event", "raid"]
    assert all("acquisition_routes" not in v for v in states[1:])


def test_warblade_sigil_receipt_requires_matching_recipe_and_sole_source():
    from src.acquisition_filters import WARBLADE_SIGIL_RECIPES

    for name, revision in WARBLADE_SIGIL_RECIPES.items():
        row = {"variant_id": name, "location_quest": "Ritual Table"}
        receipt = {"quests": ["Ritual Table"], "revid": revision}
        apply([row], {name: receipt}, {}, {})
        assert row["acquisition_routes"] == ["raid"]
        for meta in ({}, {name: {"quests": ["Ritual Table"]}},
                     {name: dict(receipt, revid=revision + 1)},
                     {name: dict(receipt, quests=["Ritual Table", "Other quest"])}):
            try:
                apply([row.copy()], meta, {}, {})
            except ValueError as exc:
                assert name in str(exc) and "Warblade Sigil" in str(exc)
            else:
                raise AssertionError(f"{name}: accepted stale or missing recipe evidence")
    other = {"variant_id": "Other recipe", "location_quest": "Ritual Table"}
    apply([other], {}, {}, {})
    assert "acquisition_routes" not in other
