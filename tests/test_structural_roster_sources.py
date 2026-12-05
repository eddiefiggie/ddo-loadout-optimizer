"""Physical source deletion, ordered roster identity and refresh parity."""
import hashlib
import json
from pathlib import Path

from src import harvest_meta as HM, planner_items
from scripts import load_harvest as LH


def test_structural_owners_reproduce_the_entire_reviewed_roster():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [item for item in raw if "structure_source" in item]
    linked = [item for item in raw if "url_source" in item]
    assert len(owned) == 8205 and all(not {"ml", "slot", "type"}.intersection(r) for r in owned)
    assert len(linked) == 1393 + 2251 and all("url" not in r for r in linked)
    restored = list(HM.resolve_quest_sources(HM.resolve_structure(raw)))
    assert len(restored) == 8222
    assert LH.seed_titles(raw) == LH.seed_titles(restored)
    # Frozen SHA of the fully restored input from reviewed main d5e2f003;
    # checks all fields, row order, field order and duplicate copies.
    serialized = json.dumps(restored, ensure_ascii=True, indent=4).encode()
    assert hashlib.sha256(serialized).hexdigest() == "6a747bef441f4ab8e3f9b3b87056cd768961bd22e271f5c9b41632cf51649a82"


def test_structural_owner_requires_revision_values_and_an_exact_url_identity():
    base = {"name": "A", "structure_source": "wiki", "url_source": "wiki"}
    receipt = {"ml": 8, "type": "Daggers", "slot": "Weapon", "revid": 123}
    key = ("A", 8, "Daggers", "Weapon")
    paths = {key: "/page/Item:A"}
    def resolve(item, meta, links):
        return list(HM.resolve_structure([item], {"records": {"A": meta}}, links))
    assert resolve(base, receipt, paths)[0]["url"] == paths[key]
    for item, meta, links in [
        (base, {}, paths), (base, dict(receipt, revid=None), paths),
        (base, dict(receipt, slot=""), paths), (base, dict(receipt, ml=9), paths),
        (base, receipt, {}), (dict(base, url=paths[key]), receipt, paths),
        (dict(base, ml=8), receipt, paths), (dict(base, type="Daggers"), receipt, paths),
        (dict(base, slot="Weapon"), receipt, paths),
    ]:
        try:
            resolve(item, meta, links)
        except ValueError:
            continue
        raise AssertionError("unverified, duplicate or mismatched source was accepted")


def test_minor_artifact_requires_its_own_listed_path_and_ml():
    item = {"name": "A", "ml": 32, "url": "/page/Item:A", "artifact_source": "wiki"}
    key = (item["url"], item["ml"])
    assert list(HM.resolve_structure([item], artifact_roster={key}))[0]["artifact"] is True
    for row, keys in [(item, set()), (dict(item, ml=31), {key}), (dict(item, artifact=True), {key})]:
        try:
            list(HM.resolve_structure([row], artifact_roster=keys))
        except ValueError as exc:
            assert "Minor Artifact" in str(exc)
        else:
            raise AssertionError("an unverified artifact flag was accepted")


def test_item_link_and_pack_require_both_independent_sources():
    from src import adventure_packs
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    links = [r for r in raw if r.get("url_source") == "wiki_item_revision"]
    packs = [r for r in raw if "pack_source" in r]
    assert len(links) == 2251 and all("url" not in r for r in links)
    assert len(packs) == 3525 and all("pack" not in r for r in packs)
    assert sum("url" in r for r in raw) == 4578
    assert sum("pack" in r for r in raw) == 325
    item = next(r for r in links if r["name"] == "Adamantine Knuckles (level 12)")
    shard = HM.load()
    receipt = shard["records"][item["name"]]
    paths = HM.revision_item_paths()
    real = next(HM.resolve_structure([item], shard, revision_paths=paths))
    key = (real["name"], 12, "Handwraps", "Weapon", 672318)
    assert real["url"] == paths.pop(key)
    for changed, evidence, index in [
        (item, receipt, paths),
        (item, dict(receipt, revid=1), {key: real["url"]}),
        (dict(item, url=real["url"]), receipt, {key: real["url"]}),
    ]:
        try:
            next(HM.resolve_structure([changed], {"records": {item["name"]: evidence}}, revision_paths=index))
        except ValueError as exc:
            assert "revisioned item URL" in str(exc)
        else:
            raise AssertionError("unverified item URL was accepted")

    quest = "A Cabal for One"
    mapping = adventure_packs.load()
    assert next(HM.resolve_quest_sources([real], shard, pack_mapping=mapping))["pack"] == "Ruins of Gianthold"
    for changed, quests, lookup in [
        (real, [quest], {}),
        (real, [quest], {quest: {"pack": "Ruins of Gianthold"}}),
        (real, [quest, "Other"], {quest: mapping[quest], "Other": dict(mapping[quest], pack="Different")}),
        (dict(real, pack="Ruins of Gianthold"), [quest], mapping),
    ]:
        try:
            next(HM.resolve_quest_sources([changed], {"records": {real["name"]: dict(receipt, quests=quests)}},
                                         pack_mapping=lookup))
        except ValueError as exc:
            assert "pack" in str(exc)
        else:
            raise AssertionError("unverified pack owner was accepted")


def test_fixed_socket_hosts_require_exact_complete_evidence():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if r.get("socket_source") == "wiki"]
    assert len(owned) == 3462 and all("crafting" not in r for r in owned)
    lists = HM.fixed_host_sockets()
    assert len(lists) == 3379
    assert all(key[1] != "Black Wolfskin Cloak" for key in lists)
    host = next(r for r in owned if r["name"] == "Cloak of Ice")
    assert next(HM.resolve_structure([host]))["crafting"] == ["Yellow Augment Slot", "Colorless Augment Slot"]
    for row, receipts in [(host, {}), (dict(host, crafting=[]), lists),
                          (dict(host, augmentUpgrades={}), lists)]:
        try:
            next(HM.resolve_structure([row], socket_lists=receipts))
        except ValueError as exc:
            assert "fixed socket ownership" in str(exc)
        else:
            raise AssertionError("missing or duplicate socket evidence accepted")

def test_mixed_socket_sources_preserve_prefix_and_reject_duplicate_socket():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    mixed = [r for r in raw if r.get("socket_source") == "wiki_tail"]
    assert len(mixed) == 688
    assert len(HM.fixed_host_sockets("owned socket tail")) == 681
    for item in mixed:
        assert all(not marker.endswith(" Augment Slot") for marker in item["crafting"])
    host = next(r for r in mixed if r["name"] == "Downcast Stoic Cloak")
    assert next(HM.resolve_structure([host]))["crafting"] == host["crafting"] + [
        "Sun Augment Slot", "Blue Augment Slot"]
    for prefix in ([], host["crafting"] + ["Blue Augment Slot"]):
        try:
            next(HM.resolve_structure([dict(host, crafting=prefix)]))
        except ValueError as exc:
            assert "socket tail ownership" in str(exc)
        else:
            raise AssertionError("invalid split socket ownership accepted")

def test_moon_order_requires_unique_terminal_receipt():
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    header = "item_path,ml,category,slot,ordered_colors,source_kind,revision,status"
    with TemporaryDirectory() as tmp, patch.object(HM, "SHARD_PATH", str(Path(tmp) / "fixture")):
        for colors in ("Moon|Blue", "Moon|Moon", "Blue", "Moon"):
            receipt = f"/page/Item:Test,4,Neck items,Necklace,{colors},category,206376,owned moon-first"
            (Path(tmp) / "fixed_host_sockets.csv").write_text(f"{header}\n{receipt}\n")
            try:
                HM.fixed_host_sockets()
            except ValueError as error:
                assert "invalid Moon ordering receipt" in str(error)
            else:
                raise AssertionError("invalid Moon order accepted")


def test_long_bow_socket_receipts_preserve_both_catalog_copies_and_positions():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    pairs = {}
    positions = []
    for index, (source, item) in enumerate(zip(raw, HM.resolve_structure(raw), strict=True)):
        if item["type"] == "Long Bows" and source.get("socket_source") in ("wiki", "wiki_tail"):
            path = item["url"]
            pairs.setdefault(path, []).append(item)
            positions.append((index, path))

    assert len(pairs) == 90
    for path, copies in pairs.items():
        assert len(copies) == 2 and copies[0] == copies[1], path
    # Ordered (catalog index, literal URL) pairs from the pre-transfer .4 roster.
    assert hashlib.sha256(json.dumps(positions).encode()).hexdigest() == (
        "de7e2744c02e944d5ba315ec2efff69c3d52a1277fc222928879d43ecc7254be"
    )


def test_slave_lords_blank_menus_require_exact_dual_slot_receipts():
    from src.slavers import BLANK_REVISIONS

    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    blanks = [x for x in raw if "slavers_blank_source" in x]
    assert len(blanks) == 12
    assert all(x["crafting"] == ["Green Augment Slot"] for x in blanks)
    records = HM.load()["records"]
    restored = list(HM.resolve_structure(blanks))
    for name in BLANK_REVISIONS:
        pair = [x for x in restored if x["name"] == name]
        assert len(pair) == 2 and {x["slot"] for x in pair} == set(records[name]["worn_slots"])
        assert pair[0]["crafting"] == pair[1]["crafting"] and len(pair[0]["crafting"]) == 6

    host = next(x for x in blanks if x.get("slot") == "Belt")
    for changes in ({"ml": 9}, {"url": "/page/Item:Shackles"}, {"slot": "Boots"},
                    {"type": "Feet items"}, {"crafting": ["Slaver's Extra Slot"]}):
        try:
            list(HM.resolve_structure([dict(host, **changes)]))
        except ValueError:
            continue
        raise AssertionError(f"Invalid blank accepted: {changes}")
