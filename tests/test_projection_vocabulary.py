import json
from collections import Counter
from unittest.mock import patch

from src import crafting_catalog
from src.projection_vocabulary import IntegrityError, SEED, reviewed_projections


def test_exact_projection_receipts_and_negative_controls():
    dataset = json.loads((SEED.parents[2] / "web/data/items.json").read_text())
    metadata = json.loads((SEED / "wiki_item_meta.json").read_text())["records"]
    catalog = crafting_catalog.load_catalog()
    items = {item["variant_id"]: item for item in dataset["items"]}

    def check():
        return reviewed_projections(dataset, catalog, metadata)

    counts = Counter((key[0], "scoped DR" if stat.startswith("DR ") else stat) for key, stat in check().items())
    assert counts == {
        ("worn", "scoped DR"): 40, ("worn", "Spell Absorption"): 3,
        ("worn", "Movement Speed"): 47, ("worn", "Conditioning"): 22,
        ("worn", "Poison Lore"): 15, ("worn", "Poison Spell Power"): 1,
        ("native", "Movement Speed"): 7, ("shared", "Movement Speed"): 7,
        ("variant", "Movement Speed"): 7, ("native", "Poison Spell Power"): 1,
        ("set", "Conditioning"): 1, ("set", "Poison Lore"): 14, ("set", "Poison Spell Power"): 14,
    }
    additions = {
        "Bastion (level 16)": (648860, "DR 5/Piercing"),
        "Bastion (level 17)": (648863, "DR 5/Piercing"),
        "Bastion (level 18)": (648865, "DR 10/Piercing"),
        "Bastion (level 23)": (648867, "DR 10/Piercing"),
        "Bastion (level 24)": (648895, "DR 10/Piercing"),
        "Bastion (level 25)": (648892, "DR 15/Piercing"),
        "Fiendish Requisition": (699485, "Conditioning"),
        "Legendary Fiendish Requisition": (700227, "Conditioning"),
    }
    decisions = check()
    for host, (revision, stat) in additions.items():
        assert metadata[host]["revid"] == revision
        assert [v for k, v in decisions.items() if k[:2] == ("worn", host)] == [stat]
    ring = items["Acrobat's Ring"]
    roll = dataset["roll_groups_per_item"]["The Changestone"][2]
    bulwark = dataset["augment_set_defs"]["Legendary Bulwark"]["tiers"][0]
    stone = items["The Blackstone Liturgy"]
    crown = next(t for t in items["Legendary Alchemist's Crown"]["parsed_set_bonuses"] if t["set"] == "Astute Alchemist")
    for target, change in (
        (next(a for a in items["Epic Marilith Chain"]["affixes"] if a["name"] == "DR 15/Good"), {"name": "DR 15/Evil"}),
        (next(a for a in items["Jeweled Cloak (level 12)"]["affixes"] if a["name"] == "Spell Absorption"), {"recharge_per_day": 1}),
        (next(a for a in items["Boots of Blessed Travels"]["affixes"] if a["name"] == "Melee Alacrity"), {"value": 30}),
        (items["Bastion (level 16)"], {"slot": "Weapon"}),
        (ring["affixes"][0], {"name": "Melee Alacrity"}),
        (metadata["Acrobat's Ring"], {"revid": 1}),
        (roll["affixes"][1], {"value": 30}),
        (bulwark["affixes"][0], {"bonus_type": "Enhancement"}),
        (bulwark["affixes"][0], {"unit": "flat"}),
        (stone["affixes"][1], {"name": "Poison Spell Power"}),
        (stone, {"affixes": stone["affixes"] + [stone["affixes"][2]]}),
        (crown, {"pieces_required": 3}),
        (crown, {"affixes": crown["affixes"] + [dict(crown["affixes"][4], stat="Nullification")]}),
    ):
        with patch.dict(target, change):
            try:
                check()
            except IntegrityError:
                continue
            raise AssertionError(f"accepted invalid projection: {change!r}")

def test_essence_descriptors_are_distinct_from_emitted_curves():
    from src.vocabulary import IntegrityError, iter_affixes
    grant = {"stat": "Strength", "bonus_type": "Enhancement", "values_by_ml": {"5": 4}}
    assert list(iter_affixes(grant, assembled=True)) == [grant]
    dataset = json.loads((SEED.parents[2] / "web/data/items.json").read_text())
    placements = dataset["essence_placements"]
    movement = placements["groups"]["Rings"]["Prefix"][67]
    assert movement["stat"] == "Movement Speed" and movement["magnitude_sourced"]
    for descriptor in (dict(grant, quarantined=True), movement, placements):
        try:
            list(iter_affixes(descriptor, assembled=True))
        except IntegrityError:
            continue
        raise AssertionError("placement metadata counted as a solver grant")
