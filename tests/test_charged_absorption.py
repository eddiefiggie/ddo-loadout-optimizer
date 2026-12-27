"""#1432 — reject drift at the raw, rendered, typed and output boundaries."""
from copy import deepcopy
import json
from pathlib import Path
from unittest import TestCase

from src.charged_absorption import apply_receipts, restore_presence


def test_charged_absorption_preserves_fallbacks_and_rejects_drift():
    directory = Path(__file__).resolve().parents[1] / "data/seed/compendium"

    def load(name):
        return json.loads((directory / (name + ".json")).read_text(encoding="utf-8"))

    raw = load("raw/gearplanner_items")
    prefixes = load("passive_item_prefix_rows")["records"]
    meta = load("wiki_item_meta")["records"]
    typed = load("wiki_item_affixes")["records"]
    rendered = load("charged_absorption_receipts")
    assert rendered["rule"] == "https://ddowiki.com/index.php?title=Spell_Absorption&oldid=599434"
    observations = rendered["records"]
    receipts = {2163: 8116592657, 4859: 8116592657, 3377: 8117125400, 3378: 8117125400,
                7792: 8117452917, 5687: 8117773261,
                3379: 8119999661, 3380: 8119999661, 3381: 8120280220}
    assert observations.keys() == {raw[i]["name"] for i in receipts}
    for i, comment in receipts.items():
        assert observations[raw[i]["name"]]["receipt"] == (
            f"https://github.com/eddiefiggie/ddo-loadout-optimizer/issues/911#issuecomment-{comment}")
    positions = {1577: (1, 1), 4085: (1, 1), 1179: (2, 2), 1356: (2, 12),
                 2163: (4, 4), 4859: (4, 4), 3377: (2, 5), 3378: (2, 5),
                 7792: (3, 27), 5687: (2, 2), 3379: (2, 4), 3380: (2, 5), 3381: (1, 4)}
    hosts = []
    for index, (_, output) in positions.items():
        entry = raw[index]
        name = entry["name"]
        p = observations[name] if name in observations else prefixes[name]
        if index in (3379, 3380, 3381):
            assert entry["affixes"] == []
            proof = load("literal_item_grants")["records"][name]
            entry = restore_presence(entry, proof, p, typed[name])
            assert entry["affixes"] == [dict(name="Spell Absorption clicky", type="Bool", value=1)]
            with TestCase().assertRaises(ValueError):
                restore_presence(entry, proof, p, typed[name])
            for bad in (dict(p, item_revision=0), dict(p, lines=p["lines"][1:])):
                with TestCase().assertRaises(ValueError):
                    restore_presence(raw[index], proof, bad, typed[name])
        hosts.append(dict(variant_id=name, source_item=name, wiki_url="https://ddowiki.com" + p["url"],
                          ml=p["ml"], minimum_level=p["ml"], slot=p["slot"],
                          affixes=[dict(stat="Other") for _ in range(output)] + [
                              dict(stat=entry["affixes"][0]["name"], bonus_type="Bool",
                                   unit="flat", value=1, eligible=True)]))

    cloak, = [host for host in hosts if host["variant_id"] == raw[3379]["name"]]
    cloak["acquisition_origin"] = "Unknown"
    for route in ("End chest", "Chain end reward"):
        variant = cloak["variant_id"] + " [" + route + "]"
        hosts.append(dict(deepcopy(cloak), variant_id=variant, source_item=variant,
                          acquisition_origin=route, acquisition_base=cloak["variant_id"]))
    for invalid in (hosts[:-1], hosts + [hosts[-1]], hosts[:-1] + [dict(hosts[-1], acquisition_origin="End chest")]):
        with TestCase().assertRaises(ValueError):
            apply_receipts(deepcopy(invalid), raw, meta, typed, prefixes, observations)
    wrong_charges = deepcopy(hosts)
    wrong_charges[-1]["affixes"][-1]["charges"] = 25
    with TestCase().assertRaises(ValueError):
        apply_receipts(wrong_charges, raw, meta, typed, prefixes, observations)
    before = [deepcopy(raw[i]) for i in positions]
    apply_receipts(deepcopy(hosts), raw, meta, typed, prefixes, observations)
    assert before == [raw[i] for i in positions]
    for host, (index, (ordinal, _)) in zip(hosts, positions.items()):
        name = host["variant_id"]
        p = observations[name] if name in observations else prefixes[name]
        raw_drift = ((raw[index]["affixes"][0], "value", 2) if raw[index]["affixes"] else
                     (raw[index], "affixes", [dict(name="Spell Absorption clicky", type="Bool", value=1)]))
        for record, key, bad in (
                raw_drift,
                (meta[name], "revid", 0), (typed[name], "revid", 0),
                (p, "item_revision", 0),
                (p["lines"], ordinal, "Absorption - 99 Charges"),
                (host, "slot", "Ring"), (host, "minimum_level", 0),
                (host["affixes"][-1], "bonus_type", "Enhancement"),
                (host, "affixes", list(reversed(host["affixes"]))),
                (host, "affixes", host["affixes"] * 2)):
            record[key], original = bad, record[key]
            with TestCase().assertRaises(ValueError, msg=(name, key)):
                apply_receipts(deepcopy(hosts), raw, meta, typed, prefixes, observations)
            record[key] = original
