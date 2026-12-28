"""#1432 — reject drift at the raw, rendered, typed and output boundaries."""
from copy import deepcopy
import json
from pathlib import Path
from unittest import TestCase

from src.charged_absorption import CARRIER_FILES, apply_receipts, restore_carrier, restore_presence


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
                3376: 8138182854, 3379: 8119999661, 3380: 8119999661, 3381: 8120280220}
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
        if name in CARRIER_FILES:
            entry = restore_carrier(entry, p, typed[name])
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


def test_nine_passive_sources_reconstruct_exactly_once_before_other_owners():
    from src import wiki_affix_carriers as carriers
    from src import charged_absorption as absorption

    directory = carriers.SHARD.parent
    raw = json.loads((directory / "raw/gearplanner_items.json").read_bytes())
    typed = json.loads(carriers.SHARD.read_bytes())["records"]
    expected = dict(name="Spell Absorption clicky", type="Bool", value=1)
    # Raw record, host, revision, printed ordinal and historical carrier index.
    rows = (
        (2163, "Epic Phiarlan Mirror Cloak", 630272, 4, 4),
        (4859, "Legendary Phiarlan Mirror Cloak", 632696, 4, 4),
        (3377, "Jeweled Cloak (level 13)", 650022, 2, 2),
        (3378, "Jeweled Cloak (level 14)", 650017, 2, 2),
        (7792, "The Two-Headed Platinum Piece", 635447, 3, 2),
        (5687, "Mantle of the Worldshaper", 700356, 2, 1),
        (1577, "Dream of the Worldshaper", 715859, 1, 1),
        (4085, "Legendary Dream of the Worldshaper", 715860, 1, 1),
        (1179, "Crystalline Gauntlets", 681172, 2, 2),
    )
    for index, name, revision, ordinal, position in rows:
        item = raw[index]
        assert item["name"] == name and item["affixes"] == []
        assert ("occurrence_source" in item) == (index in (1577, 4085))
        actual_rev, result = carriers.carrier_affixes(item)
        assert actual_rev == revision and result[position] == expected and result.count(expected) == 1
        assert item["affixes"] == []
        for bad in (dict(item, affixes=[expected]), dict(item, affix_carrier_source="partial:lines:changed")):
            with TestCase().assertRaises(ValueError):
                carriers.carrier_affixes(bad)
        if "occurrence_source" in item:
            with TestCase().assertRaises(ValueError):
                carriers.carrier_affixes(dict(item, occurrence_source="changed"))
        path = directory / absorption.CARRIER_FILES[name]
        observation = json.loads(path.read_bytes())["records"][name]
        receipt = typed[name]
        restore = absorption.restore_carrier
        assert restore(item, observation, receipt) == dict(item, affixes=[expected])
        lines = observation["lines"].copy()
        lines[ordinal] += " "
        for bad in (dict(observation, lines=observation["lines"] + [observation["lines"][ordinal]]),
                    dict(observation, lines=lines), dict(observation, item_revision=revision + 1),
                    dict(observation, url="/page/Item:Other"), dict(observation, slot="Ring"),
                    dict(observation, ml=0), dict(observation, name="Other")):
            with TestCase().assertRaises(ValueError):
                restore(item, bad, receipt)
        for label in ("Spell Absorption", "Spell Absorption clicky"):
            with TestCase().assertRaises(ValueError):
                restore(item, observation, dict(receipt, affixes=receipt["affixes"] + [[label, "Bool", 1]]))
        with TestCase().assertRaises(ValueError):
            restore(item, observation, dict(receipt, revid=revision + 1))
        with TestCase().assertRaises(ValueError):
            restore(item, observation, dict(receipt, unread=["unknown"]))


def test_reign_restores_only_the_historic_curse_bool():
    from src import wiki_affix_carriers as carriers

    name = "Demogorgon's Reign"
    directory = carriers.SHARD.parent
    item = json.loads((directory / "raw/gearplanner_items.json").read_bytes())[1356]
    prefix = json.loads((directory / "passive_item_prefix_rows.json").read_bytes())["records"][name]
    typed = json.loads(carriers.SHARD.read_bytes())["records"][name]
    assert item["name"] == name and item["affixes"] == []
    assert item["affix_carrier_source"] == "partial:item:passive:6e8f5438d727d40babca595eb0868dc461a6f8d3b3f62c6f0461d71d34bf6db1"
    encoded = "/page/Item:Demogorgon%27s_Reign"
    assert prefix["url"] == encoded and prefix["item_revision"] == 703543
    assert prefix["lines"] == ["Insightful Fortification +87%", "Insightful Spell Lore V",
                               "Curse Absorption - 10 Charges (Recharged/Day: 10)", "Quality Potency +30"]
    grant = dict(name="Curse Absorption clicky", type="Bool", value=1)
    assert carriers.carrier_affixes(item) == (703543, [
        dict(name="Fortification", type="Insight", value="87"), grant,
        dict(name="Potency", type="Quality", value="30")])
    for url in (encoded, encoded.replace("%27", "'")):
        assert restore_carrier(item, dict(prefix, url=url), typed) == dict(item, affixes=[grant])
    for url in ("https://wrong.example" + encoded, "//other" + encoded, encoded + "?oldid=1",
                encoded.replace("/page/", "/wiki/"), encoded + "_II", encoded.replace("%27", "%2"),
                encoded.replace("%27", "%2527"), encoded.replace("%27", "%2F"), encoded.replace("%27", "%ZZ")):
        with TestCase().assertRaises(ValueError):
            restore_carrier(item, dict(prefix, url=url), typed)
    for bad in (dict(prefix, item_revision=703544), dict(prefix, lines=prefix["lines"][1:])):
        with TestCase().assertRaises(ValueError):
            restore_carrier(item, bad, typed)
    for bad in (dict(typed, revid=703544), dict(typed, affixes=[["Curse Absorption", "Bool", 1]])):
        with TestCase().assertRaises(ValueError):
            restore_carrier(item, prefix, bad)
    for bad in (dict(item, affixes=[grant]), dict(item, affix_carrier_source="partial:item:passive:changed")):
        with TestCase().assertRaises(ValueError):
            carriers.carrier_affixes(bad)


def test_ml12_literal_charge_source_rejects_drift_and_duplicate_ownership():
    from src import wiki_literal_grants as source

    directory = source.SHARD
    item = json.loads((directory / "raw/gearplanner_items.json").read_bytes())[3376]
    name = "Jeweled Cloak (level 12)"
    assert item["name"] == name and item["affixes"] == []
    proof = source._rows(source.RECEIPTS)[name]
    observation = source._rows(directory / "charged_absorption_receipts.json")[name]
    typed = source._rows(directory / "wiki_item_affixes.json")[name]
    original = dict(name="Spell Absorption clicky", type="Bool", value=1)
    assert restore_presence(item, proof, observation, typed) == dict(item, affixes=[original])
    assert observation["lines"] == [None, None, "Spell Absorption - 5 Charges (Recharged/Day: 5)"]
    for field, value in (
        ("name", name + " [End chest]"), ("ml", 23), ("slot", "Ring"), ("item_revision", 650027),
        ("url", "/page/Item:Jeweled_Cloak_(level_23)"), ("lines", observation["lines"][1:]),
        ("lines", [None, None, "Spell Absorption - 5 Charges (Recharged/Day: 1)"]),
        ("tooltip", observation["tooltip"].replace("harmful", "all")),
        ("category", "Curse Absorption items"), ("category_href", "/page/Category:Other"),
        ("receipt", "other"), ("source_revision_url", "other"),
    ):
        with TestCase().assertRaises(ValueError, msg=field):
            restore_presence(item, proof, dict(observation, **{field: value}), typed)
    for bad in (dict(typed, revid=0), dict(typed, affixes=[["Spell Absorption", "Bool", 1]]),
                dict(typed, affixes=[["Spell Absorption clicky", "Bool", 1]])):
        with TestCase().assertRaises(ValueError):
            restore_presence(item, proof, observation, bad)
