"""The location list is evidence for all routes, including an alternative or unknown one."""
from src.acquisition_filters import apply


def test_augment_alternate_routes_are_never_discarded():
    def augment(name, places):
        return {"variant_id": name, "category": "augment",
                "augment_locations": [{"place": p} for p in places]}

    rows = [augment("mixed", ["Reviewed raid", "The Night Revels"]),
            augment("other last", ["The Night Revels", "Ordinary vendor"]),
            augment("unknown first", ["Unknown", "The Night Revels"]), augment("unknown", [])]
    apply(rows, {}, {"The Night Revels": {"kind": "event"}}, {
        "recipe": {"drop_site": "Reviewed raid", "original_item": "Original"}})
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
