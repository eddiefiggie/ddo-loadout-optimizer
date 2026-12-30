"""#887 — roman-numeral element lores, and the guards that keep the +10 honest.

The correction raises ~100 records by ten. The guards matter more than the
arithmetic: an entry must stop the build the day upstream starts applying the
template's +10 itself, or the catalog over-credits by ten in silence.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src import roman_lore as L  # noqa: E402

DATASET = os.path.join(ROOT, "web", "data", "items.json")


def _rec(name, *affixes):
    return {"name": name, "affixes": [{"name": n, "type": "Equipment", "value": v} for n, v in affixes]}


def _shard(**items):
    return {"items": {k: [{"stat": s, "numeral": r, "from": str(L.roman_to_int(r)),
                           "to": str(L.roman_to_int(r) + 10)} for s, r in v] for k, v in items.items()}}


def _raises(fn, needle):
    try:
        fn()
    except SystemExit as e:
        assert needle in str(e), str(e)
        return
    raise AssertionError(f"expected a build failure mentioning {needle!r}")


def test_roman_to_int():
    assert [L.roman_to_int(s) for s in ("I", "II", "IV", "V", "VI", "IX", "X", "XII")] == [1, 2, 4, 5, 6, 9, 10, 12]


def test_the_bare_numeral_is_raised_by_ten_on_the_base_and_its_upgraded_twin():
    recs = [_rec("Rod", ("Void Lore", "6")), _rec("Rod [Upgraded]", ("Void Lore", "6")), _rec("Other", ("Void Lore", "6"))]
    cov = L.apply(recs, _shard(Rod=[("Void Lore", "VI")]))
    assert [r["affixes"][0]["value"] for r in recs] == ["16", "16", "6"]
    assert cov == {"items": 1, "values_changed": 2, "entries": 1}


def test_universal_spell_lore_and_other_stats_are_untouched():
    recs = [_rec("Fire", ("Lightning Lore", "7"), ("Spell Lore", "8"))]
    L.apply(recs, _shard(Fire=[("Lightning Lore", "VII")]))
    assert [(a["name"], a["value"]) for a in recs[0]["affixes"]] == [("Lightning Lore", "17"), ("Spell Lore", "8")]


def test_an_entry_already_at_plus_ten_means_upstream_fixed_it_and_fails():
    _raises(lambda: L.apply([_rec("Rod", ("Void Lore", "16"))], _shard(Rod=[("Void Lore", "VI")])),
            "delete this entry")


def test_a_moved_value_fails():
    _raises(lambda: L.apply([_rec("Rod", ("Void Lore", "7"))], _shard(Rod=[("Void Lore", "VI")])),
            "the data moved")


def test_an_entry_reaching_no_record_fails():
    _raises(lambda: L.apply([_rec("Other", ("Void Lore", "6"))], _shard(Rod=[("Void Lore", "VI")])),
            "reached no catalog record")


def test_an_entry_whose_numbers_break_the_template_rule_fails():
    bad = {"items": {"Rod": [{"stat": "Void Lore", "numeral": "VI", "from": "6", "to": "15"}]}}
    _raises(lambda: L.apply([_rec("Rod", ("Void Lore", "6"))], bad), "the template's rule")


# ---- the shipped shard ---------------------------------------------------------------

def test_all_shipped_roman_lore_corrections_have_retired():
    shard = L.load()
    assert shard["items"] == {}
    assert L.check_shard(shard) == []


def test_every_exclusion_says_why():
    shard = L.load()
    assert len(shard["no_catalog_affix"]) == 9 and all(x.get("why") for x in shard["no_catalog_affix"])
    assert sum(len(v) for v in shard["not_in_catalog"].values()) == 14
    assert [h["item"] for h in shard["handled_elsewhere"]] == ["Wretched Twilight", "Regalia of the Phoenix"]


# ---- the built dataset -----------------------------------------------------------------

def _built():
    if not os.path.exists(DATASET):
        return None
    with open(DATASET, encoding="utf-8") as fh:
        return json.load(fh)


def _own(data, item, stat):
    return [a["value"] for v in data["items"] if v["source_item"] == item
            for a in v["affixes"] if a.get("name") == stat and not a.get("via")]


def test_the_built_catalog_credits_the_template_value():
    data = _built()
    if data is None:
        return
    assert _own(data, "Pale Rod", "Void Lore") == ["16"]
    assert _own(data, "Epic Halcyonia", "Healing Lore") == ["20"]
    assert _own(data, "Brine Shaman's Staff", "Ice Lore") == ["11"]
    assert _own(data, "Shroud of the Abbot [Upgraded]", "Lightning Lore") == ["15"], "twins inherit the fix"
    # Universal Spell Lore is the +0 case: the build expands it into each element
    # (stamped `via`), and those stay at the numeral while the item's own
    # Lightning Lore VII becomes 17.
    mu = [(a["value"], a.get("via")) for v in data["items"] if v["source_item"] == "St. Mu'Ray's Fire"
          for a in v["affixes"] if a.get("name") == "Lightning Lore"]
    assert sorted(mu, key=str) == sorted([("17", None), ("8", "Spell Lore")], key=str), mu
    # #907 — the weapon entries retired (see the shard test); their values are now the
    # harvest's, which the per-item assertions above still pin.
    assert _own(data, "Regalia of the Phoenix", "Fire Lore") == ["13"]
    assert data["metadata"]["roman_element_lore_coverage"] == {"items": 0, "values_changed": 0, "entries": 0}


def test_shroud_inherits_exact_equipment_poison_companion():
    data = _built()
    assert data is not None, "Build the dataset before checking the Shroud"
    for name in ("Shroud of the Abbot", "Shroud of the Abbot [Upgraded]"):
        item, = [v for v in data["items"] if v["variant_id"] == name]
        assert [(a["name"], a["type"], a["value"], a.get("via"))
                for a in item["affixes"] if a["name"].endswith(" Lore")] == [
            ("Void Lore", "Equipment", "15", None),
            ("Poison Lore", "Equipment", "15", "Void Lore"),
            ("Lightning Lore", "Equipment", "15", None),
        ]


def test_shroud_receipt_rejects_changed_host_revision_or_grant():
    from unittest import TestCase
    from src.harvest_affixes import _shroud_void_lore

    key = ("/page/Item:Shroud_of_the_Abbot", 14, "Cloth armor", "Shroud of the Abbot", "Armor")
    source = {"name": "Negative Lore", "type": "Equipment", "value": "15"}
    assert _shroud_void_lore(key, [source], 708661) is source
    for index, wrong in enumerate(("/page/Item:Other", 13, "Light armor", "Other", "Trinket")):
        with TestCase().assertRaises(ValueError):
            _shroud_void_lore(key[:index] + (wrong,) + key[index + 1:], [source], 708661)
    with TestCase().assertRaises(ValueError):
        _shroud_void_lore(key, [source], 708660)
    for grants in ([], [dict(source, name="Lightning Lore")], [dict(source, type="Insight")],
                   [dict(source, value="5")], [dict(source, via="Spell Lore")], [source, source],
                   [source, dict(source, name="Poison Lore")]):
        with TestCase().assertRaises(ValueError):
            _shroud_void_lore(key, grants, 708661)


def test_verified_roman_void_ownership_and_scope():
    from unittest import TestCase
    from src import wiki_affix_carriers as carriers
    from src.harvest_affixes import _roman_void_source

    directory = carriers.SHARD.parent
    raw = json.loads((directory / "raw/gearplanner_items.json").read_text())
    typed = json.loads(carriers.SHARD.read_text())["records"]
    items = _built()["items"]
    for index, name, revision, pos, rank, amount in (
        (6150, "Pale Rod", 633869, 3, "6", "16"),
        (7121, "Skull Fetish Mask", 718598, 1, "3", "13"),
    ):
        row = raw[index]
        assert row["name"] == name and row["affixes"] == []
        rev, restored = carriers.carrier_affixes(row)
        original = {"name": "Negative Lore", "type": "Equipment", "value": rank}
        assert rev == revision and restored[pos] == original
        receipt = typed[name]
        for corrupted in (dict(receipt, revid=revision + 1), dict(receipt, unread=["Void Lore"]),
                          dict(receipt, affixes=receipt["affixes"][::-1]),
                          dict(receipt, affixes=receipt["affixes"] + [receipt["affixes"][pos]])):
            with TestCase().assertRaises(ValueError):
                carriers._roman_void_tail(row, corrupted)
        with TestCase().assertRaises(ValueError):
            carriers.carrier_affixes(dict(row, affixes=[original]))
        key = carriers.ROMAN_VOID_LORE[name][0]
        source = dict(original, value=amount)
        grants = restored.copy()
        grants[pos] = source
        assert _roman_void_source(key, grants, revision) is source
        for invalid in (restored, grants[::-1], grants + [source], grants + [dict(source, name="Poison Lore")]):
            with TestCase().assertRaises(ValueError):
                _roman_void_source(key, invalid, revision)
        with TestCase().assertRaises(ValueError):
            _roman_void_source(("wrong", *key[1:]), grants, revision)
        item, = [v for v in items if v["variant_id"] == name]
        assert [(a["name"], a["type"], a["value"], a.get("via")) for a in item["affixes"][pos:pos+2]] == [
            ("Void Lore", "Equipment", amount, None), ("Poison Lore", "Equipment", amount, "Void Lore")]


def test_deaths_touch_independent_void_lore_receipt():
    from unittest import TestCase
    from src import harvest_affixes as harvest, wiki_affix_carriers as carriers
    from src import wiki_literal_grants as literal
    from src.vocabulary import _item_affixes

    name = "Death's Touch"
    raw = json.loads((literal.SHARD / "raw/gearplanner_items.json").read_text())[1274]
    assert raw["name"] == name and raw["affixes"] == []
    typed = literal._rows(carriers.SHARD)[name]
    prefix = literal._rows(literal.SHARD / "passive_item_prefix_rows.json")[name]
    proof = literal._rows(literal.SHARD / "void_lore_effect_receipts.json")[name]
    spike = literal._rows(literal.RECEIPTS)[name]
    assert proof["revision"] == 742294
    assert proof["source_revision_url"] == "https://ddowiki.com/index.php?title=Item:Death%27s_Touch&oldid=742294"
    assert proof["retained_revision"] == prefix["item_revision"] == spike["revision"] == typed["revid"] == 690585
    assert (proof["printed_index"], proof["typed_index"]) == (5, 3)
    assert proof["ordered_labels"][4:8] == ["Nullification +84", "Void Lore IV", "Taint of Evil", "Suppressed Power"]
    assert proof["tooltip"] == ("Void Lore IV: Passive: Your Negative Energy and Poison spells gain a 14% "
                                "Equipment bonus to their chance to critical hit.")
    assert typed["affixes"][3] == ["Negative Lore", "Equipment", 14]
    rank = dict(name="Negative Lore", type="Equipment", value="4")
    assert literal.resolve_raw(raw)["affixes"] == [dict(name="Negative Energy Spike", type="Bool", value=1), rank]
    restored = _item_affixes(raw)
    assert restored[4] == rank and restored.count(rank) == 1
    assert not any(a["name"] == "Poison Lore" for a in restored)

    def reject(host=raw, receipt=typed, old=spike, direct=proof, adjacent=prefix):
        with TestCase().assertRaises(ValueError):
            carriers._roman_void_tail(host, receipt, old, direct, adjacent)

    for k, v in (("revision", 690585), ("retained_revision", 742294), ("printed_index", 4),
                 ("typed_index", 2), ("category", "Void Lore VI"), ("name", "Pale Rod"),
                 ("ordered_labels", proof["ordered_labels"][::-1]), ("upgrade_only", [])):
        reject(direct=dict(proof, **{k: v}))
    for text in (" and Poison", "14%", "Equipment", "Passive"):
        reject(direct=dict(proof, tooltip=proof["tooltip"].replace(text, "")))
    reject(host=dict(raw, affixes=[rank]))
    reject(host=dict(raw, ml=17))
    reject(host=dict(raw, url="/page/Item:Other"))
    reject(host=dict(raw, affix_carrier_source="changed"))
    reject(receipt=dict(typed, revid=742294))
    reject(receipt=dict(typed, affixes=typed["affixes"] + [typed["affixes"][3]]))
    reject(adjacent=dict(prefix, lines=prefix["lines"][::-1]))
    for bad in (dict(spike, residual=literal.digest([])), dict(spike, occurrences=[])):
        reject(host=dict(raw, literal_wiki_source=literal.digest(bad)), old=bad)

    key = harvest.ROMAN_VOID_LORE[name][0]
    source = dict(rank, value="14")
    host = dict(name=name, ml=18, slot="Weapon", type="Sickles", url=prefix["url"], affixes=restored)
    (projected,), _ = harvest.apply([host], {"records": {name: typed}})
    grants = projected["affixes"]
    assert grants[5:7] == [source, dict(source, name="Poison Lore", via="Void Lore")]
    grants = grants[:6] + grants[7:]
    assert harvest._roman_void_source(key, grants, 690585) == source
    with TestCase().assertRaises(ValueError):
        harvest._roman_void_source(key, grants + [dict(source, name="Poison Lore")], 690585)
    with TestCase().assertRaises(ValueError):
        harvest._roman_void_source(key, grants, 742294)
