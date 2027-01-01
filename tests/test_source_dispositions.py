"""#911: fail closed if an outstanding grant or the exact published mapping drifts."""
import json
from unittest import TestCase

from src.source_dispositions import LEDGER, apply


def test_dispositions_require_complete_ordered_raw_and_variant_identity():
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    raw = json.loads((LEDGER.parent / "raw/gearplanner_items.json").read_text(encoding="utf-8"))
    meta = json.loads((LEDGER.parent / "wiki_item_meta.json").read_text(encoding="utf-8"))["records"]
    hosts = {d["variant"]: dict(variant_id=d["variant"], source_item=d["source"], ml=d["ml"],
                                slot=d["slot"], wiki_url=d["url"]) for d in ledger if d["variant"]}
    items = list(hosts.values())
    apply(items, raw, meta, ledger)
    assert sum(bool(v.get("source_pending")) for v in items) == 225
    for change in (dict(revision=0), dict(raw=1), dict(position=1), dict(variant="Other"),
                   dict(grant=dict(ledger[0]["grant"], value="99")), dict(decision="warning")):
        with TestCase().assertRaises(ValueError):
            apply(items, raw, meta, [dict(ledger[0], **change), *ledger[1:]])
    with TestCase().assertRaises(ValueError):
        apply(items, raw, meta, ledger[:-1])
    with TestCase().assertRaises(ValueError):
        apply(items + [dict(items[0], variant_id="Unreviewed sibling")], raw, meta, ledger)
