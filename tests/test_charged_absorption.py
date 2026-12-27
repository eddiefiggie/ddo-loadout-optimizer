"""#1432 — reject drift at the raw, rendered, typed and output boundaries."""
from copy import deepcopy
import json
from pathlib import Path
from unittest import TestCase

from src.charged_absorption import apply_receipts


def test_charged_absorption_preserves_fallbacks_and_rejects_drift():
    directory = Path(__file__).resolve().parents[1] / "data/seed/compendium"

    def load(name):
        return json.loads((directory / (name + ".json")).read_text(encoding="utf-8"))

    raw = load("raw/gearplanner_items")
    prefixes = load("passive_item_prefix_rows")["records"]
    meta = load("wiki_item_meta")["records"]
    typed = load("wiki_item_affixes")["records"]
    positions = {1577: 1, 4085: 1, 1179: 2, 1356: 2}
    hosts = []
    for index in positions:
        entry = raw[index]
        name = entry["name"]
        p = prefixes[name]
        hosts.append(dict(variant_id=name, source_item=name, wiki_url="https://ddowiki.com" + p["url"],
                          ml=p["ml"], minimum_level=p["ml"], slot=p["slot"],
                          affixes=[dict(stat=entry["affixes"][0]["name"], bonus_type="Bool",
                                        unit="flat", value=1, eligible=True)]))

    before = [deepcopy(raw[i]) for i in positions]
    apply_receipts(deepcopy(hosts), raw, meta, typed, prefixes)
    assert before == [raw[i] for i in positions]
    for host, (index, ordinal) in zip(hosts, positions.items()):
        name = host["variant_id"]
        for record, key, bad in (
                (raw[index]["affixes"][0], "value", 2),
                (meta[name], "revid", 0), (typed[name], "revid", 0),
                (prefixes[name], "item_revision", 0),
                (prefixes[name]["lines"], ordinal, "Absorption - 99 Charges"),
                (host, "slot", "Ring"), (host, "minimum_level", 0),
                (host["affixes"][0], "bonus_type", "Enhancement"),
                (host, "affixes", host["affixes"] * 2)):
            record[key], original = bad, record[key]
            with TestCase().assertRaises(ValueError, msg=(name, key)):
                apply_receipts(deepcopy(hosts), raw, meta, typed, prefixes)
            record[key] = original
