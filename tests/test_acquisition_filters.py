"""The location list is evidence for all routes, including an alternative or unknown one."""
from src.acquisition_filters import apply


def test_augment_alternate_routes_are_never_discarded():
    def augment(name, places):
        return {"variant_id": name, "category": "augment",
                "augment_locations": [{"place": p} for p in places]}

    rows = [augment("mixed", ["Reviewed raid", "Festival"]),
            augment("other last", ["Festival", "Ordinary vendor"]),
            augment("unknown first", ["Unknown", "Festival"]), augment("unknown", [])]
    apply(rows, {}, {"Festival": {"kind": "event"}}, {
        "recipe": {"drop_site": "Reviewed raid", "original_item": "Original"}})
    assert rows[0]["acquisition_routes"] == ["event", "raid"]
    assert all("acquisition_routes" not in v for v in rows[1:])
