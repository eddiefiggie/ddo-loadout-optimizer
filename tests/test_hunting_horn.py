import json
from copy import deepcopy
from unittest import TestCase

from src import harvest_meta, hunting_horn as horn


def test_horn_receipt_requires_separate_effects_and_revision():
    receipt = json.loads(horn.RECEIPT.read_text())
    records = harvest_meta.load()["records"]
    host = dict(variant_id=horn.HOST, source_item=horn.HOST, ml=31, type="Trinket items",
                slot="Trinket", wiki_url="https://ddowiki.com" + receipt["url"],
                affixes=[dict(stat=name, bonus_type="Bool", value=1)
                         for name in ["Summon Legendary Dinosaur clicky", horn.MARKER]])
    for change in [dict(name="Other"), dict(revision=720045), dict(tooltip=""),
                   dict(marker="Summon Legendary Dinosaur"), dict(activation=horn.MARKER)]:
        with TestCase().assertRaises(ValueError):
            horn.separate_marker([deepcopy(host)], records, {**receipt, **change})
    for change in [dict(ml=30), dict(source_item="Other"), dict(affixes=host["affixes"][1:])]:
        with TestCase().assertRaises(ValueError):
            horn.separate_marker([{**host, **change}], records, receipt)
    with TestCase().assertRaises(ValueError):
        horn.separate_marker([host, dict(host, variant_id="Other")], records, receipt)
    horn.separate_marker([host], records, receipt)
    assert host["affixes"] == [dict(stat="Summon Legendary Dinosaur clicky", bonus_type="Bool", value=1)]
    assert host["printed_effect_note"] == horn.MARKER + " — No effect."
