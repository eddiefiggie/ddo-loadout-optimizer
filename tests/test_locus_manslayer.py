"""Reject changes to the scope of the #1299 item-specific Wiki receipt."""
from copy import deepcopy
from unittest import TestCase
from src import locus_manslayer as locus


def test_locus_marker_requires_exact_identity_revision_and_printed_occurrence():
    host = dict(variant_id=locus.HOST, source_item=locus.HOST, ml=27, slot="Necklace",
                type="Neck items", wiki_url="https://ddowiki.com/page/Item:Epic_Locus_of_Vol",
                affixes=[dict(stat=x, bonus_type="Bool", value=1)
                         for x in ("Taint of Evil", "Fearsome", "Blood Rage", "Manslayer")])
    record = {locus.HOST: {"revid": 693990}}
    for changes in (dict(source_item="Locus of Vol"), dict(ml=26), dict(slot="Weapon"),
                    dict(affixes=host["affixes"][::-1]), dict(affixes=host["affixes"] * 2),
                    dict(affixes=host["affixes"][:3] + [dict(stat="Manslayer", bonus_type="Insight", value=1)])):
        with TestCase().assertRaises(ValueError):
            locus.separate_marker([{**host, **changes}], record)
    with TestCase().assertRaises(ValueError):
        locus.separate_marker([host], {locus.HOST: {"revid": 1}})
    other = {**deepcopy(host), "variant_id": "Other item"}
    baseline = deepcopy(other)
    locus.separate_marker([host, other], record)
    assert [a["stat"] for a in host["affixes"]] == ["Taint of Evil", "Fearsome", "Blood Rage"]
    assert host["printed_effect_note"] == locus.NOTE
    assert other == baseline
