"""#1460 and #1462: a printed bug report must match the exact retained host and marker."""
from copy import deepcopy
from unittest import TestCase
from src.nonfunctional_markers import separate_marker


def test_music_box_requires_exact_host_revision_slots_and_unique_bool():
    name = "Broken Music Box"
    marker = dict(stat="Cacophonic Guard, when all augments slots are filled.", bonus_type="Bool", value=1)
    box = dict(variant_id=name, source_item=name, slot="Trinket", type="Trinket items",
               ml=24, location_quest="Precious Cargo", augment_slots=["Yellow", "Blue", "Colorless"],
               wiki_url="https://ddowiki.com/page/Item:Broken_Music_Box", affixes=[marker])
    retained = {name: {"revid": 628796}}

    def separate_box(variants, records):
        separate_marker(variants, records, name)

    for changes in (dict(variant_id="Other"), dict(ml=23), dict(printed_effect_note="Other"),
                    dict(location_quest="Other"), dict(augment_slots=["Blue"]), dict(affixes=[]),
                    dict(affixes=[marker, marker]), dict(affixes=[dict(marker, bonus_type="Insight")]),
                    dict(affixes=[dict(marker, value=2)]), dict(affixes=[dict(marker, stat="Cacophonic Guard")])):
        with TestCase().assertRaises(ValueError):
            separate_box([dict(box, **changes)], retained)
    with TestCase().assertRaises(ValueError):
        separate_box([box], {name: {"revid": 741854}})
    other = dict(box, source_item="Other", variant_id="Other")
    with TestCase().assertRaises(ValueError):
        separate_box([box, other], retained)
    other["affixes"] = [dict(marker, stat="Cacophonic Guard")]
    original = deepcopy(other)
    separate_box([box, other], retained)
    assert box["affixes"] == [] and "U48" in box["printed_effect_note"]
    assert other == original


def test_conduit_requires_exact_rank_neighbors_and_source_but_keeps_shared_labels():
    name = "Legendary Conduit of the Soul"
    grants = [dict(stat=s, bonus_type=t, value=v) for s, t, v in (
        ("Divine Augmentation", "Untyped", 9), ("Wizardry", "Enhancement", 269),
        ("Healing Lore", "Equipment", 21), ("Devotion", "Quality", 35))]
    host = dict(variant_id=name, source_item=name, slot="Necklace", type="Neck items",
                ml=29, location_quest="House of Pain", augment_slots=["Yellow"],
                wiki_url="https://ddowiki.com/page/Item:Legendary_Conduit_of_the_Soul", affixes=grants)
    retained = {name: {"revid": 631977}}
    for changes in (dict(variant_id="Conduit of the Soul"), dict(ml=28), dict(slot="Ring"),
                    dict(wiki_url=""), dict(location_quest="Other"), dict(augment_slots=[]),
                    dict(printed_effect_note="Other"), dict(affixes=grants[::-1]),
                    dict(affixes=grants[:-1]), dict(affixes=grants + grants[:1]),
                    dict(affixes=[dict(grants[0], value=2)] + grants[1:]),
                    dict(affixes=[dict(grants[0], bonus_type="Equipment")] + grants[1:])):
        with TestCase().assertRaises(ValueError):
            separate_marker([dict(host, **changes)], retained, name)
    for variants, records in (([], retained), ([host, host], retained), ([host], {name: {"revid": 629110}})):
        with TestCase().assertRaises(ValueError):
            separate_marker(variants, records, name)
    other = dict(host, source_item="Other", variant_id="Other")
    original = deepcopy(other)
    separate_marker([host, other], retained, name)
    assert host["affixes"] == original["affixes"][1:]
    assert "Wiki reports" in host["printed_effect_note"]
    assert other == original


def test_unsupported_tier_and_chocolate_require_exact_occurrence_and_revision():
    from src.nonfunctional_markers import MARKERS, DISABLED_NAMES
    for name, revision, index, target in (
        ("Coronach (historic)", 682836, 0, ("Maximum Charge Tier", "Bool", 1)),
        ("Enchanted Chocolates by Fabiano & Zelda", 742413, 3, ("Glacial Mint Bon Bon (Cone of Cold, CL", None, 10)),
    ):
        row = MARKERS[name]
        assert row["affixes"][index] == target
        assert (target[0] in DISABLED_NAMES) == (index == 3)
        grants = [dict(stat=s, bonus_type=t, value=v) for s, t, v in row["affixes"]]
        host = dict(row["identity"], variant_id=name, source_item=name, affixes=grants)
        records = {name: {"revid": revision}}
        for changes in (dict(ml=99), dict(variant_id="Other"), dict(location_quest="Other"),
                        dict(augment_slots=["Red"]), dict(affixes=grants[::-1]), dict(affixes=grants[:-1])):
            with TestCase().assertRaises(ValueError):
                separate_marker([dict(host, **changes)], records, name)
        for field, value in (("stat", "Other"), ("bonus_type", "Untyped"), ("value", 5)):
            changed = deepcopy(host)
            changed["affixes"][index][field] = value
            with TestCase().assertRaises(ValueError):
                separate_marker([changed], records, name)
        with TestCase().assertRaises(ValueError):
            separate_marker([host], {name: {"revid": revision - 1}}, name)
        separate_marker([host], records, name)
        assert host["affixes"] == grants[:index] + grants[index + 1:]
        assert host["printed_effect_note"]


def test_wallwatch_requires_exact_heroic_host_and_ordered_duration():
    from src.nonfunctional_markers import MARKERS, DISABLED_NAMES
    name = "Wallwatch Circlet"
    row = MARKERS[name]
    assert row["position"] == 0 and "Tendon Slice" not in DISABLED_NAMES
    assert row["affixes"][0] == ("Tendon Slice", "Untyped", 6)
    grants = [dict(stat=s, bonus_type=t, value=v) for s, t, v in row["affixes"]]
    host = dict(row["identity"], variant_id=name, source_item=name, affixes=grants)
    records = {name: {"revid": 635751}}
    for changes in (dict(source_item="Legendary Wallwatch Circlet"), dict(variant_id="Other"),
                    dict(ml=29), dict(slot="Other"), dict(wiki_url=""), dict(location_quest="Other"),
                    dict(augment_slots=[]), dict(affixes=grants[1:] + grants[:1]),
                    dict(affixes=grants + grants[:1]), dict(affixes=grants[:1] + grants[:0:-1])):
        with TestCase().assertRaises(ValueError):
            separate_marker([dict(host, **changes)], records, name)
    for index, field, value in ((0, "stat", "Other"), (0, "value", 10),
                                (0, "bonus_type", "Enhancement"), (1, "value", 20)):
        changed = deepcopy(host)
        changed["affixes"][index][field] = value
        with TestCase().assertRaises(ValueError):
            separate_marker([changed], records, name)
    with TestCase().assertRaises(ValueError):
        separate_marker([host], {name: {"revid": 633161}}, name)
    separate_marker([host], records, name)
    assert host["affixes"] == grants[1:]
    assert "Wiki reports" in host["printed_effect_note"]
