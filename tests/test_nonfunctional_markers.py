"""#1460: a printed bug report must match the exact retained host and marker."""
from copy import deepcopy
from unittest import TestCase
from src.nonfunctional_markers import separate_markers


def test_music_box_requires_exact_host_revision_slots_and_unique_bool():
    name = "Broken Music Box"
    marker = dict(stat="Cacophonic Guard, when all augments slots are filled.", bonus_type="Bool", value=1)
    box = dict(variant_id=name, source_item=name, slot="Trinket", type="Trinket items",
               ml=24, location_quest="Precious Cargo", augment_slots=["Yellow", "Blue", "Colorless"],
               wiki_url="https://ddowiki.com/page/Item:Broken_Music_Box", affixes=[marker])
    retained = {name: {"revid": 628796}}
    for changes in (dict(variant_id="Other"), dict(ml=23), dict(printed_effect_note="Other"),
                    dict(location_quest="Other"), dict(augment_slots=["Blue"]), dict(affixes=[]),
                    dict(affixes=[marker, marker]), dict(affixes=[dict(marker, bonus_type="Insight")]),
                    dict(affixes=[dict(marker, value=2)]), dict(affixes=[dict(marker, stat="Cacophonic Guard")])):
        with TestCase().assertRaises(ValueError):
            separate_markers([dict(box, **changes)], retained)
    with TestCase().assertRaises(ValueError):
        separate_markers([box], {name: {"revid": 741854}})
    other = dict(box, source_item="Other", variant_id="Other")
    with TestCase().assertRaises(ValueError):
        separate_markers([box, other], retained)
    other["affixes"] = [dict(marker, stat="Cacophonic Guard")]
    original = deepcopy(other)
    separate_markers([box, other], retained)
    assert box["affixes"] == [] and "U48" in box["printed_effect_note"]
    assert other == original
