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
    assert len(owned) == 8222 and all(not {"ml", "slot", "type"}.intersection(r) for r in owned)
    assert len(linked) == 1393 + 2251 + 2421 + 1397 + 107 + 64 + 51 + 52 + 42 + 40 + 35 + 35 + 32 + 30 + 3 + 47 + 53 + 30 + 9 + 33 + 17 + 32 + 19 + 21 + 8 and all("url" not in r for r in linked)
    restored = list(HM.resolve_quest_sources(HM.resolve_structure(raw)))
    assert len(restored) == 8222
    assert LH.seed_titles(raw) == LH.seed_titles(restored)
    def digest(records):
        return hashlib.sha256(json.dumps(records, ensure_ascii=True, indent=4).encode()).hexdigest()

    # #1366: reverse only the 23 low-level Extra markers removed from
    # the reviewed roster. Every other field must still match the old hashes.
    from src.rune_arm_craftability import EXTRA, PREFIX_SUFFIX
    low = [r for source, r in zip(raw, restored)
           if "rune_arm_essence_source" in source and 1 <= r["ml"] < 10]
    assert len(low) == 23
    for r in low:
        assert r["crafting"][:2] == list(PREFIX_SUFFIX) and EXTRA not in r["crafting"]
        r["crafting"].insert(0, EXTRA)

    # .10 retires three stale intermediate projections while preserving
    # already-correct public values. Pin the entire current ordered array,
    # then reverse only the three verified changes for the historical checks.
    assert digest(restored) == "696cf7a92c3d44c53fffb77f301297664cf67d2601ba2576d88fd55c9e3de417"
    for index, name in ((4700, "Legendary Madness of the Demon Lords"), (4791, "Legendary Null Blade")):
        item = restored[index]
        assert item["name"] == name
        assert item["affixes"][0] == {"name": "Enhancement Bonus (Weapon)", "type": "Enhancement", "value": "+16"}
        item["affixes"][0]["value"] = "+5"
    palisade = restored[6153]
    assert palisade["name"] == "Palisade, the Ward of Karliath"
    assert palisade["affixes"][2] == {"name": "Curse Absorption", "type": "Bool", "value": 1}
    palisade["affixes"][2]["name"] = "Curse Absorption clicky"
    # All other raw restorations must still match the previous complete
    # ordered roster; preserve every historical hash below.
    # #1261 changes only the independently sourced Fiddle artifact flag.
    assert digest(restored) == "9ab4e3a9bf03a684be8f86a0ef4015842b19fbcab0f0c04d8e04c92e1f564cfb"
    fiddle = restored[3265]
    assert fiddle["name"] == "Hyrsam's Fiddle" and fiddle.pop("artifact") is True
    assert digest(restored) == "d303a11982443030ffbc4d6571dfae6106c890386b1c825f6e013d63c7e3523d"
    # U75 preview-only items have no live acquisition pack.
    for index, suffix in enumerate(("Buckler", "Large Shield", "Small Shield", "Tower Shield"), 803):
        entry = restored[index]
        assert entry["name"] == "Cataclysmic " + suffix and "pack" not in entry
        entry["pack"] = "Lamordia"
        restored[index] = dict(sorted(entry.items()))
    assert digest(restored) == "797821a5e206697120f60fbcfca7d1d8e07189c1f843438bfe2bf291069bdb3f"
    import csv
    with Path("docs/wiki-evidence/december-6-pack-corrections.csv").open(newline="") as stream:
        corrections = list(csv.DictReader(stream))
    assert len({row["index"] for row in corrections}) == len(corrections) == 155
    for row in corrections:
        item = restored[int(row["index"])]
        assert [item[k] for k in ("url", "ml", "type", "slot", "pack", "quests")] == [
            row["path"], int(row["ml"]), row["type"], row["slot"], row["pack"], [row["source"]]]
        item["pack"] = row["previous_pack"]
    assert digest(restored) == "3e47f48401b17db470dc8abd4437f2606b90f79ea6a71bda1c40c6502520cd5c"
    # Undo only the reviewed levels at their original positions.
    for index, name, ml in (
        (565, "Bottled Fear", 5), (948, "Cloak of Night (level 12)", 12),
        (949, "Cloak of Night (level 16)", 16), (950, "Cloak of Night (level 4)", 4),
        (951, "Cloak of Night (level 8)", 8), (1901, "Epic Cloak of Night (level 20)", 20),
        (1902, "Epic Cloak of Night (level 24)", 24), (1903, "Epic Cloak of Night (level 28)", 28),
    ):
        assert (restored[index]["name"], restored[index]["ml"]) == (name, ml)
        restored[index]["ml"] = 1
    assert digest(restored) == "6a747bef441f4ab8e3f9b3b87056cd768961bd22e271f5c9b41632cf51649a82"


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
    assert len(packs) == 3816 and all("pack" not in r for r in packs)
    assert not any("url" in r for r in raw)
    assert sum("reward_pack_source" in r for r in raw) == 30
    assert all("pack" not in r for r in raw)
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
    assert len(owned) == 5336 and all("crafting" not in r for r in owned)
    lists = HM.fixed_host_sockets()
    assert len(lists) == 5241
    alias = ("/page/Item:Legendary_Alchemical_Battleaxe", "Legendary Alchemical Battleaxe", 29, "Battle Axes", "Weapon")
    assert lists[alias] == ["Red Augment Slot"]
    assert next(v for k, v in lists.items() if k[1] == "Legendary Sight of the Sleepwalker") == ["Blue Augment Slot"]
    assert next(v for k, v in lists.items() if k[1] == "Black Wolfskin Cloak") == [
        "Green Augment Slot", "Yellow Augment Slot"]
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
    assert len(mixed) == 955
    assert len(HM.fixed_host_sockets("owned socket tail")) == 948
    for item in mixed:
        assert all(not marker.endswith(" Augment Slot") for marker in item.get("crafting", []))
    host = next(r for r in mixed if r["name"] == "Downcast Stoic Cloak")
    assert "back_prefix_source" in host and "crafting" not in host
    expected = ["Dolorous (Accessory)", "Melancholic (Accessory)"]
    assert next(HM.resolve_structure([host]))["crafting"] == expected + [
        "Sun Augment Slot", "Blue Augment Slot"]
    for prefix in ([], expected + ["Blue Augment Slot"]):
        try:
            next(HM.resolve_structure([dict(host, crafting=prefix)]))
        except ValueError as exc:
            assert "duplicate accessory crafting prefix" in str(exc)
        else:
            raise AssertionError("invalid split socket ownership accepted")

def test_moon_order_requires_unique_terminal_receipt():
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    header = "item_path,ml,category,slot,ordered_colors,source_kind,revision,status"
    with TemporaryDirectory() as tmp, patch.object(HM, "SHARD_PATH", str(Path(tmp) / "fixture")):
        (Path(tmp) / "socket_export_order.csv").write_text("item_path,receipt_sha256,positions\n")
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

    assert len(pairs) == 102
    for path, copies in pairs.items():
        assert len(copies) == 2 and copies[0] == copies[1], path
    assert hashlib.sha256(json.dumps(positions).encode()).hexdigest() == (
        "bcd6f56072874cec5bd56dd4a247f8f89a2a6290f61b6f9ff29070dced4f5139"
    )
    # Keep the original 90-pair baseline independently pinned as well.
    new_paths = HM._socket_export_orders(Path(planner_items.RAW_PATH).parent.parent)
    positions = [(i, path) for i, path in positions if path not in new_paths]
    assert len(positions) == 180
    assert hashlib.sha256(json.dumps(positions).encode()).hexdigest() == (
        "de7e2744c02e944d5ba315ec2efff69c3d52a1277fc222928879d43ecc7254be"
    )


def test_slave_lords_blank_menus_require_exact_dual_slot_receipts():
    from unittest.mock import patch
    from src.slavers import BLANK_REVISIONS, STATION_SOCKET_CHOICES

    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    blanks = [x for x in raw if "slavers_blank_source" in x]
    assert len(blanks) == 12
    assert all("crafting" not in x for x in blanks)
    assert STATION_SOCKET_CHOICES == ("Colorless", "Blue", "Yellow", "Green")
    records = HM.load()["records"]
    restored = list(HM.resolve_structure(blanks))
    for name in BLANK_REVISIONS:
        pair = [x for x in restored if x["name"] == name]
        assert len(pair) == 2 and {x["slot"] for x in pair} == set(records[name]["worn_slots"])
        assert pair[0]["crafting"] == pair[1]["crafting"] and len(pair[0]["crafting"]) == 6

        assert pair[0]["crafting"][-1:] == ["Green Augment Slot"]

    host = next(x for x in blanks if x["name"] == "Chains" and x["structure_source"] == "wiki_slavers_alternate")
    for changes in ({"worn_slots": ["Necklace"]}, {"worn_slots": ["Necklace", "Boots"]},
                    {"revid": 1}, {"ml": 28}, {"slot": "Belt"}):
        bad = {"records": {"Chains": dict(records["Chains"], **changes)}}
        try:
            next(HM.resolve_structure([host], bad))
        except ValueError:
            continue
        raise AssertionError(f"Changed alternate-slot receipt accepted: {changes}")
    with patch("src.slavers.STATION_SOCKET_CHOICES", ("Colorless", "Blue", "Yellow")):
        try:
            list(HM.resolve_structure([host]))
        except ValueError as exc:
            assert "missing from station menu" in str(exc)
        else:
            raise AssertionError("Unsupported finished configuration accepted")
    for changes in ({"name": "Unsupported blank"}, {"crafting": ["Green Augment Slot"]},
                    {"augmentUpgrades": {}}, {"ml": 9}, {"url": "/page/Item:Shackles"}, {"slot": "Boots"},
                    {"type": "Feet items"}, {"crafting": ["Slaver's Extra Slot"]}):
        try:
            list(HM.resolve_structure([dict(host, **changes)]))
        except ValueError:
            continue
        raise AssertionError(f"Invalid blank accepted: {changes}")


def test_socket_export_policy_requires_original_receipt_and_valid_positions():
    from tempfile import TemporaryDirectory
    from unittest.mock import patch

    path = "/page/Item:Black_Wolfskin_Cloak"
    receipt = f"{path},5,Back items,Cloak,Yellow|Green,category,206371,owned export"
    digest = "23d93fc0ce6ff348805f80c4de75e2b1c752d15670a888d02e2e144aa99fd7f0"
    policy = f"{path},{digest},2|1"
    key = (path, "Black Wolfskin Cloak", 5, "Back items", "Cloak")
    with TemporaryDirectory() as tmp, patch.object(HM, "SHARD_PATH", str(Path(tmp) / "fixture")):
        def load(source, order):
            (Path(tmp) / "fixed_host_sockets.csv").write_text(
                "item_path,ml,category,slot,ordered_colors,source_kind,revision,status\n" + source + "\n")
            (Path(tmp) / "socket_export_order.csv").write_text("item_path,receipt_sha256,positions\n" + (order + "\n" if order else ""))
            return HM.fixed_host_sockets()
        item = receipt.replace(",category,", ",item,").replace("owned export", "owned")
        none_key = (path, key[1], 1, key[3], key[4])
        assert load(item.replace(",5,", ",None,"), "")[none_key] == ["Yellow Augment Slot", "Green Augment Slot"]
        for invalid_ml in ("", "???", "unknown", "null"):
            try:
                load(item.replace(",5,", f",{invalid_ml},"), "")
            except ValueError as exc:
                assert "minimum level" in str(exc)
            else:
                raise AssertionError(f"Accepted unverified minimum level {invalid_ml!r}")
        assert load(receipt, policy)[key] == ["Green Augment Slot", "Yellow Augment Slot"]
        for source, order in [
            ("", policy), (receipt, ""), (receipt, policy + "\n" + policy),
            (receipt.replace("206371", "206372"), policy),
            (receipt.replace("Yellow|Green", "Green|Yellow"), policy),
            (receipt.replace("Yellow|Green", "Yellow|Yellow"), policy),
            (receipt.replace(",5,", ",6,"), policy),
            (receipt.replace("Cloak,Yellow", "Boots,Yellow"), policy),
            (receipt.replace("Black_Wolfskin", "White_Wolfskin"), policy),
            (receipt.replace("owned export", "owned"), policy),
            (receipt, policy.replace("2|1", "2|2")),
            (receipt, policy.replace("2|1", "2")),
            (receipt, policy.replace("2|1", "3|1")),
            (receipt, policy.replace("2|1", "0|1")),
        ]:
            try:
                load(source, order)
            except ValueError:
                continue
            raise AssertionError(f"Invalid socket export binding accepted: {source}, {order}")


def test_export_policy_keeps_magewright_prefix_and_thirteen_positions():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    names = {"Legendary Magewright's Cloak", "Thirteen", "Legendary Thirteen"}
    hosts = {r["name"]: r for r in raw if r["name"] in names}
    cloak = hosts["Legendary Magewright's Cloak"]
    assert "crafting" not in cloak and cloak["finish_source"] == 689657
    assert next(HM.resolve_structure([cloak]))["crafting"] == [
        "Nearly Finished", "Yellow Augment Slot", "Blue Augment Slot"]
    for name in ("Thirteen", "Legendary Thirteen"):
        assert "crafting" not in hosts[name]
        assert next(HM.resolve_structure([hosts[name]]))["crafting"] == [
            color + " Augment Slot" for color in
            ("Green", "Orange", "Purple", "Red", "Yellow", "Blue", "Colorless")]


def test_socket_export_policy_rejects_malformed_data_rows():
    from tempfile import TemporaryDirectory

    header = "item_path,receipt_sha256,positions\n"
    path = '"/page/Item:Example,_Test"'
    digest = "ab" * 32
    valid = f"{path},{digest},2|1"
    with TemporaryDirectory() as directory:
        table = Path(directory) / "socket_export_order.csv"
        table.write_text(header + valid + "\n")
        assert HM._socket_export_orders(directory)["/page/Item:Example,_Test"]["positions"] == "2|1"
        for row in (
            valid + ",", valid + ",Red", f"{path},{digest}", "", f",{digest},2|1",
            f"{path},,2|1", f"{path},{digest},", f"{path},{digest},  ",
            valid.replace(digest, digest[:-1]), valid.replace(digest, digest + "0"),
            valid.replace(digest, "g" + digest[1:]),
        ):
            table.write_text(header + row + "\n")
            try:
                HM._socket_export_orders(directory)
            except ValueError:
                continue
            raise AssertionError(f"Accepted malformed socket export row: {row!r}")


def test_conditional_socket_receipts_bind_exact_variants_and_preserve_export_order():
    from src.acquisition_origins import SOCKET_RECEIPTS, serialized_socket_labels

    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    assert not any(label.endswith(" Augment Slot") for row in raw for label in row.get("crafting", []))
    records = HM.load()["records"]
    hosts = [r for r in raw if r.get("socket_source") in ("wiki_mythic", "wiki_origin_union")]
    assert len(hosts) == len(SOCKET_RECEIPTS) == 4
    for source in hosts:
        item = next(HM.resolve_structure([source]))
        expected = item.pop("crafting")
        item["socket_source"] = source["socket_source"]
        receipt = SOCKET_RECEIPTS[item["name"]]
        metadata = records[item["name"]]
        assert serialized_socket_labels(item, metadata) == expected
        if receipt.condition == "mythic":
            assert receipt.colors_for("ordinary") == ("Green",)
            extra = "Colorless" if item["ml"] == 24 else "Yellow"
            assert receipt.colors_for("mythic") == ("Green", extra)
        else:
            common = ("Yellow",) if item["ml"] == 23 else ()
            assert receipt.colors_for("End chest") == common
            assert receipt.colors_for("Chain end reward") == common + ("Colorless",)
        other = "wiki_origin_union" if source["socket_source"] == "wiki_mythic" else "wiki_mythic"
        for change, evidence in [({}, {}), ({}, dict(metadata, revid=1)),
                                 ({"socket_source": other}, metadata), ({"ml": 1}, metadata),
                                 ({"slot": "Ring"}, metadata), ({"type": "Hand items"}, metadata),
                                 ({"url": item["url"] + "_other"}, metadata),
                                 ({"name": "Unverified"}, metadata), ({"crafting": expected}, metadata)]:
            try:
                serialized_socket_labels(dict(item, **change), evidence)
            except ValueError:
                continue
            raise AssertionError(f"Accepted mismatched conditional socket evidence for {item['name']}")


def test_socket_receipt_urls_require_exact_identity_and_provenance():
    from unittest.mock import patch
    paths = HM.owned_socket_item_paths()
    key, (path, owner) = next(iter(paths.items()))
    name, ml, category, slot = key
    row = dict(name=name, ml=ml, type=category, slot=slot, url_source=owner)
    assert next(HM.resolve_structure([row]))["url"] == path
    for altered, index in [
        (row, {}), (dict(row, url=path), paths),
        (dict(row, name=name.lower()), paths), (dict(row, ml=ml+1), paths),
        (dict(row, type="unknown"), paths), (dict(row, slot="unknown"), paths),
        (dict(row, url_source="wiki_socket_path:" + "0"*64), paths),
    ]:
        with patch.object(HM, "owned_socket_item_paths", return_value=index):
            try:
                next(HM.resolve_structure([altered]))
            except ValueError:
                continue
            raise AssertionError("missing, mismatched or duplicate owned link accepted")


def test_seal_prefix_requires_independent_host_list_and_exact_socket_tail():
    from unittest.mock import patch
    from src import seal
    rows = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in rows if "seal_source" in r]
    assert len(owned) == 97 and len({r["name"] for r in owned}) == 95
    assert all("crafting" not in r for r in owned)
    assert not any(v.startswith("Sealed in ") for r in rows for v in r.get("crafting", []))
    host = owned[0]
    for altered in (dict(host, seal_source=0), dict(host, crafting=["Sealed in Mist"]),
                    dict(host, socket_source="wiki"), dict(host, name="Unknown Seal host")):
        try:
            next(HM.resolve_structure([altered]))
        except ValueError:
            continue
        raise AssertionError("invalid Seal ownership accepted")
    with patch.dict(seal._HOSTS, Fire=[host["name"]], Mist=[host["name"]]):
        try:
            next(HM.resolve_structure([host]))
        except ValueError as exc:
            assert "conflicting Seal" in str(exc)
        else:
            raise AssertionError("contradictory Seal membership accepted")


def test_retained_url_and_finishing_receipts_reject_drift():
    from unittest.mock import patch
    from src import nearly_finished, receipt_urls
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [r for r in raw if str(r.get("url_source")).startswith("wiki_receipt_path:")]
    assert len(owners) == 2157 and all("url" not in r for r in owners)
    finish = [r for r in raw if "finish_source" in r]
    assert len(finish) == 43 and all("crafting" not in r for r in finish)
    host = next(r for r in finish if r["name"] == "Collective Sight")
    assert next(HM.resolve_structure([host]))["crafting"][:2] == ["Almost There", "Nearly Finished"]

    def rejected(row):
        try:
            next(HM.resolve_structure([row]))
        except ValueError:
            return
        raise AssertionError("unverified ownership accepted")

    rejected(dict(host, finish_source=1))
    rejected(dict(host, crafting=["Nearly Finished"]))
    with patch.object(nearly_finished, "host_menus", return_value={}):
        rejected(host)
    partial = nearly_finished.host_menus()
    partial[host["name"]] = [o for o in partial[host["name"]] if o["pool"] == "Nearly Finished"]
    with patch.object(nearly_finished, "host_menus", return_value=partial):
        rejected(host)
    row = owners[0]
    rejected(dict(row, url="/page/Item:Fallback"))
    rejected(dict(row, url_source="wiki_receipt_path:" + "0"*64))
    with patch.object(receipt_urls, "receipt_paths", return_value={}):
        rejected(row)


def test_retained_tooltip_url_requires_its_metadata_revision_and_equipment_identity():
    from src.receipt_urls import receipt_paths
    directory = Path(HM.SHARD_PATH).parent
    records = HM.load()["records"]
    key = ("Acid Rune Arm", 5, "Rune Arms", "Offhand")
    index = receipt_paths(directory, records)
    original = next(iter(index[key]))
    for change in ({"revid": 1}, {"ml": 6}, {"slot": "Weapon"}, {"type": "Clubs"}):
        altered = {**records, key[0]: {**records[key[0]], **change}}
        assert original not in receipt_paths(directory, altered).get(key, {})


def test_ordinary_bone_weapon_prefix_requires_complete_host_and_class_receipts():
    from unittest.mock import patch
    from src import dino_native
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "bone_weapon_source" in r]
    assert len(owned) == 80 and len({r["name"] for r in owned}) == 78
    assert all("crafting" not in r for r in owned)
    host = next(r for r in owned if r["name"] == "Attuned Bone Longbow")
    assert sum(r == host for r in owned) == 2
    assert next(HM.resolve_structure([host]))["crafting"] == [
        "Claw (Weapon)", "Fang (Weapon)", "Horn (Weapon)", "Scale (Weapon)",
        "Orange Augment Slot", "Purple Augment Slot"]

    def rejected(row):
        try:
            next(HM.resolve_structure([row]))
        except ValueError:
            return
        raise AssertionError("invalid bone weapon receipt or prefix accepted")

    for change in (dict(bone_weapon_source=1), dict(crafting=[]), dict(augmentUpgrades={}),
                   dict(socket_source="wiki"), dict(name="Dinosaur Bone Unverified")):
        rejected(dict(host, **change))
    with patch.object(HM, "ordinary_bone_weapon_hosts", return_value={}):
        rejected(host)
    for slots in ([], [{"type": "Scale", "category": "Armor"}]):
        with patch.dict(dino_native._DINO_LAYOUT, crafted_hosts=[
                {"host_category": "Weapons", "iod_slots": slots, "set_bonus_slot": False}]):
            rejected(host)
    staff = next(r for r in raw if r["name"] == "Dinosaur Bone Quarterstaff")
    assert "bone_weapon_source" not in staff and "staff_insert_source" in staff and "crafting" not in staff


def test_trinket_prefix_ownership_and_receipt_drift():
    from unittest.mock import patch
    from src import trinket_crafting
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [row for row in raw if "trinket_prefix_source" in row]
    assert len(owners) == 22 and all("crafting" not in row for row in owners)
    host = next(row for row in owners if row["name"] == "Heartshard")
    assert next(HM.resolve_structure([host]))["crafting"][:3] == [
        "Dolorous (Accessory)", "Melancholic (Accessory)", "Miserable (Accessory)"]
    for changed in (dict(host, crafting=[]), dict(host, trinket_prefix_source="invalid"),
                    dict(host, augmentUpgrades=[]), dict(host, socket_source="wiki")):
        try:
            next(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("unverified trinket crafting prefix accepted")
    with patch.object(trinket_crafting, "host_prefixes", return_value={}):
        try:
            next(HM.resolve_structure([host]))
        except ValueError:
            return
        raise AssertionError("missing trinket receipt accepted")


def test_finger_crafting_rejects_missing_artifact_and_duplicate_prefix():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "finger_prefix_source" in r]
    assert len(owned) == 26 and all("crafting" not in r for r in owned)
    ring = next(r for r in owned if r["name"] == "Dinosaur Bone Ring")
    for field in ("artifact_source", "socket_source"):
        altered = ring.copy()
        del altered[field]
        try:
            next(HM.resolve_structure([altered]))
        except ValueError:
            continue
        raise AssertionError(f"ring resolved without {field}")
    for altered in (dict(ring, crafting=[]), dict(ring, finger_prefix_source="wrong")):
        try:
            next(HM.resolve_structure([altered]))
        except ValueError:
            continue
        raise AssertionError("unverified Finger prefix accepted")


def test_finger_category_corroborates_complete_existing_finishing_menus():
    import csv
    from src.nearly_finished import host_menus
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    menus = host_menus()
    by_path = {r["url"]: r for r in HM.resolve_structure(raw) if r.get("type") == "Finger items"}
    with (Path(HM.SHARD_PATH).parent / "finger_finishing_rows.csv").open() as stream:
        receipts = list(csv.DictReader(stream))
    assert len({row["item_path"] for row in receipts}) == len(receipts) == 12
    for receipt in receipts:
        host = by_path[receipt["item_path"]]
        assert (host["ml"], host["slot"]) == (int(receipt["ml"]), "Ring")
        assert host["crafting"].count("Nearly Finished") == 1
        labels = []
        for option in menus[host["name"]]:
            assert option["pool"] == "Nearly Finished" and option["unit"] == "flat"
            qualifier = {"Enhancement": "", "Insight": "Insightful "}[option["bonus_type"]]
            labels.append(f"{qualifier}{option['stat']} +{option['value']}")
        assert sorted(labels) == sorted(receipt["printed_choices"].split("|"))


def test_nonweapon_bone_blanks_require_complete_host_and_class_evidence():
    from unittest.mock import patch
    from src import bone_blank_prefixes
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "bone_blank_source" in r]
    assert len(owned) == 19 and all("crafting" not in r for r in owned)
    belt = next(r for r in owned if r["name"] == "Dinosaur Bone Belt")
    orb = next(r for r in owned if r["name"] == "Dinosaur Bone Orb")
    ring = next(r for r in raw if r["name"] == "Dinosaur Bone Ring")
    assert "finger_prefix_source" in ring and "bone_blank_source" not in ring
    def rejected(row):
        try:
            next(HM.resolve_structure([row]))
        except ValueError:
            return
        raise AssertionError("invalid nonweapon blank ownership accepted")
    rejected({k:v for k,v in belt.items() if k != "artifact_source"})
    rejected(dict(orb, crafting=[]))
    rejected(dict(orb, bone_blank_source=belt["bone_blank_source"]))
    rejected(dict(orb, socket_source="wiki"))
    with patch.object(bone_blank_prefixes, "blank_prefixes", return_value={}):
        rejected(orb)
    from copy import deepcopy
    altered = deepcopy(bone_blank_prefixes.native_dino_seed())
    shields = next(r for r in altered["crafted_hosts"] if r["host_category"] == "Shields")
    shields["iod_slots"].pop()
    with patch.object(bone_blank_prefixes, "native_dino_seed", return_value=altered):
        rejected(orb)


def test_back_category_receipts_and_level_holds():
    import csv
    from src.nearly_finished import host_menus
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "back_prefix_source" in r]
    assert len(owned) == 48 and all("crafting" not in r for r in owned)
    by_path = {r["url"]: r for r in HM.resolve_structure(raw) if r.get("type") == "Back items"}
    menus = host_menus()
    with (Path(HM.SHARD_PATH).parent / "back_finishing_rows.csv").open() as stream:
        receipts = list(csv.DictReader(stream))
    assert len(receipts) == 4
    for receipt in receipts:
        host = by_path[receipt["item_path"]]
        assert (host["ml"], host["slot"]) == (int(receipt["ml"]), "Cloak")
        assert host["crafting"].count("Nearly Finished") == 1
        labels = []
        for option in menus[host["name"]]:
            assert option["pool"] == "Nearly Finished" and option["unit"] == "flat"
            qualifier = {"Enhancement": "", "Insight": "Insightful ", "Quality": "Quality "}[option["bonus_type"]]
            labels.append(f"{qualifier}{option['stat']} +{option['value']}")
        assert sorted(labels) == sorted(receipt["printed_choices"].split("|"))


def test_vocabulary_walk_restores_standalone_and_mixed_effect_receipts_once():
    from unittest import TestCase
    from src import vocabulary

    items = json.loads(Path(planner_items.RAW_PATH).read_text())
    for name, mixed, target in (
        ("Esper, the Shadowblade", False, "Constricting Nightmare"),
        ("Epic Cloak of Night (level 24)", False, "Nightmare Guard"),
        ("Legendary Twisted Missile", True, "Weaken Undead"),
    ):
        item = next(row for row in items if row["name"] == name)
        assert ("affix_carrier_source" in item) == mixed
        expected = next(HM.resolve_structure([item]))["affixes"]
        assert target in [grant["name"] for grant in expected]
        assert list(vocabulary.iter_affixes(item)) == expected
        for changed in (dict(item, armor_effect_source="stale"),
                        dict(item, affixes=[{"name": "Invented grant", "value": 1}])):
            with TestCase().assertRaises(ValueError):
                list(vocabulary.iter_affixes(changed))


def test_revisioned_affix_carriers_preserve_frozen_vocabulary_and_reject_drift():
    from unittest.mock import patch
    from src import vocabulary as vocab, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [r for r in raw if "affix_carrier_source" in r]
    assert all(r["affixes"] == [] for r in owners if not r["affix_carrier_source"].startswith("partial:"))
    numeric = [r for r in owners if r["affix_carrier_source"].startswith("numeric:")]
    assert len(numeric) == 6103
    assert sum(len(r["affixes"]) for r in HM.resolve_structure(numeric)) == 20066
    owners = [r for r in owners if ":" not in r["affix_carrier_source"]]
    assert len(owners) == 23
    resolved = list(HM.resolve_structure(owners))
    assert sum(len(r["affixes"]) for r in resolved) == 25
    # The current direct Wiki Palisade source adds only its neutral presence
    # name to the assembled inventory. The previously frozen clicky label
    # remains because another occurrence still carries it. Reverse exactly the
    # new name to preserve every historical vocabulary digest below.
    population = vocab.generate_registries()
    names = population["affix_names"]
    assert hashlib.sha256(json.dumps(names).encode()).hexdigest() == (
        "8113eb3b7f9c3d545d9df1240fb17c035c0224e466acd6633a15fafc95d2d756"
    )
    assert names.count("Curse Absorption") == names.count("Curse Absorption clicky") == 1
    assert "Curse Absorption" in vocab._load(vocab.VOCAB_REGISTRIES_PATH)["affix_names"]
    population["affix_names"] = [name for name in names if name != "Curse Absorption"]
    # Digests measured on sealed .12 before deleting the placements.
    for field, expected in {
        "affix_names": "c3bcad1932bfe010f749363cc48d7315595699150a8f2d91bccedcefe874a80f",
        "bonus_types": "f0de7fa23d3e66c718ab8480cd4ef3ab79f3eded6215ae3d0bfb4cbe30fdc19f",
    }.items():
        assert hashlib.sha256(json.dumps(population[field]).encode()).hexdigest() == expected
    host = next(r for r in owners if r["name"] == "Toothpick")

    def rejected(row):
        try:
            next(HM.resolve_structure([row]))
        except ValueError:
            return
        raise AssertionError("invalid affix carrier accepted")

    staff = next(r for r in numeric if r["name"] == "Combustible Devoted Quarterstaff")
    amounts = next(HM.resolve_structure([staff]))["affixes"]
    assert [(a["name"], a["value"]) for a in amounts[:3]] == [
        ("Universal Spell Power", "12"), ("Enhancement Bonus (Weapon)", "+6"), ("Fire Lore", "12")]
    rejected(dict(staff, affix_carrier_source=staff["affix_carrier_source"].removeprefix("numeric:")))
    rejected(dict(staff, affixes=amounts))
    rejected(dict(staff, affix_carrier_source=numeric[0]["affix_carrier_source"]))
    rejected(dict(host, affixes=[{"name": "Keen", "type": "Bool", "value": 1}]))
    rejected(dict(host, affix_carrier_source=owners[0]["affix_carrier_source"]))
    receipt = carriers._records(carriers.SHARD, carriers.SHARD.stat().st_mtime_ns)["Toothpick"]
    for change in ({"revid": 1}, {"unread": ["conditional"]}, {"affixes": receipt["affixes"][::-1]}):
        with patch.object(carriers, "_records", return_value={"Toothpick": dict(receipt, **change)}):
            rejected(host)


def test_head_category_owned_prefixes_and_held_incomplete_menu():
    from src.nearly_finished import host_menus
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [row for row in raw if "head_prefix_source" in row]
    assert len(owners) == 54 and all("crafting" not in row for row in owners)
    for row in owners:
        assert row["socket_source"] == "wiki_tail"
    copied = dict(owners[0], head_prefix_source=owners[1]["head_prefix_source"])
    try:
        list(HM.resolve_structure([copied]))
    except ValueError:
        pass
    else:
        raise AssertionError("another Head receipt was accepted")
    menus = host_menus()
    for name, expected in [
        ("Silver Dragonscale Helmet", {("Strength", "Insight", 6), ("Dexterity", "Insight", 6), ("Intelligence", "Insight", 6)}),
        ("Legendary Alchemist's Crown", {("Wisdom", "Enhancement", 13), ("Wisdom", "Insight", 6), ("Wisdom", "Quality", 3)}),
    ]:
        assert len(menus[name]) == 3
        assert {(r["stat"], r["bonus_type"], r["value"]) for r in menus[name]} == expected
    crown = next(row for row in raw if row["name"] == "Alchemist's Crown")
    assert "head_prefix_source" not in crown


def test_neck_category_prefixes_require_exact_host_and_preserve_finished_menu():
    from src.nearly_finished import host_menus
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [row for row in raw if "neck_prefix_source" in row]
    assert len(owners) == 24 and all("crafting" not in row for row in owners)
    for changed in [dict(owners[0], neck_prefix_source=owners[1]["neck_prefix_source"]),
                    dict(owners[0], crafting=["Fang (Accessory)"])]:
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("incorrect or duplicate Neck crafting source accepted")
    name = "Legendary Alchemist's Pendant"
    menu = host_menus()[name]
    assert len(menu) == 3
    assert {(r["stat"], r["bonus_type"], r["value"]) for r in menu} == {
        ("Constitution", "Enhancement", 13), ("Constitution", "Insight", 6),
        ("Constitution", "Quality", 3)}
    ordinary = next(row for row in raw if row["name"] == "Alchemist's Pendant")
    assert "neck_prefix_source" not in ordinary


def test_wrist_receipts_preserve_scale_domain_and_incomplete_menu():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [row for row in raw if "wrist_prefix_source" in row]
    assert len(owners) == 23 and all("crafting" not in row for row in owners)
    scale = next(row for row in owners if row["name"] == "Legendary Kopru Bracers")
    assert next(HM.resolve_structure([scale]))["crafting"][0] == "Scale (Accessory)"
    for changed in [dict(scale, wrist_prefix_source=owners[0]["wrist_prefix_source"]),
                    dict(scale, crafting=["Scale (Weapon)"])]:
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("incorrect or duplicated Wrist prefix accepted")
    ordinary = next(row for row in raw if row["name"] == "Fabricator's Bracers")
    assert ordinary["crafting"] == ["Nearly Finished"]
    assert "wrist_prefix_source" not in ordinary


def test_waist_prefix_ownership_and_corroborating_finished_choices():
    from src.nearly_finished import host_menus
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [row for row in raw if "waist_prefix_source" in row]
    assert len(owners) == 24 and all("crafting" not in row for row in owners)
    claw = next(row for row in owners if row["name"] == "Legendary Seaweed-woven Belt")
    assert next(HM.resolve_structure([claw]))["crafting"][0] == "Claw (Accessory)"
    other = next(row for row in owners if row["name"] == "The Unbreakable Cord")
    for changed in [dict(claw, waist_prefix_source=other["waist_prefix_source"]),
                    dict(claw, crafting=["Claw (Accessory)"])]:
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("incorrect or duplicated Waist receipt accepted")
    menus = host_menus()
    for name, value, stats in [
        ("Black Satin Waist", 1, ("Intelligence", "Wisdom", "Charisma")),
        ("Legendary Black Satin Waist", 3, ("Intelligence", "Wisdom", "Charisma")),
        ("The Cornerstone Champion", 3, ("Strength", "Dexterity", "Wisdom")),
    ]:
        assert len(menus[name]) == 3
        assert {(r["stat"], r["bonus_type"], r["value"]) for r in menus[name]} == {
            (stat, "Quality", value) for stat in stats}


def test_quarterstaff_prefix_domain_and_specialty_holds():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    by_name = {row["name"]: row for row in raw}
    owners = [row for row in raw if "quarterstaff_prefix_source" in row]
    assert len(owners) == 4 and all("crafting" not in row for row in owners)
    spear = by_name["Legendary Spearfisher"]
    assert next(HM.resolve_structure([spear]))["crafting"][0] == "Scale (Weapon)"
    for name in ("Attuned Bone Quarterstaff", "Dinosaur Bone Quarterstaff"):
        host = by_name[name]
        assert "crafting" not in host and "staff_insert_source" in host
        restored = next(HM.resolve_structure([host]))["crafting"]
        assert restored[:4] == ["Claw (Weapon)", "Fang (Weapon) (quarterstaff)",
                                "Horn (Weapon)", "Scale (Weapon) (quarterstaff)"]
        assert "quarterstaff_prefix_source" not in host
    assert by_name["The Eclipse Itself"]["crafting"] == ["Nearly Finished"]
    for changed in [dict(spear, crafting=["Scale (Weapon)"]),
                    dict(spear, quarterstaff_prefix_source=by_name["Calamitous Quarterstaff"]["quarterstaff_prefix_source"])]:
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("incorrect or duplicate quarterstaff source accepted")


def test_hand_and_feet_prefixes_reject_cross_host_ownership():
    from src.nearly_finished import host_menus
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    by_name = {row["name"]: row for row in raw}
    for table, count in (("hand", 23), ("feet", 22)):
        key = table + "_prefix_source"
        hosts = [row for row in raw if key in row]
        assert len(hosts) == count and all("crafting" not in row for row in hosts)
        try:
            list(HM.resolve_structure([dict(hosts[0], **{key: hosts[1][key]})]))
        except ValueError:
            pass
        else:
            raise AssertionError("another host's crafting prefix was accepted")
    for name in ("Tinker's Gloves", "Fabricator's Gauntlets"):
        assert by_name[name]["crafting"] == ["Nearly Finished"]
    for name, stat in (("Legendary Tinkerer's Gloves", "Dexterity"), ("Legendary Fabricator's Gauntlets", "Strength")):
        assert {(r["stat"], r["bonus_type"], r["value"]) for r in host_menus()[name]} == {
            (stat, "Enhancement", 13), (stat, "Insight", 6), (stat, "Quality", 3)}
    for name, value in (("Legendary Sunken Slippers", 3), ("Sunken Slippers", 1)):
        assert {(r["stat"], r["bonus_type"], r["value"]) for r in host_menus()[name]} == {
            (stat, "Quality", value) for stat in ("Intelligence", "Wisdom", "Charisma")}


def test_individual_conditional_item_paths_require_matching_revision():
    from src.receipt_urls import receipt_paths
    from src.acquisition_origins import SOCKET_RECEIPTS
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    name = "Daggertooth's Belt (level 24)"
    item = next(r for r in raw if r["name"] == name)
    receipt = SOCKET_RECEIPTS[name]
    assert "url" not in item
    assert next(HM.resolve_structure([item]))["url"] == receipt.path
    meta = HM.load()["records"]
    wrong = dict(meta, **{name: dict(meta[name], revid=receipt.revision + 1)})
    key = (name, receipt.ml, receipt.category, receipt.slot)
    assert item["url_source"] not in receipt_paths(Path(HM.SHARD_PATH).parent, wrong).get(key, {})


def test_spell_roll_host_receipts_reconstruct_only_the_existing_menu():
    from src import spell_rolls
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [row for row in raw if "spell_roll_source" in row]
    assert len(owners) == 48 and all("crafting" not in row for row in owners)
    catalog = {}
    spell_rolls.apply(catalog)
    for row in HM.resolve_structure(owners):
        label = row["crafting"][0]
        options = catalog[label][row["name"]]
        assert len(options) == (14 if row["type"] == "Back items" else 5)
    item = owners[0]
    for changed in (dict(item, spell_roll_source=0), dict(item, crafting=[]),
                    dict(item, augmentUpgrades={}), dict(item, socket_source="unverified")):
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("unverified or duplicate spell-roll host accepted")


def test_numeric_carrier_rejects_changed_receipt_fields_and_ambiguous_amount():
    from copy import deepcopy
    from unittest.mock import patch
    from scripts.build_harvest_affix_shard import build
    from src import wiki_affix_carriers as carriers

    name = "Combustible Devoted Quarterstaff"
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    host = next(r for r in raw if r["name"] == name)
    receipt = carriers._records(carriers.SHARD, carriers.SHARD.stat().st_mtime_ns)[name]
    for field, value in enumerate(["Changed stat", "Changed bonus type", 999]):
        changed = deepcopy(receipt)
        changed["affixes"][0][field] = value
        with patch.object(carriers, "_records", return_value={name: changed}):
            try:
                carriers.carrier_affixes(host)
            except ValueError:
                pass
            else:
                raise AssertionError("modified numeric receipt accepted")
    for changed in (dict(receipt, revid=0), dict(receipt, affixes=receipt["affixes"][::-1])):
        with patch.object(carriers, "_records", return_value={name: changed}):
            try:
                carriers.carrier_affixes(host)
            except ValueError:
                pass
            else:
                raise AssertionError("modified revision or order accepted")

    # Contradictory catalog affixes must never flow into the Wiki shard.
    item = dict(name="Receipt fixture", url="/page/Item:Receipt_fixture",
                affixes=[dict(name="Accuracy", type="Competence", value="999")])
    title = "Item:Receipt fixture"
    def read(amount):
        text = "{{Named item|Weapon\n|enhancements =\n* {{Enhancement bonus|w|" + amount + "}}\n}}"
        return build([item], {title: dict(revid=123, wikitext=text)})[item["name"]]
    assert read("4") == dict(revid=123, affixes=[["Enhancement Bonus (Weapon)", "Enhancement", 4]])
    ambiguous = read("4 or 6")
    assert ambiguous["unread"] and not ambiguous["affixes"]
    assert build([item], {}) == {}


def test_rune_arm_prefixes_preserve_mixed_domains_and_exclude_unsupported_extra():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [r for r in raw if "runearm_prefix_source" in r]
    assert len(owners) == 8 and all("crafting" not in r for r in owners)
    rows = {r["name"]: r for r in HM.resolve_structure(owners)}
    assert rows["Frozen Contraption"]["crafting"] == [
        "Dolorous (Weapon)", "Melancholic (Armor)", "Melancholic (Weapon)", "Green Augment Slot"]
    assert rows["Legendary Envenomed Craft"]["crafting"] == [
        "Nearly Complete: Skill", "Green Augment Slot", "Yellow Augment Slot"]
    frozen = next(row for row in owners if row["name"] == "Frozen Contraption")
    unbridled = next(row for row in owners if row["name"] == "Unbridled Power")
    for changed in (dict(frozen, crafting=[]), dict(frozen, runearm_prefix_source=unbridled["runearm_prefix_source"])):
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("unverified rune arm prefix accepted")
    labels = ["Essence Crafting: Rune Arm - " + s for s in ("Extra", "Prefix", "Suffix")]
    from src.rune_arm_craftability import EXTRA, menus_at_level
    assert menus_at_level(10) == tuple(labels[1:]) and menus_at_level(11) == tuple(labels)
    essence = [r for r in raw if "rune_arm_essence_source" in r]
    assert len(essence) == 39 and all("crafting" not in r for r in essence)
    resolved = list(HM.resolve_structure(essence))
    assert sum(r["ml"] < 10 for r in resolved) == 23
    for r in resolved:
        menus = labels[1:] if r["ml"] < 10 else labels
        assert r["crafting"][:len(menus)] == menus
        assert not set(labels).intersection(r["crafting"][len(menus):])
    by_name = {r["name"]: r for r in essence}
    low, high = by_name["Candlelight"], by_name["Titan's Fist"]
    for changed in (dict(low, crafting=[]), dict(low, crafting=[EXTRA]), dict(high, crafting=[EXTRA]),
                    dict(high, rune_arm_essence_source=low["rune_arm_essence_source"])):
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("invalid Rune Arm eligibility or retained marker accepted")



def test_complete_offhand_receipts_require_the_reviewed_order_and_revision():
    from unittest.mock import patch
    from src import wiki_affix_carriers as c
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if r.get("affix_carrier_source", "").startswith("offhand:")]
    assert len(owned) == 7 and all(r["affixes"] == [] for r in owned)
    records = list(HM.resolve_structure(owned))
    assert sum(len(r["affixes"]) for r in records) == 43
    host = next(r for r in owned if r["name"] == "Bijio")
    receipt = c._records(c.SHARD, c.SHARD.stat().st_mtime_ns)["Bijio"]
    for change in (dict(revid=1), dict(affixes=receipt["affixes"][::-1]), dict(unread=["conditional"])):
        with patch.object(c, "_records", return_value={"Bijio":dict(receipt, **change)}):
            try:
                c.carrier_affixes(host)
            except ValueError:
                continue
            raise AssertionError("offhand revision, order or qualification drift accepted")
    with patch.dict(c._OFFHAND_RECEIPTS, {"Bijio": (receipt["revid"], 99, [])}):
        try:
            c.carrier_affixes(host)
        except ValueError:
            return
        raise AssertionError("changed infobox/placement evidence accepted")


def test_docent_and_club_receipts_preserve_domains_and_reject_duplicate_carriers():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    for key, count, name, expected in (
        ("docent_prefix_source", 10, "Downcast Docent", [
            "Dolorous (Armor)", "Melancholic (Armor)", "Miserable (Accessory)", "Woeful (Accessory)"]),
        ("club_prefix_source", 9, "Calamitous Club", [
            "Dolorous (Weapon)", "Melancholic (Weapon)", "Miserable (Weapon)"]),
    ):
        owners = [r for r in raw if key in r]
        assert len(owners) == count and all("crafting" not in r for r in owners)
        host = next(r for r in owners if r["name"] == name)
        resolved, = HM.resolve_structure([host])
        assert resolved["crafting"][:len(expected)] == expected
        other = next(r for r in owners if r["name"] != name)
        for invalid in (dict(host, crafting=expected), {**host, key: other[key]}):
            try:
                list(HM.resolve_structure([invalid]))
            except ValueError:
                continue
            raise AssertionError("duplicate prefix or mismatched host receipt accepted")


def test_longbow_shortsword_scimitar_receipts_preserve_duplicate_positions_and_hold_incomplete_menus():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    for table, count in (("longbow", 6), ("shortsword", 3), ("scimitar", 4)):
        marker = table + "_prefix_source"
        owners = [r for r in raw if marker in r]
        assert len(owners) == count and all("crafting" not in r for r in owners)
        if table == "longbow":
            assert len({r[marker] for r in owners}) == 3
        invalid = dict(owners[0], crafting=["Melancholic (Weapon)"])
        try:
            list(HM.resolve_structure([invalid]))
        except ValueError:
            continue
        raise AssertionError("duplicate weapon prefix accepted")
    held = [r for r in raw if r["name"] in ("The Broken Blade of Constellation", "The Fractured Elegance")]
    assert len(held) == 2 and all(r.get("crafting") for r in held)


def test_eye_and_cloth_categories_bind_complete_prefix_to_each_host():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    for marker, count in (("eye_prefix_source", 15), ("cloth_prefix_source", 24)):
        hosts = [r for r in raw if marker in r]
        assert len(hosts) == count and all("crafting" not in r for r in hosts)
        for changed in (dict(hosts[0], crafting=[]), {**hosts[0], marker: hosts[1][marker]}):
            try:
                list(HM.resolve_structure([changed]))
            except ValueError:
                continue
            raise AssertionError("incorrect Eye or Cloth crafting receipt accepted")
    held = {r["name"]: r.get("crafting") for r in raw if r["name"] in ("Tinker's Goggles", "Magewright's Spectacles")}
    assert held == {"Tinker's Goggles": ["Nearly Finished"], "Magewright's Spectacles": ["Nearly Finished"]}


def test_viktranium_station_requires_exact_weapon_membership_and_complete_receipt():
    from src.viktranium_weapon_hosts import weapon_prefixes
    receipts = weapon_prefixes(Path(HM.SHARD_PATH).parent)
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    marker = "viktranium_weapon_prefix_source"
    owners = [r for r in raw if marker in r]
    assert len(receipts) == 123 and len(owners) == 105
    assert all("crafting" not in r for r in owners)
    assert sum(len(labels) for digest, labels in receipts.values()
               if digest in {r[marker] for r in owners}) == 385
    assert all(key[-1] == "Weapon" for key in receipts)
    holds = [r for r in raw if r["name"] in {
        "Legendary Cataclysmic Buckler", "Legendary Cataclysmic Large Shield",
        "Legendary Cataclysmic Small Shield", "Legendary Cataclysmic Tower Shield"}]
    assert len(holds) == 4 and all(marker not in r for r in holds)
    for invalid in (dict(owners[0], crafting=[]), {**owners[0], marker: owners[1][marker]},
                    {**holds[0], marker: owners[0][marker]}):
        try:
            list(HM.resolve_structure([invalid]))
        except ValueError:
            continue
        raise AssertionError("unverified or duplicate Viktranium prefix accepted")


def test_cataclysmic_shield_pages_bind_weapon_menu_and_preserve_existing_affix_carrier():
    from src.viktranium_weapon_hosts import shield_prefixes
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    marker = "viktranium_shield_prefix_source"
    hosts = [r for r in raw if marker in r]
    assert len(hosts) == 4 and all("crafting" not in r and r["affixes"] == [] for r in hosts)
    for row in HM.resolve_structure(hosts):
        assert row["affixes"] == [{"name": "Enhancement Bonus (Armor)", "type": "Enhancement", "value": "+15"}]
        assert row["crafting"] == ["Dolorous (Weapon)", "Melancholic (Weapon)", "Miserable (Weapon)",
                                   "Woeful (Weapon)", "Orange Augment Slot", "Purple Augment Slot"]
    for invalid in (dict(hosts[0], crafting=[]), {**hosts[0], marker: hosts[1][marker]}):
        try:
            list(HM.resolve_structure([invalid]))
        except ValueError:
            continue
        raise AssertionError("invalid shield receipt accepted")
    metadata = dict(HM.load()["records"])
    name = hosts[0]["name"]
    metadata[name] = dict(metadata[name], revid=1)
    try:
        shield_prefixes(Path(HM.SHARD_PATH).parent, metadata)
    except ValueError:
        return
    raise AssertionError("changed shield revision accepted")


def test_typed_armor_receipts_reject_cross_type_and_duplicate_prefixes():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    for table, count in (("heavy", 10), ("medium", 13), ("light", 12)):
        marker = table + "_prefix_source"
        owners = [r for r in raw if marker in r]
        assert len(owners) == count and all("crafting" not in r for r in owners)
        for invalid in (dict(owners[0], crafting=[]), {**owners[0], marker: owners[1][marker]},
                        {**owners[0], "type": "Cloth armor"}):
            try:
                list(HM.resolve_structure([invalid]))
            except ValueError:
                continue
            raise AssertionError("mismatched or duplicate armor crafting prefix accepted")


def test_orb_crafting_requires_matching_host_and_keeps_slavers_choice():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [r for r in raw if "orb_prefix_source" in r]
    assert len(owners) == 14 and all("crafting" not in r for r in owners)
    by_name = {r["name"]: r for r in owners}
    host = by_name["Arcane Contraption"]
    for invalid in (dict(host, crafting=[]), dict(host, orb_prefix_source=by_name["Sporesphere"]["orb_prefix_source"])):
        try:
            list(HM.resolve_structure([invalid]))
        except ValueError:
            continue
        raise AssertionError("incorrect orb prefix accepted")
    named = [r for r in raw if r["name"] in ("Mutilator of Minds", "Legendary Mutilator of Minds")]
    assert len(named) == 2 and all("slavers_set_source" in r and "crafting" not in r for r in named)
    assert {r["crafting"][0] for r in HM.resolve_structure(named)} == {"Slaver's Set Bonus", "Legendary Slaver's Set Bonus"}


def test_shield_category_menus_are_bound_to_exact_host_and_wiki_tail():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    for table, count in (("large_shield", 4), ("tower_shield", 4), ("buckler", 3), ("small_shield", 3)):
        marker = table + "_prefix_source"
        hosts = [r for r in raw if marker in r]
        assert len(hosts) == count and all("crafting" not in r for r in hosts)
        for changed in (dict(hosts[0], crafting=[]), {**hosts[0], marker: hosts[1][marker]}):
            try:
                list(HM.resolve_structure([changed]))
            except ValueError:
                continue
            raise AssertionError("invalid category shield crafting receipt accepted")


def test_final_weapon_receipts_require_the_exact_menu_and_complete_affix_carrier():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    hosts = {r["name"]: r for r in raw if "unique_weapon_prefix_source" in r}
    assert len(hosts) == 6 and all("crafting" not in r for r in hosts.values())
    assert not any(label.split(" (")[0] in {"Melancholic", "Dolorous", "Miserable", "Woeful"}
                   for row in raw for label in row.get("crafting", []))
    maul = hosts["The Shattering Death"]
    resolved, = HM.resolve_structure([maul])
    assert [v["name"] for v in resolved["affixes"]] == [
        "Enhancement Bonus (Weapon)", "Murderous Swing", "Revel in Blood (Bludgeoning)"]
    from src.wiki_literal_grants import resolve_raw
    for name in ("The Reaper of Lives", "The Cleaving Claw"):
        assert [a["name"] for a in resolve_raw(hosts[name])["affixes"]] == ["Murderous Edge"]
        assert hosts[name]["affix_carrier_source"].startswith("partial:0:0:")
    for invalid in (dict(maul, crafting=[]), dict(maul, affix_carrier_source="viktranium:bad"),
                    dict(maul, unique_weapon_prefix_source=hosts["The Bloody End"]["unique_weapon_prefix_source"])):
        try:
            list(HM.resolve_structure([invalid]))
        except ValueError:
            continue
        raise AssertionError("unverified weapon source accepted")


def test_greataxe_scale_receipt_and_dart_level_hold():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    items = list(HM.resolve_structure(raw))
    hosts = [(r, i) for r, i in zip(raw, items) if "greataxe_prefix_source" in r]
    assert len(hosts) == 1
    carrier, host = hosts[0]
    assert host["name"] == "Legendary Twinchopper" and host["ml"] == 31
    assert "crafting" not in carrier and host["crafting"][0] == "Scale (Weapon)"
    held = [(r, i) for r, i in zip(raw, items) if i["name"] == "Bottled Fear"]
    assert len(held) == 1
    carrier, host = held[0]
    assert "ml" not in carrier and "url" not in carrier
    assert host["ml"] == 5 and host["url"] == "/page/Item:Bottled_Fear"


def test_lgs_exact_blank_ownership_and_rejected_mismatches():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [row for row in raw if "lgs_blank_source" in row]
    assert len(owned) == 49 and len({row["name"] for row in owned}) == 48
    assert all("crafting" not in row for row in owned)
    restored = list(HM.resolve_structure(owned))
    assert sum(row["name"] == "Legendary Green Steel Longbow" for row in restored) == 2
    for row in restored:
        domain = "Weapon" if row["slot"] == "Weapon" else "Equipment"
        assert row["crafting"] == [f"T{i} ({domain})" for i in (1, 2, 3)]
    item = dict(restored[0], lgs_blank_source=owned[0]["lgs_blank_source"])
    del item["crafting"]
    for change in ({"ml": 12}, {"type": "Orbs"}, {"slot": "Armor"}, {"name": "Other"},
                   {"url": "/page/Item:Other"}, {"crafting": []}, {"lgs_blank_source": "unknown"}):
        try:
            list(HM.resolve_structure([dict(item, **change)]))
        except ValueError:
            continue
        raise AssertionError(f"unexpected Legendary Green Steel receipt match for {change}")


def test_lost_purpose_requires_exact_station_host_and_tier():
    from collections import Counter
    from src.lost_purpose_hosts import host_receipts, restore_host

    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    hosts = host_receipts(Path(HM.SHARD_PATH).parent)
    owned = [record for record in raw if "lost_purpose_source" in record]
    assert len(hosts) == len(owned) == 44
    assert all("crafting" not in record for record in owned)
    items = list(HM.resolve_structure(owned))
    assert {item["url"] for item in items} == set(hosts)
    assert Counter((item["ml"], item["crafting"][0]) for item in items) == {
        (18, "Lost Purpose"): 20, (32, "Legendary Lost Purpose"): 24}
    item = dict(items[0], lost_purpose_source=owned[0]["lost_purpose_source"])
    del item["crafting"]
    for change in ({"ml": 1}, {"type": "Orbs"}, {"slot": "Weapon"}, {"url": "/page/Item:Other"},
                   {"name": "Other"}, {"lost_purpose_source": owned[1]["lost_purpose_source"]},
                   {"crafting": ["Lost Purpose"]}):
        try:
            restore_host(dict(item, **change), hosts)
        except ValueError:
            continue
        raise AssertionError(f"unexpected Lost Purpose receipt match for {change}")


def test_upgrade_host_evidence_rejects_wrong_revision_domain_order_and_duplicate_input():
    from src.upgrade_hosts import receipts, restore
    from collections import Counter

    directory = Path(HM.SHARD_PATH).parent
    hosts = receipts(directory)
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "upgrade_host_source" in r]
    resolved = list(HM.resolve_structure(owned))
    assert len(hosts) == 32 and {i["url"] for i in resolved} == set(hosts)
    assert Counter(tuple(tuple(v) for v in i["augmentUpgrades"].values()) for i in resolved) == {
        (("Yellow", "Blue"), ("Green",)): 28,
        (("Yellow", "Blue", "Red"), ("Green", "Orange", "Purple")): 4}
    assert all(i["crafting"] == ["Upgradeable - Primary Augment", "Upgradeable - Secondary Augment"]
               for i in resolved)
    item = dict(resolved[0], upgrade_host_source=owned[0]["upgrade_host_source"])
    del item["crafting"], item["augmentUpgrades"]
    metadata = HM.load()["records"][item["name"]]
    for change, meta in (({"ml": 1}, metadata), ({"slot": "Weapon"}, metadata),
                         ({"url": "/page/Item:Other"}, metadata), ({"augmentUpgrades": {}}, metadata),
                         ({"crafting": []}, metadata), ({"upgrade_host_source": owned[1]["upgrade_host_source"]}, metadata),
                         ({}, dict(metadata, revid=1))):
        try:
            restore(dict(item, **change), hosts, meta)
        except ValueError:
            continue
        raise AssertionError(f"unexpected upgradeable host receipt match for {change}")
    import tempfile
    source = directory / "upgradeable_augment_hosts.csv"
    original = source.read_text()
    with tempfile.TemporaryDirectory() as temporary:
        copy = Path(temporary) / source.name
        circle = next(i for i in resolved if i["name"] == "Circle of Malevolence")
        owner = next(i for i in owned if i["name"] == circle["name"])
        candidate = dict(circle, upgrade_host_source=owner["upgrade_host_source"])
        del candidate["crafting"], candidate["augmentUpgrades"]
        for old, new in (("731239", "731238"), ("Yellow|Blue", "Blue|Yellow")):
            copy.write_text(original.replace(old, new, 1))
            try:
                restore(candidate, receipts(temporary), HM.load()["records"][circle["name"]])
            except ValueError:
                continue
            raise AssertionError(f"accepted altered upgrade evidence: {new}")


def test_named_slave_lords_set_precedes_socket_tail_and_requires_exact_evidence():
    from collections import Counter
    from src.slavers_set_hosts import host_receipts, restore_set_marker

    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [row for row in raw if "slavers_set_source" in row]
    hosts = host_receipts(Path(HM.SHARD_PATH).parent)
    assert len(owned) == 24 and all("crafting" not in row for row in owned)
    restored = list(HM.resolve_structure(owned))
    assert {i["url"] for i in restored} == set(hosts)
    assert Counter((i["ml"], i["crafting"][0]) for i in restored) == {
        (8, "Slaver's Set Bonus"): 12, (28, "Legendary Slaver's Set Bonus"): 12}
    item = dict(restored[0], slavers_set_source=owned[0]["slavers_set_source"], socket_source="wiki_tail")
    del item["crafting"]
    meta = HM.load()["records"][item["name"]]
    for change, metadata in (({"ml": 28}, meta), ({"url": "/page/Item:Other"}, meta),
                             ({"socket_source": "wiki"}, meta), ({"crafting": []}, meta),
                             ({"slavers_set_source": owned[1]["slavers_set_source"]}, meta),
                             ({}, dict(meta, revid=0))):
        try:
            restore_set_marker(dict(item, **change), hosts, metadata)
        except ValueError:
            continue
        raise AssertionError(f"accepted changed Slave Lords set receipt: {change}")


def test_named_essence_host_receipts_preserve_raw_tails_and_match_typed_revision():
    from src.named_essence_hosts import host_receipts, restore_menus
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "named_essence_source" in r]
    hosts = host_receipts()
    assert len(owned) == len(hosts) == 6
    for r, i in zip(owned, HM.resolve_structure(owned)):
        key, menus, token = hosts[i["url"]]
        tail = r.get("crafting", [])
        assert all(not label.startswith("Essence Crafting:") for label in tail)
        assert i["crafting"][:3 + len(tail)] == [*menus, *tail]
        item = dict(i, crafting=tail, named_essence_source=token)
        meta = HM.load()["records"][i["name"]]
        for change, m in (({"url": "/page/Item:Other"}, meta), ({"slot": "Other"}, meta),
                          ({"ml": 0}, meta), ({"crafting": [menus[0], *tail]}, meta),
                          ({"named_essence_source": ""}, meta), ({}, dict(meta, revid=0))):
            try:
                restore_menus(dict(item, **change), hosts, m)
            except ValueError:
                continue
            raise AssertionError(f"accepted invalid named Essence host: {key}, {change}")


def test_named_scale_ownership_excludes_quarterstaff_layouts():
    from src.named_dino_scales import restore_scale
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "named_scale_source" in r]
    assert len(owned) == 7 and all("crafting" not in r for r in owned)
    for item in HM.resolve_structure(owned):
        assert item["crafting"][0] == "Scale (Weapon)"
    item = next(HM.resolve_structure(owned))
    meta = HM.load()["records"][item["name"]]
    del item["crafting"]
    item.update(named_scale_source=owned[0]["named_scale_source"], socket_source="wiki_tail")
    for change in ({"type": "Quarterstaffs"}, {"ml": 30}, {"socket_source": "wiki"},
                   {"named_scale_source": 0}, {"crafting": []}):
        try:
            restore_scale(dict(item, **change), meta)
        except ValueError:
            continue
        raise AssertionError(f"unexpected named Scale receipt match for {change}")


def test_fixed_raid_markers_bind_both_revisions_and_preserve_duplicate_and_litany():
    from collections import Counter
    from src.upgraded_items import host_receipts, restore_marker
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    hosts = host_receipts(Path(HM.SHARD_PATH).parent)
    owned = [r for r in raw if "fixed_raid_source" in r]
    assert len(owned) == 26 and all("crafting" not in r for r in owned)
    restored = list(HM.resolve_structure(owned))
    assert len(hosts) == 25 and set(hosts) == {i["url"] for i in restored}
    assert all(i["crafting"] == ["Upgradeable Item"] for i in restored)
    counts = Counter(i["name"] for i in restored)
    assert counts["Unwavering Ardency"] == 2 and counts["Litany of the Dead"] == 1
    item = dict(restored[0], fixed_raid_source=owned[0]["fixed_raid_source"])
    del item["crafting"]
    meta = HM.load()["records"][item["name"]]
    for change, m in (({"ml": 2}, meta), ({"type": "Orbs"}, meta), ({"url": "/page/Item:Other"}, meta),
                      ({"fixed_raid_source": owned[1]["fixed_raid_source"]}, meta), ({"crafting": []}, meta),
                      ({}, dict(meta, revid=0))):
        try:
            restore_marker(dict(item, **change), hosts, m)
        except ValueError:
            continue
        raise AssertionError(f"incorrect fixed raid marker accepted for {change}")


def test_membership_receipts_preserve_order_and_reject_stale_or_duplicate_carriers():
    from src.random_membership_hosts import host_receipts, restore_markers
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "random_membership_source" in r]
    assert len(owned) == 4 and all("crafting" not in r for r in owned)
    hosts = host_receipts()
    for r, item in zip(owned, HM.resolve_structure(owned)):
        entry = hosts[item["url"]]
        labels = item["crafting"]
        assert labels[3:3 + len(entry[1])] == list(entry[1])
        meta = HM.load()["records"][item["name"]]
        probe = dict(item, random_membership_source=r["random_membership_source"])
        del probe["crafting"]
        for change, m in (({"random_membership_source": ""}, meta), ({"crafting": []}, meta),
                          ({"slot": "other"}, meta), ({}, dict(meta, revid=0))):
            try:
                restore_markers(dict(probe, **change), hosts, m)
            except ValueError:
                continue
            raise AssertionError(f"invalid random membership receipt accepted for {change}")


def test_ability_roll_receipts_bind_host_revision_order_and_existing_typed_menu():
    from unittest.mock import patch
    from src import ability_roll_hosts as a
    from src.crafting_catalog import load_catalog
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owned = [r for r in raw if "ability_roll_source" in r]
    assert len(owned) == 17 and all("crafting" not in r for r in owned)
    hosts = a.host_receipts()
    item = next(HM.resolve_structure(owned))
    meta = HM.load()["records"][item["name"]]
    probe = dict(item, ability_roll_source=owned[0]["ability_roll_source"])
    del probe["crafting"]
    for change, metadata in (({"slot": "other"}, meta), ({"crafting": []}, meta),
                             ({"ability_roll_source": ""}, meta), ({}, dict(meta, revid=0))):
        try:
            a.restore_marker(dict(probe, **change), hosts, metadata)
        except ValueError:
            continue
        raise AssertionError("accepted conflicting ability host")
    pool = load_catalog()
    pool[a.ABILITY][item["name"]].reverse()
    with patch("src.crafting_catalog.load_catalog", return_value=pool):
        try:
            a.host_receipts()
        except ValueError:
            return
    raise AssertionError("accepted reordered ability menu")


def test_ordered_host_receipts_bind_whole_options_printed_order_and_revision():
    from copy import deepcopy
    from unittest.mock import patch
    from src import ordered_roll_hosts as o
    from src import crafting_catalog
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    hosts = o.host_receipts()
    owned = [r for r in raw if "ordered_roll_source" in r]
    assert len(owned) == len(hosts) == 47
    assert sum(len(entry[2]) for entry in hosts.values()) == 53
    assert all("crafting" not in r for r in owned)
    item = next(i for i in HM.resolve_structure(owned) if i["name"].startswith("Drow Dagger"))
    key, token, (label,) = hosts[item["url"]]
    meta = HM.load()["records"][item["name"]]
    probe = dict(item, ordered_roll_source=token)
    del probe["crafting"]
    for change, m in (({"ordered_roll_source": ""}, meta), ({}, dict(meta, revid=0)),
                      ({"slot": "Other"}, meta), ({"crafting": []}, meta)):
        try:
            o.restore(dict(probe, **change), hosts, m, "ordered_roll_source")
        except ValueError:
            continue
        raise AssertionError("accepted conflicting ordered host")
    catalog = crafting_catalog.load_catalog()
    assert hosts["/page/Item:The_Changestone"][2] == ["One of the following"] * 4
    sets = catalog["One of the following"]["Sphere of Souls"]
    assert [row["set"] for row in sets] == [
        "Eminence of Autumn", "Eminence of Spring", "Eminence of Summer", "Eminence of Winter"]
    for mode in ("missing", "duplicate", "split", "value", "type"):
        changed = deepcopy(catalog[label][item["name"]])
        if mode == "missing":
            changed.pop()
        elif mode == "duplicate":
            changed[-1] = changed[-2]
        elif mode == "split":
            changed[0]["affixes"].pop()
        else:
            changed[0]["affixes"][0][mode] = "wrong"
        with patch.dict(catalog[label], {item["name"]: changed}), patch.object(crafting_catalog, "load_catalog", return_value=catalog):
            try:
                o.host_receipts()
            except ValueError:
                continue
            raise AssertionError(f"accepted {mode} option drift")


def test_quarterstaff_receipt_rejects_collapsed_specialty_pool_and_extra_prefix():
    from unittest.mock import patch
    from src import ordered_roll_hosts as o
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    staff = next(r for r in raw if r["name"] == "Attuned Bone Quarterstaff")
    resolved = next(HM.resolve_structure([staff]))
    assert resolved["crafting"][:4] == ["Claw (Weapon)", "Fang (Weapon) (quarterstaff)",
                                       "Horn (Weapon)", "Scale (Weapon) (quarterstaff)"]
    item = dict(resolved, staff_insert_source=staff["staff_insert_source"], socket_source="wiki_tail")
    del item["crafting"]
    meta = HM.load()["records"][staff["name"]]
    pools = o.dino_wiki_menus.menus()
    pools["Fang (Weapon) (quarterstaff)"] = pools["Fang (Weapon)"]
    with patch.object(o.dino_wiki_menus, "menus", return_value=pools):
        collapsed = o.staff_receipts()
    for bad, hosts in ((item, collapsed), (dict(item, crafting=[]), o.staff_receipts())):
        try:
            o.restore(bad, hosts, meta, "staff_insert_source")
        except ValueError:
            continue
        raise AssertionError("accepted changed quarterstaff specialty pool or duplicate prefix")


def test_corrected_level_rejects_historical_level_and_wrong_url_receipt():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    bottle = next(r for r in raw if r["name"] == "Bottled Fear")
    cloak = next(r for r in raw if r["name"] == "Cloak of Night (level 4)")
    for changed in (dict(bottle, ml=1), dict(bottle, url_source=cloak["url_source"])):
        try:
            list(HM.resolve_structure([changed]))
        except ValueError:
            continue
        raise AssertionError("accepted a duplicate level or a different item's receipt")

def test_category_exceptions_require_exact_host_revision_and_excluded_index():
    shard = HM.load()
    name = "Restored Elfcraft Breastplate"
    rows = json.loads(Path(planner_items.RAW_PATH).read_text())
    base = next(item for item in rows if item["name"] == name)
    assert base["structure_source"] == "wiki_equipment_category_708256"
    assert next(HM.resolve_structure([base], shard))["type"] == "Light armor"
    index = {"name": "Leaves of the Forest", "structure_source": "excluded_index_714483"}
    assert next(HM.resolve_structure([index], shard))["ml"] == 1
    for item, data in (
        (base, {"records": {name: dict(shard["records"][name], revid=1)}}),
        (dict(base, name="Another Mithral Armor"), shard),
        (dict(base, type="Light armor"), shard),
        (index, dict(shard, excluded={})),
        (index, dict(shard, records={**shard["records"], index["name"]: {"ml": 1}})),
    ):
        try:
            list(HM.resolve_structure([item], data))
        except ValueError:
            continue
        raise AssertionError("accepted conflicting armor or family index evidence")

def test_pack_export_spelling_requires_matching_quest_pack():
    row = {"name": "Host", "quest_source": "wiki", "pack_source": "wiki_quests_export:Vault of Night"}
    shard = {"records": {"Host": {"quests": ["Quest"], "revid": 1}}}
    evidence = {"kind": "pack-quest", "pack": "Vault of Night", "via": "quest infobox"}
    def resolve(entry):
        return next(HM.resolve_quest_sources([row], shard, pack_mapping={"Quest": entry}))
    assert resolve(evidence)["pack"] == "The Vault of Night"
    for entry in (dict(evidence, pack="The Necropolis, Part 4"), dict(evidence, kind="unknown"),
                  dict(evidence, pack="Lamordia"), dict(evidence, via="")):
        try:
            resolve(entry)
        except ValueError:
            continue
        raise AssertionError("accepted conflicting pack source")


def test_printed_lore_rough_hide_and_power_carriers_reject_source_drift():
    from unittest.mock import patch
    from src import wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    hosts = [r for r in raw if r.get("affix_carrier_source", "").startswith("printed:")]
    assert len(hosts) == 33
    assert sum(len(r["affixes"]) for r in HM.resolve_structure(hosts)) == 129
    for host in hosts:
        name = host["name"]
        receipt = carriers._records(carriers.SHARD, carriers.SHARD.stat().st_mtime_ns)[name]
        changed = receipt["affixes"][::-1] or [["Power", "Enhancement", 1]]
        for altered in (dict(receipt, revid=0), dict(receipt, affixes=changed),
                        dict(receipt, unread=True)):
            with patch.object(carriers, "_records", return_value={name: altered}):
                try:
                    carriers.carrier_affixes(host)
                except ValueError:
                    continue
                raise AssertionError(f"accepted changed receipt for {name}")


def test_lore_category_ranks_match_the_exact_ordered_item_receipt():
    from src import wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    hosts = [r for r in raw if r.get("affix_carrier_source", "").startswith("lore:")]
    resolved = list(HM.resolve_structure(hosts))
    assert len(hosts) == 48 and sum(len(r["affixes"]) for r in resolved) == 193
    original = hosts[0]
    name = original["name"]
    receipt = carriers._records(carriers.SHARD, carriers.SHARD.stat().st_mtime_ns)[name]
    sheet = carriers.SHARD.with_name("roman_element_lore.json")
    members = carriers._lore_members(sheet, sheet.stat().st_mtime_ns)[name]
    host = resolved[0]
    identity = [host["url"], host["ml"], host["type"], host["slot"], receipt["revid"]]
    for changed, group, key in [
            (dict(receipt, affixes=receipt["affixes"][::-1]), members, identity),
            (dict(receipt, revid=1), members, identity),
            (receipt, [dict(members[0], numeral="XII")], identity),
            (receipt, members, [identity[0], 1, *identity[2:]])]:
        try:
            signature, _ = carriers.lore_rank_carrier(name, changed, group, key)
        except ValueError:
            continue
        assert signature != original["affix_carrier_source"]


def test_reviewed_pack_access_rejects_wrong_pack_revision_host_or_quest():
    from src import adventure_packs
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [r for r in raw if r.get("pack_source", "").startswith("wiki_access:")]
    assert len(owners) == 155
    host = next(r for r in owners if r["name"] == "Celestial Oak")
    quest = "Legendary Hound of Xoriat"
    real = adventure_packs.load()[quest]
    for item, mapping in [
            (host, {quest: dict(real, revision=714899)}),
            (host, {quest: dict(real, pack="The Vale of Twilight")}),
            (host, {"Legendary Tempest's Spine": real}),
            (dict(host, name="Terminus"), {quest: real}),
            (dict(host, pack="The Vale of Twilight"), {quest: real})]:
        try:
            list(HM.resolve_quest_sources([item], pack_mapping=mapping))
        except ValueError:
            continue
        raise AssertionError("accepted inconsistent pack access evidence")
    for r in raw:
        if r.get("pack") == "Lamordia":
            assert r["name"] in {"Cataclysmic " + s for s in
                                 ("Buckler", "Small Shield", "Large Shield", "Tower Shield")}


def test_dread_pack_requires_the_exact_accessory_item_and_location():
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [r for r in raw if r.get("pack_source") == "wiki_dread_accessory:704041"]
    assert len(owners) == 6
    for host in owners:
        name = host["name"]
        receipt = HM.load()["records"][name]
        assert next(HM.resolve_quest_sources([host]))["pack"] == "The Isle of Dread"
        for field, invalid in (("revid", 1), ("ml", 30), ("slot", "Weapon"),
                               ("type", "Daggers"), ("quests", ["Dinosaur Bone crafting"])):
            try:
                list(HM.resolve_quest_sources([host], {"records": {name: dict(receipt, **{field: invalid})}}))
            except ValueError:
                continue
            raise AssertionError(f"accepted wrong {field} on {name}")


def test_reward_pack_receipts_reject_drift():
    from unittest import TestCase
    raises = TestCase().assertRaises
    receipts = json.loads(Path("data/seed/compendium/reward_pack_hosts.json").read_text())
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    shard = HM.load()
    for host in (r for r in raw if "reward_pack_source" in r):
        item = next(HM.resolve_structure([host], shard))
        item.pop("pack")
        item["reward_pack_source"] = host["reward_pack_source"]
        name = item["name"]
        record = shard["records"][name]
        for patch in ({"ml": -1}, {"url": ""}, {"type": ""}, {"slot": ""}, {"pack": ""}):
            with raises(ValueError):
                HM._reward_pack(dict(item, **patch), record, receipts)
        for key in receipts[name]:
            altered = dict(receipts[name], **{key: None})
            with raises(ValueError):
                HM._reward_pack(item, record, {name: altered})
        with raises(ValueError):
            HM._reward_pack(item, dict(record, revid=0), receipts)


def test_partial_weapon_enhancements_reject_drift_and_keep_one_raw_tail():
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_affix_carriers as carriers, vocabulary
    rows = json.loads(Path(planner_items.RAW_PATH).read_text())
    host = next(r for r in rows if r["name"] == "The Cleaving Claw")
    token = host["affix_carrier_source"]
    receipt = json.loads(carriers.SHARD.read_text())["records"][host["name"]]
    expected = next(HM.resolve_structure([host]))["affixes"]
    assert list(vocabulary.iter_affixes(host)) == expected
    assert vocabulary._item_affixes(host) == expected
    raises = TestCase().assertRaises
    missing = dict(host)
    del missing["affix_carrier_source"]
    with raises(ValueError):
        next(HM.resolve_structure([missing]))
    for patch_row in ({"affixes": []}, {"affixes": expected}, {"affixes": expected[:1]},
                      {"affix_carrier_source": token.replace("0:0:", "1:0:")},
                      {"affix_carrier_source": token.replace("0:0:", "0:1:0:0:")},
                      {"affix_carrier_source": token[:-1]}, {"url": "/page/Item:Other"}):
        with raises(ValueError):
            carriers.carrier_affixes(dict(host, **patch_row))
    for change in ({"revid": 0}, {"unread": ["Enhancement bonus"]},
                   {"affixes": receipt["affixes"] * 2},
                   {"affixes": [["Enhancement Bonus (Weapon)", "Enhancement", 14]]}):
        with raises(ValueError):
            carriers.first_weapon_enhancement(host, dict(receipt, **change))
    for lines in (("Murderous Edge", "+15 Enhancement Bonus"),
                  ("+15 Enhancement Bonus", "+15 Enhancement Bonus"),
                  ("+15 Enhancement Bonus (conditional)",)):
        with patch("src.viktranium_weapon_hosts.unique_weapon_lines", return_value=lines), raises(ValueError):
            carriers.carrier_affixes(host)


def test_category_first_enhancement_receipts_and_negative_controls():
    from collections import Counter
    from unittest import TestCase
    from src import wiki_affix_carriers as carriers
    rows = json.loads(Path(planner_items.RAW_PATH).read_text())
    owners = [r for r in rows if r.get("affix_carrier_source", "").startswith("partial:category:")]
    hosts = carriers.category_enhancement_hosts()
    assert set(hosts) == {r["name"] for r in owners}
    assert Counter(row["category"] for row in hosts.values()) == {
        "Light armor": 48, "Medium armor": 34, "Heavy armor": 26, "Docents": 34, "Daggers": 31,
        "Short Swords": 22, "Tower shields": 22, "Quarterstaffs": 20, "Long Swords": 19,
        "Mauls": 13, "Large shields": 18, "Clubs": 15, "Cloth armor": 16, "Scimitars": 15,
        "Long Bows": 7, "Handwraps": 13, "Great Clubs": 12, "Dwarven War Axes": 12, "Kamas": 11,
        "Small shields": 11, "Falchions": 11, "Bucklers": 10,
        "Great Swords": 5, "Great Crossbows": 9, "Light Hammers": 8, "Throwing Daggers": 9, "Morningstars": 8, "Bastard Swords": 6, "Rapiers": 6, "Darts": 6}
    bow_names = {name for name, receipt in hosts.items() if receipt["category"] == "Long Bows"}
    copies = Counter(r["name"] for r in owners if r["name"] in bow_names)
    assert copies == {name: 2 for name in bow_names}
    assert "Dampened Greatclub of the Scrag" not in hosts
    assert not any(name.startswith("Hunter's Slayer (level ") for name in hosts)
    assert "Belashyrra's Cleansed Scepter" not in hosts
    assert all(name not in hosts for name in ("Legendary Madness of the Demon Lords",
               "Divinity, the Morninglord's Goal", "Sanctity, the Morninglord's Keep"))
    assert "Great Axes" not in {entry["category"] for entry in hosts.values()}
    for name in ("Duergarcraft Small Shield", "Duergarcraft Buckler"):
        item = next(r for r in owners if r["name"] == name)
        restored = next(HM.resolve_structure([item]))
        assert restored["slot"] == "Offhand"
        receipt = json.loads(carriers.SHARD.read_text())["records"][name]
        with TestCase().assertRaises(ValueError):
            carriers.category_first_enhancement(dict(item, slot="Weapon"), receipt, hosts[name])
    assert "Legendary Null Blade" not in hosts
    shield = next(r for r in owners if r["name"] == "Adherence")
    restored = next(HM.resolve_structure([shield]))
    assert restored["slot"] == "Offhand"
    assert restored["affixes"][0] == {"name": "Enhancement Bonus (Armor)", "type": "Enhancement", "value": "+5"}
    # Production restores the separately sourced qualifying hit before the category prefix.
    name = "Assassin Initiate's Leathers (level 13)"
    sample = next(r for r in owners if r["name"] == name)
    assert sample["affix_carrier_source"].startswith("partial:category:0:0:")
    assert sample["affixes"] == []
    revision, tail = carriers.armor_effect_affixes(sample)
    assert revision == 708564
    assert tail == [{"name": "Deception", "type": "Sneak Attack", "value": "2"}]
    category_input = dict(sample, affixes=tail)
    evidence = hosts[name]
    typed = json.loads(carriers.SHARD.read_text())["records"][name]
    resolved = next(HM.resolve_structure([sample]))
    assert evidence["item_revision"] == "708564" and evidence["line"] == "+4 Enhancement Bonus"
    assert resolved["affixes"] == [
        {"name": "Enhancement Bonus (Armor)", "type": "Enhancement", "value": "+4"},
        *tail,
    ]
    raises = TestCase().assertRaises
    for field, value in (("category_revision", 1), ("item_revision", 1), ("line", "+1 Enhancement Bonus (Tier 1)"),
                         ("item", "another host"), ("path", "/page/Item:Other"), ("ml", 99)):
        with raises(ValueError):
            carriers.category_first_enhancement(dict(resolved, affixes=tail), typed,
                                                dict(evidence, **{field: value}))
    for grants in ([*typed["affixes"], typed["affixes"][0]],
                   [*typed["affixes"], ["Universal Spell Power", "Implement", 3]]):
        with raises(ValueError):
            carriers.category_first_enhancement(category_input, dict(typed, affixes=grants), evidence)
    for patch in ({"affixes": resolved["affixes"]}, {"affixes": tail + tail},
                  {"affix_carrier_source": sample["affix_carrier_source"].replace("0:0:", "0:1:")}):
        with raises(ValueError):
            carriers.carrier_affixes(dict(sample, **patch))
    with raises(ValueError):
        next(HM.resolve_structure([{k: v for k, v in sample.items() if k != "affix_carrier_source"}]))


def test_celestial_numeric_literal_order_and_units():
    from unittest import TestCase
    from src import wiki_affix_carriers as carriers
    import csv
    rows = {r["item"]: r["lines"].split("|") for r in csv.DictReader(
        carriers.SHARD.with_name("celestial_category_lines.csv").read_text().splitlines())}
    assert len(rows) == 13 and sum(len(lines) - 2 for lines in rows.values()) == 64
    records = json.loads(carriers.SHARD.read_text())["records"]
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    raises = TestCase().assertRaises
    for name, pos, other in (("Breastplate of the Celestial Sage", 6, 5),
                              ("Platemail of the Celestial Avenger", 3, 4)):
        item = next(r for r in raw if r["name"] == name)
        lines = rows[name]
        typed = records[name]["affixes"]
        assert lines[pos] == "Parrying +6"
        assert next(HM.resolve_structure([item]))["affixes"][pos]["name"] == "Parrying"
        wrong = list(lines)
        wrong[pos], wrong[other] = wrong[other], wrong[pos]
        for changed in (wrong, [lines[0], "Fortification +141", *lines[2:]],
                        [lines[0], "Fortification +140%", *lines[2:]]):
            with raises(ValueError):
                carriers.celestial_tail(changed, typed, [dict(name="Blurry", type="Bool", value=1)])
        with raises(ValueError):
            carriers.celestial_tail(lines, typed, [dict(name="Blurry", type="Bool", value=1), dict(name="Sheltering")])


def test_ordered_numeric_receipts_fail_closed():
    from unittest import TestCase
    from src import wiki_affix_carriers as carriers
    hosts = carriers.ordered_numeric_hosts()
    assert len(hosts) == 248 and sum(len(row["positions"]) for row in hosts.values()) == 822
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    item = next(r for r in raw if r["name"] == "Frozen Plate")
    name = item["name"]
    row = hosts[name]
    receipt = json.loads(carriers.SHARD.read_text())["records"][name]
    raises = TestCase().assertRaises
    for change in ({"item_revision": 0}, {"category_revision": 1}, {"positions": [2, 1]},
                   {"positions": [1, 1]}, {"positions": [9]}, {"name": "other"}):
        with raises(ValueError):
            carriers.ordered_numeric_carrier(item, receipt, dict(row, **change))
    for text in ("Cold Absorption +17", "Cold Absorption +16%", "Cold Absorption +17% (Tier 1)"):
        lines = list(row["lines"])
        lines[2] = text
        with raises(ValueError):
            carriers.ordered_numeric_carrier(item, receipt, dict(row, lines=lines))
    with raises(ValueError):
        carriers.ordered_numeric_carrier(dict(item, affixes=item["affixes"]+[dict(name="Cold Absorption")]),
                                         receipt, row)
    with raises(ValueError):
        next(HM.resolve_structure([{k: v for k, v in item.items() if k != "affix_carrier_source"}]))
    assert hosts["Stinkpelt's Hide"]["positions"] == [1]
    assert hosts["Scales of Demogorgon"]["positions"] == [1, 2]


def test_finger_numeric_positions_require_printed_level_unit_and_revision():
    from unittest import TestCase
    from src import wiki_affix_carriers as carriers
    rows = carriers.ordered_numeric_hosts()
    owned = [row for row in rows.values() if row["type"] == "Finger items"]
    assert len(owned) == 21 and sum(len(row["positions"]) for row in owned) == 51
    assert all(name not in rows for name in ("Deathwarden", "Clouded Dreams"))
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    grants = json.loads(carriers.SHARD.read_text())["records"]
    for name, changes in (
        ("Ring of Alertness", {"printed_ml": "???"}),
        ("Ring of Alertness", {"printed_ml": "1"}),
        ("Storm Signet", {"printed_ml": "None"}),
        ("Storm Signet", {"category_revision": 622595}),
        ("Bound Elemental Ring of Flames", {"lines": ["Fire Lore +22", "Combustion +148"]}),
    ):
        with TestCase().assertRaises(ValueError):
            carriers.ordered_numeric_carrier(items[name], grants[name], dict(rows[name], **changes))


def test_back_and_club_numeric_literals_keep_unit_bucket_and_ordinal():
    from src import wiki_affix_carriers as carriers
    check = carriers.printed_numeric_matches
    assert check("Ice Lore +15%", ["Cold Lore", "Equipment", 15])
    assert not check("Ice Lore +15", ["Cold Lore", "Equipment", 15])
    assert not check("Void Lore +15%", ["Cold Lore", "Equipment", 15])
    assert not check("Natural Armor +7", ["Armor Class", "Deflection", 7])
    rows = carriers.ordered_numeric_hosts()
    assert "Silver Dragonscale Capelet" not in rows
    assert "Cloak of the Mimic (level 28)" not in rows
    assert rows["Capelet of Cuisine"]["positions"] == [0, 1, 2]


def test_rune_numeric_coordinates_require_independent_structural_receipts():
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_affix_carriers as carriers
    hosts = carriers.ordered_numeric_hosts()
    rune = [r for r in hosts.values() if r["type"] == "Rune Arms"]
    assert len(rune) == 35 and sum(len(r["positions"]) for r in rune) == 99
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    maw = hosts["The Unspeakable Maw"]
    assert list(zip(maw["printed_positions"], maw["positions"])) == [(3, 0), (4, 1), (5, 2)]
    receipt = json.loads(carriers.SHARD.read_text())["records"][maw["name"]]
    for label, grant in (("Insightful Spell Lore III", ["Spell Lore", "Insight", 2]),
                         ("Insightful Spell Lore II", ["Spell Lore", "Equipment", 2]),
                         ("Insightful Spell Lore II", ["Spell Lore", "Insight", 3])):
        lines = maw["lines"].copy()
        lines[4] = label
        grants = receipt["affixes"].copy()
        grants[1] = grant
        with TestCase().assertRaises(ValueError):
            carriers.ordered_numeric_carrier(raw[maw["name"]], dict(receipt, affixes=grants), dict(maw, lines=lines))
    name = "Glass Cannon"
    row = hosts[name]
    item = raw[name]
    receipt = json.loads(carriers.SHARD.read_text())["records"][name]
    raises = TestCase().assertRaises
    for index, changed in enumerate((["Maximum Charge Tier", "IV"],
                                     ["Rune Arm Imbue", "Fire V, Bludgeon V"], "Force Shot")):
        lines = list(row["lines"])
        lines[index] = changed
        with raises(ValueError):
            carriers.ordered_numeric_carrier(item, receipt, dict(row, lines=lines))
    for change in ({"category_revision": 0}, {"item_revision": 1}, {"ml": 23}, {"url": "/page/Item:Other"},
                   {"slot": "Weapon"}, {"type": "Clubs"}, {"positions": [0, 0]}, {"positions": [1]},
                   {"printed_positions": [2, 3, 4]}):
        with raises(ValueError):
            carriers.ordered_numeric_carrier(item, receipt, dict(row, **change))
    with raises(ValueError):
        carriers.ordered_numeric_carrier(dict(item, affixes=[{"name": "Intelligence"}]), receipt, row)
    for ml in (22, 23, 24):
        nature = f"Corruption of Nature (level {ml})"
        record = hosts[nature]
        grants = json.loads(carriers.SHARD.read_text())["records"][nature]
        assert record["printed_positions"] == [3, 4, 6]
        with raises(ValueError):
            carriers.ordered_numeric_carrier(raw[nature], grants, dict(record, printed_positions=[3, 4, 5]))
    with patch.object(carriers, "_rune_rows", return_value={}), raises(ValueError):
        carriers.ordered_numeric_carrier(item, receipt, row)


def test_neck_wrist_literal_qualifiers_units_and_held_ranks():
    from src import wiki_affix_carriers as carriers
    matches = carriers.printed_numeric_matches
    assert matches("Quality Fortification +40%", ["Fortification", "Quality", 40])
    assert not matches("Fortification +40%", ["Fortification", "Quality", 40])
    assert not matches("Quality Fortification +40", ["Fortification", "Quality", 40])
    rows = carriers.ordered_numeric_hosts()
    assert rows["Bracers of the Sun Soul"]["positions"] == [0, 1, 2]
    assert 1 in rows["Brightlord, the Sigil of the Flame"]["positions"]
    assert "Epic Jidz-Tet'ka" not in rows


def test_direct_siren_and_st_muray_receipts_preserve_channel_and_rank():
    from src import wiki_affix_carriers as carriers
    rows = carriers.ordered_numeric_hosts()
    for name, rev, value in (("Prototype I: Siren Test", 690547, 52),
                             ("Legendary Prototype I: Siren Test", 690527, 76)):
        row = rows[name]
        assert row["item_revision"] == rev and row["positions"][0] == 0 and row["printed_positions"][0] == 3
        line = row["lines"][3]
        assert carriers.printed_numeric_matches(line, ["Sonic Spell Power", "Insight", value])
        assert not carriers.printed_numeric_matches(line, ["Sonic Spell Power", "Equipment", value])
    row = rows["St. Mu'Ray's Fire"]
    assert row["item_revision"] == 699676 and list(zip(row["positions"], row["printed_positions"])) == [(0, 3), (1, 4), (2, 5)]
    assert not carriers.printed_numeric_matches(row["lines"][5], ["Spell Lore", "Equipment", 18])
    assert not carriers.printed_numeric_matches("Insightful Spell Lore II", ["Spell Lore", "Insight", 2])


def test_orb_and_accessory_literal_positions_and_qualifiers():
    from src import wiki_affix_carriers as carriers
    rows = carriers.ordered_numeric_hosts()
    assert rows["Resplendant Fury"]["positions"] == [0, 1]
    assert 3 in rows["Legendary Hat of the Head Chef"]["positions"]
    assert 1 in rows["The Two-Headed Platinum Piece"]["positions"]
    assert not carriers.printed_numeric_matches("+5 Orb Bonus", ["Orb Bonus", "Enhancement", 5])
    assert not carriers.printed_numeric_matches("Competence Healing Amplification +18",
                                               ["Healing Amplification", "Equipment", 18])
    assert not carriers.printed_numeric_matches("Linguistics 15", ["Linguistics", "Untyped", 15])


def test_legacy_category_grants_require_exact_identity_spelling_and_coordinates():
    from src import wiki_affix_carriers as c
    for name, printed, exported, grant, changed in (
        ("St. Mu'Ray's Fire", 4, 1, ["Electric Resistance", "Insight", 10],
         ["Insightful Electric Resistance - 10", "Inherent Electric Resistance - 5"]),
        ("Bracers of the Sun Soul", 2, 2, ["Parrying", "Insight", 8], ["Parrying VII"]),
    ):
        row = c.ordered_numeric_hosts()[name]
        assert c._legacy_category_grant(row, printed, exported, grant)
        for key in ("name", "url", "ml", "type", "slot", "item_revision", "category_revision"):
            assert not c._legacy_category_grant(dict(row, **{key: None}), printed, exported, grant)
        for line in changed:
            lines = row["lines"].copy()
            lines[printed] = line
            assert not c._legacy_category_grant(dict(row, lines=lines), printed, exported, grant)
        assert not c._legacy_category_grant(row, printed, exported + 1, grant)
        assert not c._legacy_category_grant(row, printed - 1, exported, grant)
        assert not c._legacy_category_grant(row, printed, exported, [grant[0], "Equipment", grant[2]])
        assert not c._legacy_category_grant(row, printed, exported, [*grant[:2], grant[2] + 1])


def test_held_upgrade_tiers_speed_and_shifted_nightshield_grants():
    from src import wiki_affix_carriers as carriers
    rows = carriers.ordered_numeric_hosts()
    for level in (20, 24):
        assert f"Epic Ornamented Dagger (legacy) (level {level})" not in rows
    assert rows["Epic Docent of Shadow (level 28)"]["positions"] == [0, 1]
    assert rows["Steel-Toed Steps"]["positions"] == [0, 1, 2]
    assert 0 not in rows["Official Kobold Union Buckle"]["positions"]


def test_inserted_effect_coordinates_reject_changed_or_duplicate_evidence():
    from unittest import TestCase
    from copy import deepcopy
    from src import wiki_affix_carriers as c
    hosts = c.ordered_numeric_hosts()
    receipts = json.loads(c.SHARD.read_text())["records"]
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, anchor, wrong in (
        ("Wall of Wood (level 17)", 2, "Shield Bashing +20%"),
        ("Epic Docent of Shadow (level 28)", 0, "Nightshield — 1 Charges"),
    ):
        row, receipt = hosts[name], receipts[name]
        first = row["positions"][0]
        for field, value in (("url", "/page/Item:Other"), ("slot", "Weapon"),
                             ("positions", [first, first]), ("printed_positions", row["positions"])):
            with TestCase().assertRaises(ValueError):
                c.ordered_numeric_carrier(raw[name], receipt, dict(row, **{field: value}))
        for lines in (row["lines"] + [row["lines"][anchor]],
                      row["lines"][:anchor] + [wrong] + row["lines"][anchor + 1:]):
            with TestCase().assertRaises(ValueError):
                c.ordered_numeric_carrier(raw[name], receipt, dict(row, lines=lines))
        changed = deepcopy(receipt)
        changed["affixes"][first + 1][1] = "Insight"
        with TestCase().assertRaises(ValueError):
            c.ordered_numeric_carrier(raw[name], changed, row)
        with TestCase().assertRaises(ValueError):
            c.ordered_numeric_carrier(dict(raw[name], affixes=[{"name": receipt["affixes"][first][0]}]), receipt, row)
    for ml, qualifier in ((15, "Exceptional"), (16, "Exceptional"), (17, "Equipment"),
                          (22, "Equipment"), (23, "Competence"), (24, "Competence")):
        name = f"Wall of Wood (level {ml})"
        row = hosts[name]
        assert receipts[name]["affixes"][3][1] == qualifier
        lines = list(row["lines"])
        lines[4] = lines[4].replace(qualifier, "Insightful")
        with TestCase().assertRaises(ValueError):
            c.ordered_numeric_carrier(raw[name], receipts[name], dict(row, lines=lines))


def test_individual_speed_and_shadow_robe_receipts_reject_changed_coordinates():
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_affix_carriers as c
    hosts = c.ordered_numeric_hosts()
    receipts = json.loads(c.SHARD.read_text())["records"]
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    name = "Steel-Toed Steps"
    with patch.dict(c._ITEM_SPEED, {635049: (28, 15)}), TestCase().assertRaises(ValueError):
        c.ordered_numeric_carrier(raw[name], receipts[name], hosts[name])
    name = "Epic Robe of Shadow (level 28)"
    row = hosts[name]
    with TestCase().assertRaises(ValueError):
        c.ordered_numeric_carrier(raw[name], receipts[name], dict(row, printed_positions=[1, 2, 3]))
    with TestCase().assertRaises(ValueError):
        c.ordered_numeric_carrier(dict(raw[name], affixes=[]), receipts[name], row)


def test_individual_first_enhancements_pin_conditions_revision_damage_and_identity():
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_affix_carriers as c
    receipts = json.loads(c.SHARD.read_text())["records"]
    from src.wiki_literal_grants import resolve_raw
    raw = [resolve_raw(item) for item in json.loads(Path(planner_items.RAW_PATH).read_text())]
    owners = [r for r in raw if r["name"] in c.ITEM_FIRST_GRANTS]
    assert all(r["affix_carrier_source"].startswith(("partial:item:first:", "partial:item:passive:")) for r in owners)
    assert len(owners) == len(c.ITEM_FIRST_GRANTS) == 23
    for row in owners:
        name = row["name"]
        receipt = receipts[name]
        c.carrier_affixes(row)
        for key, value in (("ml", -1), ("slot", "Armor"), ("url", "/page/Item:Other"), ("type", "Armor")):
            with TestCase().assertRaises(ValueError):
                c.individual_first_grant(dict(row, **{key: value}), receipt)
        for change in ({"unread": ["<unknown>"]}, {"revid": 0}, {"affixes": receipt["affixes"] * 2},
                       {"affixes": [["Other", "Enhancement", 1], *receipt["affixes"]]}):
            with TestCase().assertRaises(ValueError):
                c.individual_first_grant(row, dict(receipt, **change))
        record = c.ITEM_FIRST_GRANTS[name]
        with patch.dict(c.ITEM_FIRST_GRANTS, {name: (*record[:-1], 0)}), TestCase().assertRaises(ValueError):
            c.individual_first_grant(row, receipt)
        with TestCase().assertRaises(ValueError):
            c.individual_first_grant(dict(row, affixes=[{"name": "Enhancement Bonus (Weapon)"}]), receipt)


def test_three_metamagic_receipts_pin_rule_and_restore_only_the_prior_rank():
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]
    observed = json.loads((source.SHARD / "affix_tooltip.json").read_bytes())["harvested"]
    for index, name, rev, printed, feat, amount in (
        (34, "Acidic Insignia", 628144, 1, "Intensify", 2),
        (1716, "Elder's Focus", 629716, 0, "Extend", 1),
        (268, "Attunement's Gaze", 691213, 2, "Embolden", 2),
    ):
        item = raw[index]
        assert item["name"] == name and item["affixes"] == []
        proof = source._rows(source.RECEIPTS)[name]
        field = proof["metamagic"]
        stat = "Efficient Metamagic - " + feat
        assert proof["revision"] == meta[name]["revid"] == rev
        assert (field["raw"], field["printed_index"], field["typed_index"]) == (0, printed, None)
        assert field["tooltip"] == observed[stat]["tooltip"]
        assert field["printed"] == observed[stat]["label"]
        assert field["stated_bonus_type"] is None and field["discount_sp"] == amount
        grant = dict(name=stat, type="Enhancement", value=str(amount))
        expected = [grant]
        if index == 268:
            expected.append(dict(name="Improved Metamagic: Heighten", type="Bool", value=1))
        assert source.resolve_raw(item, meta)["affixes"] == expected
        assembled = next(HM.resolve_structure([item]))["affixes"]
        assert assembled[printed] == grant and assembled.count(grant) == 1
        if index == 268:
            assert assembled[3:] == expected[1:]
            missing = dict(proof, occurrences=[])
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(missing)), meta[name], missing)
        for key, bad in (("raw", 1), ("printed_index", printed + 1), ("typed_index", 0),
                         ("printed", "Improved Metamagic: Heighten"), ("tooltip", field["tooltip"] + " "),
                         ("stated_bonus_type", "Enhancement"), ("discount_sp", amount + 1),
                         ("rule_revision", 741330), ("stacking", "Stacks with like item effects."),
                         ("rule_effect", "All spells cost less."), ("typed_sha256", "changed")):
            wrong = dict(proof, metamagic={**field, key: bad})
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta[name], wrong)
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affix_carrier_source="changed"), meta[name])
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta[name], revid=rev + 1))
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affixes=[grant]), meta[name])


def test_five_rank_ii_receipts_keep_printed_and_structural_coordinates_separate():
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]
    for index, name, rev, printed, assembled, feat in (
        (531, "Bolt Insignia", 628652, 1, 1, "Intensify"),
        (2612, "Flame Insignia", 630877, 1, 1, "Intensify"),
        (2844, "Glacial Insignia", 631097, 1, 1, "Intensify"),
        (526, "Bluescale Guides", 628648, 0, 0, "Embolden"),
        (4786, "Legendary Night Hag's Heartstone", 691068, 3, 2, "Embolden"),
    ):
        item = raw[index]
        assert item["name"] == name and item["affixes"] == []
        proof = source._rows(source.RECEIPTS)[name]
        field = proof["metamagic"]
        stat = "Efficient Metamagic - " + feat
        assert proof["revision"] == meta[name]["revid"] == rev
        assert (field["raw"], field["printed_index"], field["typed_index"]) == (0, printed, None)
        assert field["tooltip"] == (f"{stat} II: The additional spell point cost for using the "
                                    f"{feat} Metamagic feat is reduced by 2 SP.")
        assert field["stated_bonus_type"] is None and field["discount_sp"] == 2
        table = "passive_item_prefix_rows" if index == 526 else "ordered_numeric_category_rows"
        row = source._rows(source.SHARD / (table + ".json"))[name]
        assert row["item_revision"] == rev and row["lines"][printed] == field["printed"] == stat + " II"
        grant = dict(name=stat, type="Enhancement", value="2")
        assert source.resolve_raw(item, meta)["affixes"] == [grant]
        grants = next(HM.resolve_structure([item]))["affixes"]
        assert grants[assembled] == grant and grants.count(grant) == 1
        for key, bad in (("raw", 1), ("printed_index", printed + 1), ("typed_index", 0),
                         ("source_revision_url", field["source_revision_url"] + "0"),
                         ("tooltip", field["tooltip"] + " "), ("stated_bonus_type", "Enhancement"),
                         ("discount_sp", 3), ("rule_revision", 741330), ("stacking", "Stacks."),
                         ("carrier", "changed"), ("typed_sha256", "changed")):
            wrong = dict(proof, metamagic={**field, key: bad})
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta[name], wrong)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta[name], revid=rev + 1))
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affixes=[grant]), meta[name])


def test_extend_receipts_bind_exact_host_order_type_and_existing_rank():
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]
    stat = "Efficient Metamagic - Extend"
    for index, name, rev, ml, pos, rank in (
        (6553, "Ring of the Black Abishai", 690556, 5, 3, 1),
        (2198, "Epic Ring of the Black Abishai", 690516, 20, 3, 2),
        (4938, "Legendary Ring of the Black Abishai", 690537, 30, 3, 2),
        (1974, "Epic Elder's Focus", 690949, 20, 3, 2),
        (3333, "Intricate Lenses", 631572, 15, 1, 2),
    ):
        item = raw[index]
        assert item["name"] == name and item["affixes"] == []
        proof = source._rows(source.RECEIPTS)[name]
        field = proof["metamagic"]
        assert (proof["revision"], proof["ml"]) == (rev, ml)
        assert (field["raw"], field["printed_index"], field["typed_index"]) == (0, pos, None)
        label = stat + (" I" if rank == 1 else " II")
        assert field["printed"] == label
        assert field["tooltip"] == (f"{label}: The additional spell point cost for using the "
                                    f"Extend Metamagic feat is reduced by {rank} SP.")
        assert field["discount_sp"] == rank and field["stated_bonus_type"] is None
        assert field["rule_revision"] == 741329
        table = {3333: source.DIRECT_PASSIVE, 1974: "ordered_numeric_category_rows"}.get(
            index, "passive_item_prefix_rows")
        prefix = source._rows(source.SHARD / (table + ".json"))[name]
        assert prefix.get("item_revision", prefix.get("revision")) == rev
        assert len(prefix["lines"]) == pos
        typed = source._rows(source.SHARD / "wiki_item_affixes.json")[name]
        assert typed["revid"] == rev and field["typed_sha256"] == source.digest(typed)
        assert all(a[0] != stat for a in typed["affixes"])
        grant = dict(name=stat, type="Enhancement", value=str(rank))
        expected = [grant]
        if index == 3333:
            expected.insert(0, dict(name="Intelligence", type="Enhancement", value="6"))
            assert field["race_required"] == "Deep Gnome"
            assert field["binding"] == "Bound to Character on Acquire"
            assert field["sentient_food"] is False and field["acquisition"] == "Advance to level 15 end reward"
            for occurrences in ([], proof["occurrences"] * 2, [dict(proof["occurrences"][0], raw=1)]):
                wrong = dict(proof, occurrences=occurrences)
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta[name], wrong)
        assert source.resolve_raw(item, meta)["affixes"] == expected
        assembled = next(HM.resolve_structure([item]))["affixes"]
        assert assembled[pos] == grant and assembled.count(grant) == 1
        for key, bad in (("raw", 1), ("printed_index", pos - 1), ("typed_index", 0),
                         ("source_revision_url", field["source_revision_url"] + "0"),
                         ("printed", label + "I"), ("tooltip", field["tooltip"] + " "),
                         ("stated_bonus_type", "Enhancement"), ("discount_sp", 3),
                         ("rule_revision", 741330), ("stacking", "Stacks."), ("carrier", "changed"),
                         ("typed_sha256", "changed"), ("race_required", "Human"), ("binding", "Unbound"),
                         ("sentient_food", True), ("acquisition", "Other")):
            wrong = dict(proof, metamagic={**field, key: bad})
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta[name], wrong)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta[name], revid=rev + 1))
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affixes=[grant]), meta[name])
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affix_carrier_source="other"), meta[name])


def test_insignia_owns_lore_and_numeric_grants_around_retained_metamagic():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    hosts = c.ordered_numeric_hosts()
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    for prefix in ("Acidic", "Bolt", "Flame", "Glacial"):
        name = f"{prefix} Insignia"
        row = hosts[name]
        item = next(r for r in raw if r["name"] == name)
        assert row["positions"] == [0, 1, 2]
        from src.wiki_literal_grants import resolve_raw
        assert item["affixes"] == []
        item = resolve_raw(item)
        assert item["affixes"][0]["name"] == "Efficient Metamagic - Intensify"
        for change in ({"positions": [0, 1]}, {"positions": [0, 2]}, {"item_revision": 0},
                       {"lines": [row["lines"][0].replace("21%", "21"), *row["lines"][1:]]}):
            with TestCase().assertRaises(ValueError):
                c.ordered_numeric_carrier(item, receipts[name], dict(row, **change))


def test_activated_first_line_keeps_charges_and_binds_all_three_coordinates():
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_affix_carriers as c
    hosts = json.loads(c.SHARD.with_name("activated_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    from src.wiki_literal_grants import resolve_raw
    raw = [resolve_raw(item) for item in json.loads(Path(planner_items.RAW_PATH).read_text())]
    owners = [r for r in raw if r.get("affix_carrier_source", "").startswith("partial:item:activated:")]
    assert {r["name"] for r in owners} == hosts.keys() and len(owners) == 105
    assert sum(len(row["coordinates"]) for row in hosts.values()) == 337
    for item in owners:
        name = item["name"]
        row, receipt = hosts[name], receipts[name]
        _, restored = c.carrier_affixes(item)
        original = item
        if "armor_effect_source" in item:
            from src import wiki_armor_effects as effects
            item = dict(item, affixes=effects.restore(item, effects.armor_effect_hosts()[name], HM.load()["records"][name]))
        if "occurrence_source" in item:
            # The independently sourced clicky is available before this activation carrier.
            item = dict(item, affixes=c.restore_item_occurrences(item, receipt, c.item_occurrence_hosts()[name]))
        assert restored[0] == item["affixes"][0]
        first, *rest = row["coordinates"]
        for change in ({"activation": "Rage — 9 Charges"}, {"item_revision": 0}, {"category_revision": 0},
                       {"coordinates": [[0, 0, 1], *rest]}, {"coordinates": [[1, 1, 1], *rest]},
                       {"coordinates": [[1, 0, 0], *rest]}, {"coordinates": [first, first, *rest]},
                       {"lines": [row["activation"], "Unknown +1", *row["lines"][2:]]}):
            with TestCase().assertRaises(ValueError):
                c.activated_prefix_carrier(item, receipt, dict(row, **change))
        for change in ({"ml": -1}, {"slot": "WrongSlot"}, {"type": "UnknownType"}, {"url": "/page/Item:Other"},
                       {"affixes": item["affixes"][1:]}, {"affixes": [*item["affixes"], restored[first[2]]]},
                       {"affixes": [restored[0], *item["affixes"]]}):
            with TestCase().assertRaises(ValueError):
                c.activated_prefix_carrier(dict(item, **change), receipt, row)
        replacement = row["activation"] + " (Recharged/Day:1)" if "(" not in row["activation"] else row["activation"].split(" (")[0]
        changed = dict(row, activation=replacement, lines=[replacement, *row["lines"][1:]])
        original_records = c._records
        def mutated_records(path, stamp):
            return {name: changed} if path.name == "activated_prefix_rows.json" else original_records(path, stamp)
        with patch.object(c, "_records", side_effect=mutated_records), TestCase().assertRaises(ValueError):
            c.carrier_affixes(original)


def _assert_noxious_enlarge_sources_preserve_rank_order_and_single_ownership():
    from unittest import TestCase
    from src import wiki_affix_carriers as c, wiki_armor_effects as w
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    meta = HM.load()["records"]
    for index, name, rev, rank, fire, lore, order in (
        (6071, "Noxious Embers", 633792, "1", "78", "3", (0, 2, 1, 3)),
        (2148, "Epic Noxious Embers", 684823, "2", "142", "12", (0, 1, 2, 3)),
    ):
        from src.wiki_literal_grants import resolve_raw
        item = resolve_raw(raw[index])
        row = w.armor_effect_hosts()[name]
        assert item["name"] == name
        assert all(a["name"] != "Efficient Metamagic - Enlarge" for a in item["affixes"])
        grants = [
            dict(name="Lesser Maximize clicky", type="Bool", value=1),
            dict(name="Efficient Metamagic - Enlarge", type="Enhancement", value=rank),
            dict(name="Fire Spell Power", type="Equipment", value=fire),
            dict(name="Spell Lore", type="Equipment", value=lore),
        ]
        assert c.carrier_affixes(item) == (rev, [grants[i] for i in order])
        printed = 2 if rank == "1" else 1
        bad_prefix = list(row["prefix"])
        bad_prefix[printed] = "Efficient Metamagic - Enlarge III"
        for bad in (
            dict(row, prefix=bad_prefix),
            dict(row, positions=[]),
            dict(row, revision=rev + 1),
            dict(row, metamagic_receipt={"revision": 741329, "stated_bonus_type": "Enhancement"}),
        ):
            signed = dict(item, armor_effect_source=w.signature(bad, item["affixes"], item["affix_carrier_source"]))
            with TestCase().assertRaises(ValueError):
                w.restore(signed, bad, meta[name])
        duplicate = [*item["affixes"], grants[1]]
        signed = dict(item, affixes=duplicate,
                      armor_effect_source=w.signature(row, duplicate, item["affix_carrier_source"]))
        with TestCase().assertRaises(ValueError):
            w.restore(signed, row, meta[name])


def test_activated_items_reject_changed_intervening_effects_and_rank_ownership():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    hosts = json.loads(c.SHARD.with_name("activated_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    from src.wiki_literal_grants import resolve_raw
    items = {r["name"]: resolve_raw(r) for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, printed in (("Gorgon Armor", 3), ("Legendary Gorgon Armor", 3), ("Perfected Darkstorm Helm", 2), ("Perfected Helm of the Red Dragon", 3),
                          ("Epic Dragon's Eye", 2), ("Perfected Dragon's Eye", 4),
                          ("Epic Deific Diadem", 1), ("Mindfury Symbiont", 2)):
        row = hosts[name]
        lines = list(row["lines"])
        lines[printed] = "Changed preceding grant"
        with TestCase().assertRaises(ValueError):
            c.activated_prefix_carrier(items[name], receipts[name], dict(row, lines=lines))
    assert {"name": "Speed", "type": "Enhancement", "value": "30"} in c.carrier_affixes(items["Doctor Lifestone's Hunting Horn"])[1]
    assert {"name": "Spell Lore", "type": "Equipment", "value": "6"} in c.carrier_affixes(items["Mindfury Symbiont"])[1]


def test_individual_activation_receipts_hold_revision_changes_and_intervening_effects():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    hosts = json.loads(c.SHARD.with_name("activated_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, observed_revision in (("Circle of Hatred", 731234), ("Circle of Malevolence", 731239),
                                    ("Epic Ring of Baphomet", 731236), ("Ring of Baphomet", 731232),
                                    ("Ring of Master Artifice (level 3)", 731224), ("Epic Scorched Bracers", 726887),
                                    ("Epic Diabolist's Docent", 731631), ("Epic Diabolist's Robe", 731632)):
        assert receipts[name]["revid"] != observed_revision and name not in hosts
    for name, idx in (("Scorched Bracers", 2), ("Legendary Scorched Bracers", 2),
                      ("Perfected Torc of Prince Raiyum-de II", 1), ("Belt of Braided Beards", 3),
                      ("Legendary Diabolist's Docent", 1)):
        row = hosts[name]
        assert row["source_kind"] == "individual item" and "category_revision" not in row
        lines = row["lines"].copy()
        lines[idx] = "Unknown"
        with TestCase().assertRaises(ValueError):
            c.activated_prefix_carrier(items[name], receipts[name], dict(row, lines=lines))


def test_activated_weapon_prefixes_and_inserted_armor_effects_are_exact():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    rows = json.loads(c.SHARD.with_name("activated_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, positions in (("Legendary Master Transmuter's Staff", (1, 2)), ("Echo of The Tome of Strahd", (1, 4)),
                            ("Legendary Smuggler's Gear", (1, 4)), ("Legendary Stinkpelt's Hide", (1, 3))):
        row = rows[name]
        for position in positions:
            lines = row["lines"].copy()
            lines[position] = "Different effect"
            with TestCase().assertRaises(ValueError):
                c.activated_prefix_carrier(items[name], receipts[name], dict(row, lines=lines))


def test_individual_activations_preserve_separate_owners_and_base_charges():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    rows = json.loads(c.SHARD.with_name("activated_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, positions in (("Bloodrage Symbiont", (2, 3)), ("Epic Token of the Proven", (1, 3)),
                            ("Twisted Talisman", (1, 2)), ("Epic Wolf Whistle", (1,)),
                            ("Legendary Helm of the Red Dragon", (2, 3))):
        row = rows[name]
        for pos in positions:
            lines = row["lines"].copy()
            lines[pos] = "Different effect"
            with TestCase().assertRaises(ValueError):
                c.activated_prefix_carrier(items[name], receipts[name], dict(row, lines=lines))
    assert rows["Amulet of the Stormreaver"]["lines"][1:] == ["Electric Resistance +30", "Protection +4"]
    assert rows["Noxious Embers"]["activation"] == "Lesser Maximize — 3 Charges"
    row = rows["Noxious Embers"]
    assert row["lines"][-1] == "Spell Lore III"
    assert all(a["name"] != "Spell Lore" for a in items["Noxious Embers"]["affixes"])
    with TestCase().assertRaises(ValueError):
        c.activated_prefix_carrier(items["Noxious Embers"], receipts["Noxious Embers"],
                                   dict(row, lines=[*row["lines"][:-1], "Spell Lore VI"]))
    assert "Drow Captain's Mask" not in rows and receipts["Drow Captain's Mask"]["revid"] == 702010
    _assert_noxious_enlarge_sources_preserve_rank_order_and_single_ownership()


def _before_absorption_occurrences(item, receipt):
    from src import wiki_affix_carriers as carriers
    name = item["name"]
    if name not in carriers.charged_absorption.CARRIER_FILES:
        return item
    path = carriers.SHARD.with_name(carriers.charged_absorption.CARRIER_FILES[name])
    observation = json.loads(path.read_bytes())["records"][name]
    return carriers.charged_absorption.restore_carrier(item, observation, receipt)


def test_passive_item_coordinates_reject_source_drift_and_double_ownership():
    from collections import Counter
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    from src.wiki_literal_grants import resolve_raw
    items = [resolve_raw(item) for item in json.loads(Path(planner_items.RAW_PATH).read_text())]
    owners = [r for r in items if r.get("affix_carrier_source", "").startswith(("partial:item:passive:", "partial:category:item:passive:"))]
    bow_counts = Counter(r["name"] for r in owners if rows[r["name"]]["type"] == "Long Bows")
    assert len(bow_counts) == 9 and set(bow_counts.values()) == {2}
    assert len(owners) == 731 and len(rows) == 722
    assert sum(len(row["coordinates"]) for row in rows.values()) == 1582
    for item in owners:
        n = item["name"]
        row = rows[n]
        _, rebuilt = c.carrier_affixes(item)
        item = c.restore_acd(_before_absorption_occurrences(item, receipts[n]), "carrier")
        p, t, e = row["coordinates"][0]
        for change in ({"item_revision": 0}, {"coordinates": [[p+1,t,e], *row["coordinates"][1:]]},
                       {"coordinates": [[p,t,e+1], *row["coordinates"][1:]]},
                       {"lines": ["Unknown occurrence", *row["lines"][1:]]}):
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, **change))
        for change in ({"url": "/page/Item:Other"}, {"ml": -1}, {"slot": "Unknown"},
                       {"affixes": [*item["affixes"], rebuilt[e]]}):
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(dict(item, **change), receipts[n], row)
        for field in ("shield_bonus", "effect_revision"):
            if field in row:
                with TestCase().assertRaises(ValueError):
                    c.passive_item_carrier(item, receipts[n], dict(row, **{field: 0}))
        if "Spectre Deflector" in n:
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(dict(item, affixes=[rebuilt[0], *item["affixes"]]), receipts[n], row)
            lines = row["lines"].copy()
            lines[2] = "Ghostbane 99"
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, lines=lines))
        if n in ("Sign of Xoriat", "Epic Adherent's Pendant", "Adherent's Pendant"):
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, lines=[row["lines"][0].replace("UMD:", "Level:"), *row["lines"][1:]]))
        if n == "Sign of Xoriat":
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, lines=[row["lines"][0], "Shout — 4 Charges", *row["lines"][2:]]))
        if n == "Legendary Corroded Iron Figurine":
            for bonus in ("Insight", "Enhancement"):
                collision = dict(name="Stunning", type=bonus, value="6")
                with TestCase().assertRaises(ValueError):
                    c.passive_item_carrier(dict(item, affixes=[*item["affixes"], collision]), receipts[n], row)
        if n == "Demogorgon's Reign":
            lines = [line.replace("Recharged/Day: 10", "Recharged/Day: 1") for line in row["lines"]]
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, lines=lines))
        if n == "Boots of Blessed Travels":
            for replacement in ("Speed +30%", "Speed XIV"):
                lines = [replacement if line == "Speed XV" else line for line in row["lines"]]
                with TestCase().assertRaises(ValueError):
                    c.passive_item_carrier(item, receipts[n], dict(row, lines=lines))
        if "damage_bonus" in row:
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, damage_bonus=row["damage_bonus"] + 1))
        if n == "Robe of Shadow (level 16)":
            for index, replacement in ((0, "Nightshield — 5 Charges"), (2, "Void Lore VI"), (3, "Superior False Life")):
                changed = row["lines"].copy()
                changed[index] = replacement
                with TestCase().assertRaises(ValueError):
                    c.passive_item_carrier(item, receipts[n], dict(row, lines=changed))
        if "rune_fields" in row:
            tier, imbue, shot = row["rune_fields"]
            for fields in ([["Maximum Charge Tier", "IX"], imbue, shot], [tier, ["Rune Arm Imbue", "Other"], shot],
                           [tier, imbue, "Other Shot"]):
                with TestCase().assertRaises(ValueError):
                    c.passive_item_carrier(item, receipts[n], dict(row, rune_fields=fields))
        if "body_bonuses" in row:
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, body_bonuses=list(reversed(row["body_bonuses"]))))
        if "category_revision" in row:
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, category_revision=0))
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(dict(item, affixes=[rebuilt[0], *item["affixes"]]), receipts[n], row)

        if n in ("Conduit of the Arcane", "Legendary Conduit of the Arcane"):
            heroic = n == "Conduit of the Arcane"
            rule = row["metamagic_receipt"]
            expected = {"Maximize": 2} if heroic else {"Maximize": 4, "Empower": 2, "Intensify": 2}
            assert rule["discount_sp"] == expected and rule["stated_bonus_type"] is None
            assert [g["name"] for g in rebuilt] == [
                "Wizardry", *["Efficient Metamagic - " + feat for feat in expected]]
            assert [g["value"] for g in rebuilt] == (
                ["41", "1"] if heroic else ["269", "2", "2", "2"])
            wrong_lines = [*row["lines"]]
            wrong_lines[1] = "Efficient Metamagic - Maximize " + ("II" if heroic else "I")
            for state in (
                dict(row, lines=wrong_lines),
                dict(row, lines=[row["lines"][0], *reversed(row["lines"][1:])])
                    if not heroic else dict(row, ml=29),
                dict(row, metamagic_receipt=dict(rule, stated_bonus_type="Enhancement")),
                dict(row, metamagic_receipt=dict(rule, revision=0)),
            ):
                with TestCase().assertRaises(ValueError):
                    c.passive_item_carrier(item, receipts[n], state)
            grants = [list(g) for g in receipts[n]["affixes"]]
            grants.append(["Efficient Metamagic - Maximize", "Enhancement", 2 if heroic else 1])
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, dict(receipts[n], affixes=grants), row)

        if n in ("Marilith Chain", "Cavalry Plate (level 4)", "Legendary Tourney Armor"):
            printed = 1 if n.startswith("Cavalry") else 2
            altered = row["lines"].copy()
            altered[printed] += " (conditional)"
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(item, receipts[n], dict(row, lines=altered))


def test_shield_receipts_keep_infobox_and_distinct_sheltering_bonuses_separate():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, index, wrong in (
        ("Weathered Targe", 3, "Quality Magical Sheltering +6"),
        ("Shield of Morning (level 17)", 0, "Shield of Greater Sunburst"),
        ("Bastion (level 16)", 3, "DR 5/Slashing"),
        ("Large Shield of the Fallen Age", 1, "Shield Bashing +23%"),
        ("Buckler of the Demonic Soldier", 1, "Dazing VII"),
        ("Buckler of the Golden Age", 3, "Greater Shield Spikes"),
    ):
        row = rows[name]
        altered = list(row["lines"])
        altered[index] = wrong
        for change in ({"lines": altered}, {"shield_bonus": row["shield_bonus"] + 1}):
            with TestCase().assertRaises(ValueError):
                c.passive_item_carrier(items[name], receipts[name], dict(row, **change))
    name = "Mythic Bone Crusher"
    with TestCase().assertRaises(ValueError):
        c.passive_item_carrier(items[name], receipts[name], dict(rows[name], damage_bonus=15))


def test_abishai_spell_power_channels_and_school_bonus_types_are_distinct():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    name = "Ring of the Green Abishai"
    row = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"][name]
    receipt = json.loads(c.SHARD.read_text())["records"][name]
    item = next(r for r in json.loads(Path(planner_items.RAW_PATH).read_text()) if r["name"] == name)
    from src.wiki_literal_grants import resolve_raw
    item = resolve_raw(item)
    _, rebuilt = c.carrier_affixes(item)
    assert [(a["name"], a["type"]) for a in rebuilt[:3]] == [
        ("Negative Spell Power", "Insight"), ("Negative Spell Power", "Quality"), ("Necromancy Focus", "Equipment")]
    wrong_grants = [list(g) for g in receipt["affixes"]]
    wrong_grants[2][1] = "Enhancement"
    with TestCase().assertRaises(ValueError):
        c.passive_item_carrier(item, dict(receipt, affixes=wrong_grants), row)


def test_leaden_clouds_and_worldshaper_keep_distinct_intervening_grants():
    from unittest import TestCase
    from src import wiki_affix_carriers as c

    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, index, wrong in (
        ("Hammer of the Leaden Clouds (level 13)", 2, "Sonic Lore VI"),
        ("Hammer of the Leaden Clouds (level 25)", 2, "Sonic Lore V"),
        ("Dream of the Worldshaper", 2, "Nightmare Guard"),
        ("Legendary Dream of the Worldshaper", 1, "Spell Absorption - 5 Charges (Recharged/Day: 1)"),
    ):
        row = rows[name]
        lines = list(row["lines"])
        item = _before_absorption_occurrences(items[name], receipts[name])
        lines[index] = wrong
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(item, receipts[name], dict(row, lines=lines))

def test_longbow_receipts_reject_changed_ranks_and_conditional_effects():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, index, wrong in (
        ("Legendary First Course Finder", 3, "Fiery 4"),
        ("Epic Bow of the Elements (Air)", 2, "Sovereign Lightning Strike"),
        ("Legendary Bow of the Elements (Air)", 3, "Shocking Blast 4"),
        ("Dampened Shatterbow", 4, "Move Silently +5"),
        ("Ember Longbow", 0, "+1 Enhancement Bonus"),
        ("The Faceless Lord's Reach", 2, "Revel in Blood (Slashing)"),
    ):
        row = rows[name]
        lines = list(row["lines"])
        lines[index] = wrong
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(items[name], receipts[name], dict(row, lines=lines))

def test_sword_effect_ranks_and_on_hit_vs_critical_order():
    from unittest import TestCase
    from src import wiki_affix_carriers as c

    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, index, wrong in (
        ("Frozen Sword Fish", 3, "Freezing 10"),
        ("Legendary Fried Sword Fish", 4, "Flaming"),
        ("Drysvayla's Razor", 2, "Toxic 16"),
        ("Echo of the Artblade", 2, "Nullmagic Strike"),
        ("Ember Longsword", 0, "+1 Enhancement Bonus"),
    ):
        row = rows[name]
        lines = list(row["lines"])
        lines[index] = wrong
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(items[name], receipts[name], dict(row, lines=lines))

def test_quarterstaff_weapon_and_spell_grants_keep_order_type_and_rank():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    receipts = json.loads(c.SHARD.read_text())["records"]
    passive = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    for name, index, wrong in (("Epic Souleater", 4, "Vampirism 3"),
                               ("Legendary Souleater", 5, "Negativity 4"),
                               ("Arcane Shard", 0, "Spellcasting Implement +10")):
        row = passive[name]
        lines = list(row["lines"])
        lines[index] = wrong
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(raw[name], receipts[name], dict(row, lines=lines))
    for index, wrong in ((0, "Spellcasting Implement +29"), (1, "+6 Enhancement Bonus"), (2, "Firestorm Lore +21%")):
        name = "Firestorm Conduit"
        row = c.ordered_numeric_hosts()[name]
        lines = list(row["lines"])
        lines[index] = wrong
        with TestCase().assertRaises(ValueError):
            c.ordered_numeric_carrier(raw[name], receipts[name], dict(row, lines=lines))

    for name, index, wrong in (("The Eclipse Itself", 2, "Completed Weapon"),
                               ("Staff of the Necromancer", 5, "Arcane Augmentation IX"),
                               ("Legendary Slave Master's Staff", 6, "Elemental Resonance +70")):
        row = c.ordered_numeric_hosts()[name]
        lines = list(row["lines"])
        lines[index] = wrong
        with TestCase().assertRaises(ValueError):
            c.ordered_numeric_carrier(raw[name], receipts[name], dict(row, lines=lines))

def test_club_receipts_reject_wrong_grip_metamagic_rank_and_burn_order():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    receipts = json.loads(c.SHARD.read_text())["records"]
    for name, index, wrong in (
        ("Legendary Defiled Reliquary Blessed Sceptre", 4, "Efficient Metamagic - Maximize I"),
        ("Legendary Defiled Reliquary Deathly Sceptre", 5, "Vile Grip of the Hidden Hand"),
        ("Legendary Sceptre of the Oozing Hunger", 2, "Potency +49"),
    ):
        row = c.ordered_numeric_hosts()[name]
        lines = list(row["lines"])
        lines[index] = wrong
        with TestCase().assertRaises(ValueError):
            c.ordered_numeric_carrier(items[name], receipts[name], dict(row, lines=lines))


def test_forest_armor_and_dagger_receipts_bind_qualifiers_and_fixed_occurrences():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    receipts = json.loads(c.SHARD.read_text())["records"]
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    for name, index, changed in (
        ("Livewood Core (level 17)", 3, "Insightful Fortification +25%"),
        ("Leaves of the Forest (level 15)", 2, "Fortification +10%"),
        ("Docent of the Flames", 0, "Nightshield — 2 Charges"),
        ("Epic Slice", 3, "Destruction"),
        ("Slice", 1, "Heartseeker VI"),
        ("Tailara's Wraps", 1, "Chilling 7"),
        ("Sunken Blasphemy", 1, "Keen"),
        ("Epic Fanged Gloves", 1, "Lesser Displacement"),
        ("Omniscience", 2, "Insightful Fortification +25%"),
        ("Backstabber's Gloves (level 12)", 1, "Sneak Attack Bonus +4"),
        ("Ember Sickle", 1, "Flaming"),
        ("Forgeblade", 2, "Bloodletter VII"),
        ("Legendary Planar Lariat", 1, "Chaos Absorption +16%"),
        ("Backstabber's Gloves (level 24)", 2, "Insightful Sneak Attack Bonus +1"),
        ("Lynnabel's Bug Killer (level 10)", 2, "Vermin Bane 4"),
        ("Trapsmith's Crossbow (level 15)", 0, "Poison IV"),
        ("+1 Starter Rapier", 1, "Flaming 2"),
        ("Dampened Greatclub of the Scrag", 0, "+2 Enhancement Bonus"),
        ("Blood's Bellows", 1, "+10 Enhancement Bonus"),
        ("Epic Barbette's Bracer", 0, "Strength +4"),
        ("Legendary Helm of the Warblade", 0, "Resistance +2"),
        ("Thaarak Wraps", 6, "Insightful Acid Resistance +10"),
        ("Flame Blade (level 30)", 3, "Flaming Blast 6"),
        ("First Light (level 10)", 3, "Coruscating 7"),
        ("Shadowblade (level 20)", 3, "Impactful 4"),
        ("Thorn Blade (level 25)", 3, "Poisonous 5"),
        ("Epic Duelist's Leathers (legacy) (level 20)", 0, "Upgradeable - Tier 2"),
        ("Epic Ornamented Dagger (legacy) (level 24)", 6, "Spell Lore VIII"),
        ("Epic Ancient Vulkoorim Dagger", 1, "Poison Blast 6"),
        ("Livewood Core (level 24)", 4, "Exceptional Fortification (+25%)"),
    ):
        row = rows[name]
        lines = list(row["lines"])
        lines[index] = changed
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(items[name], receipts[name], dict(row, lines=lines))


def test_item_prefix_receipts_reject_rank_changes_and_displaced_occurrences():
    from unittest import TestCase
    from src import wiki_affix_carriers as c

    hosts = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name in ("Dusk Lenses", "Legendary Drow Wizard's Greaves", "Cloak of the Forest's Blade"):
        receipt = receipts[name]
        wrong = [list(grant) for grant in receipt["affixes"]]
        wrong[0][1] = "Untyped"
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(items[name], dict(receipt, affixes=wrong), hosts[name])
    for name in ("Stygian Wrath", "Legendary Stygian Wrath"):
        row = c.ordered_numeric_hosts()[name]
        with TestCase().assertRaises(ValueError):
            c.ordered_numeric_carrier(items[name], receipts[name], dict(row, printed_choices=row["printed_choices"][::-1]))
    activated = json.loads(c.SHARD.with_name("activated_prefix_rows.json").read_text())["records"]
    for name in ("Shadowscale Docent", "Shadowscale Robe", "Shadow Dragonhide Armor"):
        for changed in ({"caster_level": 29}, {"body_ac": 10}):
            with TestCase().assertRaises(ValueError):
                c.activated_prefix_carrier(items[name], receipts[name], dict(activated[name], **changed))
    for name, pos, replacement in (
        ("Scarab of Protection", 0, "Spell Resistance +21"),
        ("Mad Angels' Manacles", 1, "Repair Lore +12%"),
        ("The Willbreaker", 2, "Bewildering 3"),
        ("Ultimatum", 2, "Improved Bashing IX"),
        ("Jidz-Tet'ka", 1, "Armor Bonus +5"),
        ("Envenomed Blade", 1, "Poison Blast 5"),
        ("Divine Artillery", 3, "Sovereign Vorpal"),
        ("Epic Divine Artillery", 1, "Deception III"),
        ("Bold Trinket", 0, "Upgradeable - Tier 3"),
        ("Bubble Belt", 1, "Feather Falling"),
        ("Small Shield of the Fallen Age", 1, "Shield Bashing +23%"),
        ("Madness of the Demon Lords", 2, "Bleeding 4"),
        ("Bottled Rainstorm", 1, "Quality Power of the Frozen Storm +74"),
    ):
        from src.wiki_literal_grants import resolve_raw
        item = resolve_raw(items[name])
        row = hosts[name]
        lines = row["lines"].copy()
        lines[pos] = replacement
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(item, receipts[name], dict(row, lines=lines))
        coords = [entry.copy() for entry in row["coordinates"]]
        coords[-1][2] += 1
        with TestCase().assertRaises(ValueError):
            c.passive_item_carrier(item, receipts[name], dict(row, coordinates=coords))


def test_supplemental_item_occurrences_pin_prefix_order_identity_and_residual():
    from unittest import TestCase
    from src import wiki_affix_carriers as carriers
    records = json.loads(carriers.SHARD.with_name("item_occurrence_prefixes.json").read_text())["records"]
    receipts = json.loads(carriers.SHARD.read_text())["records"]
    from src.wiki_literal_grants import resolve_raw
    raw = [resolve_raw(item) for item in json.loads(Path(planner_items.RAW_PATH).read_text())]
    owners = [item for item in raw if "occurrence_source" in item]
    # First Course Finder has two matching ordinal hosts at each tier.
    from collections import Counter
    owner_counts = Counter(item["name"] for item in owners)
    assert len(owners) == 230 and len(records) == 228
    assert owner_counts.keys() == records.keys()
    assert {n: c for n, c in owner_counts.items() if c > 1} == {
        "First Course Finder": 2, "Legendary First Course Finder": 2,
    }
    assert sum(len(row["positions"]) for row in records.values()) == 357
    from src import wiki_armor_effects
    meta = HM.load()["records"]
    for item in owners:
        name = item["name"]
        if "armor_effect_source" in item:
            item = dict(item, affixes=wiki_armor_effects.restore(
                item, wiki_armor_effects.armor_effect_hosts()[name], meta[name]))
        row = records[name]
        receipt = receipts[name]
        item = _before_absorption_occurrences(item, receipt)
        restored = carriers.restore_item_occurrences(item, receipt, row)
        printed, typed, residual = row["positions"][0]
        for changed in (dict(row, revision=0), dict(row, prefix=row["prefix"][1:]),
                        dict(row, positions=[[printed + 1, typed, residual], *row["positions"][1:]])):
            with TestCase().assertRaises(ValueError):
                carriers.restore_item_occurrences(item, receipt, changed)
        for changed in (dict(item, url="/page/Item:Other"), dict(item, occurrence_source=""),
                        dict(item, affixes=[*item["affixes"], restored[residual]])):
            with TestCase().assertRaises(ValueError):
                carriers.restore_item_occurrences(changed, receipt, row)


def test_quiver_qualifying_attack_uses_exact_receipt_before_damage_correction():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    item = json.loads(Path(planner_items.RAW_PATH).read_text())[2173]
    name = "Epic Quiver of Alacrity"
    assert item["name"] == name and item["affixes"] == []
    row = effects.armor_effect_hosts()[name]
    meta = HM.load()["records"][name]
    assert row["revision"] == meta["revid"] == 717902
    assert row["positions"] == [[0, 0], [2, 1], [3, 2]]
    assert effects.restore(item, row, meta) == [
        dict(name="Concentration", type="Penalty", value="-50"),
        dict(name="Stealth Strike", type="Bool", value=1),
        dict(name="Deception", type="Insight", value="4"),
    ]
    label = "Insightful Sneak Attack Bonus +4"
    tooltip = row["tooltips"][label]
    for changed, tail in [
        (dict(row, positions=[[0, 0], [2, 1], [4, 2]]), []),
        (dict(row, revision=742552), []),
        (row, [dict(name="Deception", type="Insight", value="4")]),
        *((dict(row, tooltips={**row["tooltips"], label: tooltip.replace(old, new)}), [])
          for old, new in (("+4", "+5"), ("+6", "+4"), ("qualifying sneak attack", "attack"))),
    ]:
        signed = dict(item, affixes=tail, armor_effect_source=effects.signature(changed, tail, None))
        with TestCase().assertRaises(ValueError):
            effects.restore(signed, changed, dict(meta, revid=changed["revision"]))


def test_reviewed_armor_effects_pin_host_revision_prefix_and_residual():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    from src.wiki_literal_grants import resolve_raw
    raw = [resolve_raw(item) for item in json.loads(Path(planner_items.RAW_PATH).read_text())]
    owners = {r["name"]: r for r in raw if "armor_effect_source" in r}
    records = effects.armor_effect_hosts()
    assert len(records) == 753 and owners.keys() == records.keys()
    meta = HM.load()["records"]
    count = 0
    for name, row in records.items():
        item = dict(owners[name], **{k: row[k] for k in ("ml", "type", "url", "slot")})
        restored = effects.restore(item, row, meta[name])
        count += len(restored) - len(item["affixes"])
        for changed in (dict(row, prefix=row["prefix"][1:] if row["prefix"] else ["Unexpected field"]),
                        dict(row, positions=[] if row["positions"] else [[0, 0]]),
                        dict(row, revision=row["revision"] + 1)):
            with TestCase().assertRaises(ValueError):
                effects.restore(item, changed, meta[name])
        with TestCase().assertRaises(ValueError):
            effects.restore(dict(item, name="Other"), row, meta[name])
        with TestCase().assertRaises(ValueError):
            effects.restore(dict(item, affixes=[*restored]), row, meta[name])
    # Build .4 had 2,178 residual placements and 342 restored by this source.
    # Each transfer between them must preserve their combined census.
    from src import wiki_affix_carriers as carriers
    bane = {"name": "Vermin Bane", "type": "Bool", "value": 1}
    restored_banes = 0
    for ml, revision in ((5, 667648), (10, 667654), (15, 667663), (20, 667669), (25, 667675), (30, 667687)):
        dagger = next(item for item in raw if item["name"] == f"Lynnabel's Bug Killer (level {ml})")
        rev, grants = carriers.carrier_affixes(dagger)
        assert rev == revision and dagger["affixes"] == []
        assert grants[1:5] == [bane] * 4 and grants.count(bane) == 4
        restored_banes += grants.count(bane)
    # The Conduit supplement is a separate source, but its placements
    # still belong to this historical residual-plus-restored census.
    restored_conduits = 0
    for name, revision, feats in (
        ("Conduit of the Arcane", 629109, ["Maximize"]),
        ("Legendary Conduit of the Arcane", 631976, ["Maximize", "Empower", "Intensify"]),
    ):
        trinket = next(item for item in raw if item["name"] == name)
        rev, grants = carriers.carrier_affixes(trinket)
        assert rev == revision and trinket["affixes"] == []
        assert [grant["name"] for grant in grants] == [
            "Wizardry", *["Efficient Metamagic - " + feat for feat in feats]]
        restored_conduits += len(grants) - 1  # Existing Wizardry was never a residual.
    assert restored_conduits == 4
    followon = 0
    for index, expect in ((1602, ("Enlarge", "1")), (4092, ("Enlarge", "2")),
                          (5611, ("Quicken", "1")), (4699, ("Quicken", "2"))):
        item = raw[index]
        assert not item["affixes"]
        _, restored = carriers.carrier_affixes(item)
        assert restored[-1] == dict(name="Efficient Metamagic - " + expect[0], type="Enhancement", value=expect[1])
        followon += 1
    restored_visor_spot = 0
    for raw_index, spot in ((1571, "10"), (1572, "13"), (1573, "15"), (1574, "17"), (1575, "20"), (1576, "20")):
        item = raw[raw_index]
        _, restored = carriers.carrier_affixes(item)
        expected = dict(name="Spot",type="Competence",value=spot)
        assert restored == item["affixes"] + [expected] and restored.count(expected) == 1
        restored_visor_spot += 1
    sourced_prototypes = 0
    for index, expected_revision in ((4876, 690527), (4877, 690529), (4878, 690530), (4879, 690531), (4880, 690532), (4881, 690533), (4882, 690534), (6354, 690547), (6355, 690548), (6356, 690549), (6357, 690550), (6358, 690551), (6359, 690552), (6360, 690553)):
        revision, rebuilt = carriers.carrier_affixes(raw[index])
        assert revision == expected_revision and not raw[index]["affixes"]
        assert rebuilt[3] == dict(name="Efficient Metamagic - Empower", type="Enhancement", value="2")
        sourced_prototypes += 1
    assert sourced_prototypes == 14
    independently_restored_empower = 0
    for i in (408, 612, 687, 2208, 2858, 3707, 4372, 4932, 4949, 6543, 6585):
        _, restored = carriers.carrier_affixes(raw[i])
        assert sum(a["name"] == "Efficient Metamagic - Empower" for a in restored) == 1
        independently_restored_empower += 1
    independently_restored_empower_healing = 0
    for i in (537, 642, 1279, 1822, 3124, 3606, 3963, 4500, 4692, 5546):
        _, restored = carriers.carrier_affixes(raw[i])
        assert sum(a["name"] == "Efficient Metamagic - Empower Healing" for a in restored) == 1
        independently_restored_empower_healing += 1
    independently_restored_maximize = 0
    for i, pos, rank in ((527, 1, "1"), (3650, 1, "2"), (3194, 3, "1"), (4541, 3, "2"),
                         (2205, 3, "2"), (4945, 3, "2"), (6571, 3, "1"), (5679, 0, "2"),
                         (2151, 4, "2"), (2152, 4, "2")):
        item = raw[i]
        _, restored = carriers.carrier_affixes(item)
        grant = dict(name="Efficient Metamagic - Maximize", type="Enhancement", value=rank)
        assert restored[pos] == grant and restored.count(grant) == 1
        assert all(a["name"] != grant["name"] for a in item["affixes"])
        independently_restored_maximize += 1
    independently_restored_followon = _assert_fixed_followon_placements(include_armor=False)
    assert independently_restored_followon == 16
    third_followon = {
        "Cooking By the Book": (793, 1067, 2499, 2592, 2593, 2736, 2755, 3153, 7438),
        "Legendary Cooking By the Book": (3766, 3892, 4213, 4268, 4269, 4333, 4345, 4515, 5229),
        "Rune Arm Charge Rate": (1711, 4171, 4976, 4977, 6682, 6683),
        "Resistance": (1270, 1271, 1272),
        "Proof Against Poison": (1592, 4089),
        "Ranged Power": (1260,),
    }
    independent_third_count = 0
    for stat, indices in third_followon.items():
        for index in indices:
            item = raw[index]
            assert not any(a["name"] == stat for a in item["affixes"])
            assert sum(a["name"] == stat for a in carriers.carrier_affixes(item)[1]) == 1
            independent_third_count += 1
    assert independent_third_count == 30
    # These 31 occurrence-owned rows are not in the armor-source subtotal.
    fourth_count = 0
    for i, stat, amount in (
        (984, "False Life (%)", "15"),
        (3862, "False Life (%)", "15"),
        (1623, "False Life (%)", "5"),
        (1646, "False Life (%)", "15"),
        (4125, "False Life (%)", "15"),
        (1670, "False Life (%)", "10"),
        (4149, "False Life (%)", "10"),
        (1674, "False Life (%)", "20"),
        (4153, "False Life (%)", "20"),
        (691, "False Life (%)", "5"),
        (3709, "False Life (%)", "5"),
        (3492, "False Life (%)", "15"),
        (4642, "False Life (%)", "15"),
        (2561, "False Life (%)", "20"),
        (4259, "False Life (%)", "20"),
        (692, "False Life (%)", "5"),
        (3710, "False Life (%)", "5"),
        (3493, "False Life (%)", "15"),
        (4643, "False Life (%)", "15"),
        (5152, "False Life (%)", "10"),
        (5332, "False Life (%)", "20"),
        (314, "False Life (%)", "15"),
        (4516, "False Life (%)", "15"),
        (855, "False Life (%)", "10"),
        (3831, "False Life (%)", "10"),
        (6636, "Shadow Striker", 1),
        (1496, "Shadow Striker", 1),
        (3168, "Shadow Striker", 1),
        (5478, "Shadow Striker", 1),
        (5732, "Shadow Striker", 1),
        (6131, "Shadow Striker", 1),
    ):
        item = raw[i]
        assert not any(a["name"] == stat and a["value"] == amount for a in item["affixes"])
        assert sum(a["name"] == stat and a["value"] == amount for a in carriers.carrier_affixes(item)[1]) == 1
        fourth_count += 1
    assert fourth_count == 31
    fifth_count = 0
    for i, stat, amount in (
        (1111, "Armor Class", "3"),
        (1112, "Armor Class", "4"),
        (1113, "Armor Class", "4"),
        (1114, "Armor Class", "5"),
        (1115, "Armor Class", "6"),
        (5666, "Remove Exhaustion clicky", 1),
        (5305, "Armor Class", "5"),
        (1110, "Armor Class", "3"),
        (5667, "Remove Exhaustion clicky", 1),
        (5668, "Remove Exhaustion clicky", 1),
        (5669, "Remove Exhaustion clicky", 1),
        (5670, "Remove Exhaustion clicky", 1),
        (5671, "Remove Exhaustion clicky", 1),
        (1839, "Undying", "195"),
        (528, "Undying", "65"),
        (3651, "Undying", "285"),
        (1264, "Undying", "285"),
        (1594, "Undying", "80"),
        (4090, "Undying", "300"),
        (3189, "Undying", "90"),
        (4537, "Undying", "270"),
        (517, "Undying", "50"),
        (2938, "Seeker", "3"),
        (4396, "Seeker", "5"),
        (1453, "Armor Class", "3"),
        (4044, "Armor Class", "5"),
        (691, "Armor Class", "7"),
        (3709, "Armor Class", "14"),
        (7185, "Seeker", "3"),
        (5167, "Seeker", "5"),
    ):
        item = raw[i]
        assert not any(a["name"] == stat and a["value"] == amount for a in item["affixes"])
        assert sum(a["name"] == stat and a["value"] == amount for a in carriers.carrier_affixes(item)[1]) == 1
        fifth_count += 1
    assert fifth_count == 30
    # The four occurrence-owned placements are outside the armor subtotal.
    # Goristro Vitality is inside that subtotal, and the three literal proofs
    # were already restored in raw by resolve_raw above.
    sixth_count = 0
    for i, name, revision, position, grant in (
        (1870, "Epic Buckler of the Demonic Soldier", 629887, 4,
         dict(name="Melee Power", type="Enhancement", value="6")),
        (2259, "Epic Shield of the Demonic Soldier", 630410, 4,
         dict(name="Melee Power", type="Enhancement", value="6")),
        # #1365 restores historical intake before the direct Insight overlay.
        (5506, "Lion's Mane", 633261, 0,
         dict(name="False Life", type="Enhancement", value="10")),
        (2110, "Epic Lion's Mane", 630208, 0,
         dict(name="False Life", type="Insight", value="20")),
    ):
        item = raw[i]
        rev, restored = carriers.carrier_affixes(item)
        assert item["name"] == name and rev == revision and grant not in item["affixes"]
        assert restored[position] == grant and restored.count(grant) == 1
        sixth_count += 1
    assert sixth_count == 4
    # #1435 counts each original rank once. Poison Lore is a derived component.
    restored_void_ranks = 0
    for index, name, revision, position, rank in (
        (6150, "Pale Rod", 633869, 3, "6"),
        (7121, "Skull Fetish Mask", 718598, 1, "3"),
    ):
        item = raw[index]
        rev, restored = carriers.carrier_affixes(item)
        assert item["name"] == name and rev == revision and not item["affixes"]
        grant = dict(name="Negative Lore", type="Equipment", value=rank)
        assert restored[position] == grant and restored.count(grant) == 1
        restored_void_ranks += 1
    assert restored_void_ranks == 2
    restored_absorption = 0
    for index, revision, position in (
        (2163, 630272, 4), (4859, 632696, 4), (3377, 650022, 2), (3378, 650017, 2),
        (7792, 635447, 2), (5687, 700356, 1), (1577, 715859, 1), (4085, 715860, 1), (1179, 681172, 2),
    ):
        item = raw[index]
        rev, restored = carriers.carrier_affixes(item)
        assert rev == revision and not item["affixes"]
        grant = dict(name="Spell Absorption clicky", type="Bool", value=1)
        assert restored[position] == grant and restored.count(grant) == 1
        restored_absorption += 1
    assert restored_absorption == 9
    reign = raw[1356]
    rev, restored = carriers.carrier_affixes(reign)
    assert reign["name"] == "Demogorgon's Reign" and rev == 703543 and not reign["affixes"]
    curse = dict(name="Curse Absorption clicky", type="Bool", value=1)
    assert restored[1] == curse and restored.count(curse) == 1
    restored_absorption += 1
    # Five Nether Grasps tails are already in resolve_raw above. ML16 enters
    # through the armor receipt. Seeker Tap enters through armor too. Count the other seven here.
    restored_acd = 0
    for index, position, value in ((1705, 3, "15"), (4168, 3, "15"), (2035, 0, "10"),
                                   (171, 4, "10"), (1815, 4, "10"), (6825, 3, "10"),
                                   (5938, 4, "15")):
        item = raw[index]
        assert item["affixes"] == []
        _, restored = carriers.carrier_affixes(item)
        grant = dict(name="Arcane Casting Dexterity", type="Untyped", value=value)
        assert restored[position] == grant and restored.count(grant) == 1
        restored_acd += 1
    assert restored_acd == 7
    # #1338 restores one historical attack per host. Derived damage is
    # deliberately absent from the original ordered grant denominator.
    restored_whisperchain = 0
    for index, level, hit in ((8138, 16, 1), (8139, 17, 1), (8140, 18, 2),
                              (8141, 23, 3), (8142, 24, 4), (8143, 25, 5)):
        item = raw[index]
        assert item["name"] == f"Whisperchain (level {level})"
        assert [a["name"] for a in item["affixes"]] == ["False Life"]
        _, restored = carriers.carrier_affixes(item)
        grant = dict(name="Deception", type="Insight", value=str(hit))
        assert restored[3:] == [*item["affixes"], grant] and restored.count(grant) == 1
        restored_whisperchain += 1
    assert restored_whisperchain == 6
    assert (sum(len(item["affixes"]) for item in raw) + count + restored_banes + restored_conduits
            + followon + restored_visor_spot + sourced_prototypes + independently_restored_empower
            + independently_restored_empower_healing + independently_restored_maximize + independently_restored_followon
            + independent_third_count + fourth_count + fifth_count + sixth_count + restored_void_ranks
            + restored_absorption + restored_acd + restored_whisperchain) == 2178 + 342
    # Guile adds the qualified intake field. #1043 still supplies Bluff.
    assert count == 1273  # Includes Seeker Tap’s independently sourced ACD.
    for name, spell, ml, revision in (
        ("Epic Sapphire Studded Buckles", "Shield", 21, 630371),
        ("Epic Shimmering Pendant", "Suggestion", 20, 630413),
        ("Epic Silver Flame Bracers", "Restoration", 23, 630425),
        ("Epic Token of the Proven", "Feather Fall", 28, 630560),
    ):
        receipt = records[name]
        assert (receipt["ml"], receipt["revision"], receipt["positions"]) == (ml, revision, [[0, 0]])
        assert receipt["prefix"][0] == f"{spell} — 3 Charges"
        assert receipt["charges"] == 3 and receipt["clicky_category"] == f"{spell} clicky items"
        assert "caster_level" not in receipt and "recharge_per_day" not in receipt
        assert effects.restore(owners[name], receipt, meta[name]) == [
            dict(name=f"{spell} clicky", type="Bool", value=1),
        ]
        for changed in (dict(receipt, caster_level=1), dict(receipt, recharge_per_day=3),
                        dict(receipt, clicky_category="Other clicky items")):
            with TestCase().assertRaises(ValueError):
                effects.restore(owners[name], changed, meta[name])
    for name, spell, ml, revision, position, charges, recharge in (
        ("Epic Stinkpelt's Hide", "Cloudkill", 20, 630478, 1, 2, None),
        ("Epic Wolf Whistle", "Summon Epic Thaarak Hound", 20, 630596, 0, 1, None),
        ("Epic Wooden Prayer Beads", "Protection from Elements, Mass", 23, 630597, 0, 3, 3),
        ("Eyes of Charming", "Charm Person", 5, 630696, 0, 3, None),
        ("Flamedagger", "Burning Hands", 4, 671107, 2, 3, 1),
    ):
        receipt = records[name]
        label = f"{spell} — {charges} Charges"
        if recharge is not None:
            label += f" (Recharged/Day:{recharge})"
        assert (receipt["ml"], receipt["revision"], receipt["positions"]) == (ml, revision, [[position, 0]])
        assert receipt["prefix"][position] == label
        assert receipt["charges"] == charges and receipt["clicky_category"] == f"{spell} clicky items"
        assert (receipt.get("recharge_per_day"), "recharge_per_day" in receipt) == (recharge, recharge is not None)
        assert "caster_level" not in receipt
        remainder = [dict(name="Curse of Repulsiveness", type="Bool", value=1)] if name == "Epic Stinkpelt's Hide" else []
        assert owners[name]["affixes"] == remainder
        assert effects.restore(owners[name], receipt, meta[name]) == [
            dict(name=f"{spell} clicky", type="Bool", value=1), *remainder,
        ]
        for changed in (dict(receipt, caster_level=1), dict(receipt, charges=charges + 1),
                        dict(receipt, recharge_per_day=0), dict(receipt, clicky_category="Other clicky items")):
            with TestCase().assertRaises(ValueError):
                effects.restore(owners[name], changed, meta[name])
    for name, spell, ml, revision, position, charges in (
        ("Hammer of Life", "Restoration", 10, 631351, 5, 1),
        ("Hellfire Crossbow", "Scorching Ray", 4, 668705, 4, 3),
        ("Helm of Frost", "Frost Lance", 5, 631413, 0, 3),
        ("Illusionist's Garb", "Hypnotic Pattern", 4, 708627, 1, 5),
    ):
        receipt = records[name]
        assert (receipt["ml"], receipt["revision"], receipt["positions"]) == (ml, revision, [[position, 0]])
        assert receipt["prefix"][position] == f"{spell} — {charges} Charges"
        assert receipt["charges"] == charges and receipt["clicky_category"] == f"{spell} clicky items"
        assert "caster_level" not in receipt and "recharge_per_day" not in receipt
        assert effects.restore(owners[name], receipt, meta[name]) == [
            dict(name=f"{spell} clicky", type="Bool", value=1),
        ]
        for changed in (dict(receipt, caster_level=1), dict(receipt, charges=charges + 1),
                        dict(receipt, recharge_per_day=charges),
                        dict(receipt, clicky_category="Other clicky items")):
            with TestCase().assertRaises(ValueError):
                effects.restore(owners[name], changed, meta[name])
    for name, spell, ml, revision, charges in (
        ("Legendary Diabolist's Robe", "Summon Monster IX", 30, 689635, 5),
        ("Legendary Dragon's Eye", "Greater Efficacy", 30, 632130, 5),
        ("Legendary Helm of Frost", "Polar Ray", 30, 720060, 5),
        ("Legendary Illusionist's Garb", "Prismatic Spray", 30, 689636, 5),
        ("Jungle Cloak", "Regrowth", 9, 687219, 1),
        ("Legendary Big Top", "Otto's Irresistible Dance", 30, 631822, 3),
        ("Legendary Darkstorm Helm", "Call Lightning Storm", 30, 632031, 3),
        ("Legendary Diabolist's Docent", "Summon Monster IX", 30, 689655, 3),
    ):
        receipt = records[name]
        assert (receipt["ml"], receipt["revision"], receipt["positions"]) == (ml, revision, [[0, 0]])
        assert receipt["prefix"][0] == f"{spell} — {charges} Charges (Recharged/Day:{charges})"
        assert receipt["charges"] == charges and receipt["recharge_per_day"] == charges
        assert receipt["clicky_category"] == f"{spell} clicky items" and "caster_level" not in receipt
        assert effects.restore(owners[name], receipt, meta[name]) == [
            dict(name=f"{spell} clicky", type="Bool", value=1),
        ]
        for changed in (dict(receipt, caster_level=1), dict(receipt, charges=0),
                        dict(receipt, recharge_per_day=0),
                        dict(receipt, clicky_category="Other clicky items")):
            with TestCase().assertRaises(ValueError):
                effects.restore(owners[name], changed, meta[name])
    for level, revision in ((20, 718922), (24, 718927), (28, 716980)):
        name = f"Epic Ornamented Dagger (level {level})"
        receipt = records[name]
        assert (receipt["ml"], receipt["revision"], receipt["positions"]) == (level, revision, [[5, 0]])
        assert receipt["prefix"][5] == "Lesser Maximize — 3 Charges"
        assert tuple(receipt[key] for key in ("caster_level", "charges", "recharge_per_day")) == (12, 3, 3)
        assert effects.restore(owners[name], receipt, meta[name]) == [
            dict(name="Lesser Maximize clicky", type="Bool", value=1),
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(receipt, caster_level=13), meta[name])
    name = "Epic Pillar of Light"
    receipt = records[name]
    assert receipt["positions"] == [[6, 0], [8, 1]]
    assert receipt["prefix"][7:9] == ["Orange Augment Slot", "Searing Light — 3 Charges (Recharged/Day:3)"]
    assert tuple(receipt[key] for key in ("caster_level", "charges", "recharge_per_day")) == (5, 3, 3)
    assert effects.restore(owners[name], receipt, meta[name]) == [
        dict(name="Turn Undead", type="Enhancement", value="11"),
        dict(name="Searing Light clicky", type="Bool", value=1),
    ]
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(receipt, recharge_per_day=1), meta[name])
    for label in ("Improved False Life", "Negative Energy Absorption +20%", "DR 5/Good or Lawful"):
        with TestCase().assertRaises(ValueError):
            effects.printed_grants(label)

def test_wizardry_presence_and_rank_occurrences_keep_distinct_units():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    records = c.item_occurrence_hosts()
    receipts = json.loads(c.SHARD.read_text())["records"]
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    flags = ranks = 0
    for name, row in records.items():
        if "wizardry_template_revision" in row:
            assert row["wizardry_template_revision"] == 700755
            labels = {"Magi", "Archmagi"}
            flags += 1
        elif "wizardry_revision" in row:
            assert row["wizardry_revision"] == 617801
            labels = {"Wizardry X"}
            ranks += 1
        else:
            continue
        (printed, typed, residual), = [pos for pos in row["positions"] if row["prefix"][pos[0]] in labels]
        label = row["prefix"][printed]
        receipt = receipts[name]
        expected = ["Wizardry", "Enhancement", 10] if label == "Wizardry X" else [label, "Bool", 1]
        assert receipt["affixes"][typed] == expected
        changed = list(receipt["affixes"])
        changed[typed] = ["Wizardry", "Enhancement", 250 if label == "Wizardry X" else 200]
        with TestCase().assertRaises(ValueError):
            c.restore_item_occurrences(raw[name], dict(receipt, affixes=changed), row)
    assert (flags, ranks) == (8, 2)


def test_four_heavy_armor_occurrences_match_individual_and_typed_receipts():
    from src import wiki_affix_carriers as c

    def records(filename):
        return json.loads(c.SHARD.with_name(filename).read_text())["records"]

    typed = records(c.SHARD.name)
    occurrences = c.item_occurrence_hosts()
    activated = records("activated_prefix_rows.json")
    numeric = records("ordered_numeric_category_rows.json")
    for name, revision, body_ac, printed, typed_pos, residual, label, grant in (
        ("Gorgon Armor", 708380, 17, 1, 0, 1, "+5 Enhancement Bonus", ["Enhancement Bonus (Armor)", "Enhancement", 5]),
        ("Legendary Gorgon Armor", 708430, 40, 1, 0, 1, "+15 Enhancement Bonus", ["Enhancement Bonus (Armor)", "Enhancement", 15]),
        ("Scales of Demogorgon", 699161, 25, 4, 3, 0, "Natural Armor +6", ["Armor Class", "Natural", 6]),
        ("Legendary Scales of Demogorgon", 699722, 58, 4, 3, 0, "Natural Armor +15", ["Armor Class", "Natural", 15]),
    ):
        row = occurrences[name]
        source = activated[name] if name in activated else numeric[name]
        assert row["revision"] == typed[name]["revid"] == source["item_revision"] == revision
        assert all(row[k] == source[k] for k in ("name", "url", "ml", "slot", "type"))
        assert row["armor_bonus"] == body_ac
        assert row["positions"] == [[printed, typed_pos, residual]]
        assert row["prefix"] == source["lines"][:printed + 1]
        assert row["prefix"][printed] == label and typed[name]["affixes"][typed_pos] == grant


def test_insight_receipts_restore_exact_intake_and_preserve_scope():
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    records = source._rows(source.RECEIPTS)
    metadata = HM.load()["records"]
    archive = json.loads((source.SHARD / "affix_type_corrections.json").read_bytes())
    evidence = archive["_retired_2026_10_19_own_item_harvest"]["entries"]
    scope = json.loads((source.SHARD / "elemental_resistance.json").read_bytes())["harvested"]
    hosts = (
        (42, "Adamantine Cloak of the Wolf", 628152, 0, 0, 0, 5),
        (5793, "Mithral Cloak of the Wolf", 633509, 0, 0, 0, 4),
        (3346, "Iron Cloak of the Wolf", 631587, 0, 0, 0, 3),
        (318, "Barnacled Buckler", 628429, 0, 1, 2, 10),
        (3380, "Jeweled Cloak (level 24)", 650021, 0, 0, 0, 10),
        (3214, "Helm of the Warblade", 685233, 1, 1, 3, 3),
        (4546, "Legendary Helm of the Warblade", 685371, 1, 1, 3, 5),
        (7154, "Slice", 671155, 0, 2, 2, 3),
        (3243, "Horseshoe Crab Shield (level 26)", 700838, 0, 3, None, 5),
        (3381, "Jeweled Cloak (level 25)", 649321, 0, 0, None, 10),
        (1891, "Epic Chain of Conviction", 684804, 0, 3, 4, 10),
        (1939, "Epic Death's Rampart", 684797, 0, 3, 4, 10),
        (3379, "Jeweled Cloak (level 23)", 650027, 0, 0, 0, 10),
    )
    for index, name, rev, pos, typed, printed, value in hosts:
        item = raw[index]
        assert item["name"] == name
        held = []
        if index in (3214, 4546):
            held = [dict(name="Action Boost Charges", type="Enhancement", value="3")]
        assert item["affixes"] == held
        proof = records[name]
        field = proof["insight"]
        assert proof["revision"] == metadata[name]["revid"] == rev
        assert (field["raw"], field["typed_index"], field["printed_index"]) == (pos, typed, printed)
        historical, = archive[name] if index == 3379 else evidence[name]
        assert field["tooltip"] == historical["tooltip"] and historical["to"] == "Insight"
        assert historical["value"] == str(value)
        if historical["name"] == "Elemental Resistance":
            four, = [a for a in scope[name]["affixes"] if a["type"] == "Insight"]
            assert four["sonic"] is False and four["tooltip"] == field["tooltip"]
        grant = dict(name=historical["name"], type=historical["from"], value=str(value))
        restored = source.resolve_raw(item, metadata)["affixes"]
        assert restored[pos] == grant and restored.count(grant) == 1
        if index in (3379, 3380, 3381):
            absorption = dict(name="Spell Absorption clicky", type="Bool", value=1)
            assert restored[-1] == absorption and restored.count(absorption) == 1
        for key, bad in (("raw", 1 - pos), ("typed_index", typed + 1), ("printed_index", 9),
                         ("tooltip", field["tooltip"].replace("Insight", "Competence")),
                         ("tooltip", field["tooltip"].split(",")[0]), ("typed_sha256", "changed")):
            wrong = dict(proof, insight={**field, key: bad})
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(wrong)), metadata[name], wrong)
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affixes=[*held, grant]), metadata[name])
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(metadata[name], revid=rev + 1))


def test_wolf_cloaks_restore_seeker_before_independent_dodge():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    receipts = json.loads(c.SHARD.read_text())["records"]
    rows = c.item_occurrence_hosts()
    for name, revision, seeker, dodge in (("Adamantine Cloak of the Wolf", 628152, 5, 8),
                                         ("Iron Cloak of the Wolf", 631587, 3, 4)):
        row, receipt, item = rows[name], receipts[name], raw[name]
        assert row["revision"] == receipt["revid"] == revision
        assert row["prefix"] == [f"Exceptional Seeker +{seeker}", f"Dodge +{dodge}%"]
        assert row["positions"] == [[1, 1, 1]]
        assert receipt["affixes"][:2] == [["Seeker", "Insight", seeker], ["Dodge", "Enhancement", dodge]]
        from src.wiki_literal_grants import resolve_raw
        assert item["affixes"] == []
        item = resolve_raw(item)
        assert item["affixes"][0] == {"name": "Seeker", "type": "Exceptional", "value": str(seeker)}
        if name == "Adamantine Cloak of the Wolf":
            assert item["affixes"] == [item["affixes"][0]]
            revision_from_armor, affixes = c.armor_effect_affixes(item)
            assert revision_from_armor == revision
            assert affixes == [
                item["affixes"][0],
                {"name": "Accuracy", "type": "Competence", "value": "4"},
                {"name": "Diversion 20% (Insight)", "type": "Bool", "value": 1},
            ]
            item = dict(item, affixes=affixes)
        else:
            seeker_raw = item["affixes"][0]
            diversion_raw = {"name": "Diversion 20% (Insight)", "type": "Bool", "value": 1}
            assert item["affixes"] == [seeker_raw, diversion_raw]
            armor_revision, affixes = c.armor_effect_affixes(item)
            assert armor_revision == revision
            assert affixes == [seeker_raw, {"name": "Accuracy", "type": "Competence", "value": "2"}, diversion_raw]
            item = dict(item, affixes=affixes)
            for invalid in (affixes[::-1], [dict(seeker_raw, type="Insight"), *affixes[1:]]):
                with TestCase().assertRaises(ValueError):
                    c.restore_item_occurrences(dict(item, affixes=invalid), receipt, row)
        restored = c.restore_item_occurrences(item, receipt, row)
        dodge_grant = {"name": "Dodge", "type": "Enhancement", "value": str(dodge)}
        assert restored == [item["affixes"][0], dodge_grant, *item["affixes"][1:]]
        with TestCase().assertRaises(ValueError):
            c.restore_item_occurrences(item, receipt, dict(row, positions=[[0, 0, 0], [1, 1, 1]]))


def test_guile_restores_qualified_field_before_the_existing_bluff_correction():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[2061]
    name = "Epic Golden Guile"
    assert item["name"] == name and item["affixes"] == []
    meta = HM.load()["records"][name]
    row = effects.armor_effect_hosts()[name]
    assert row["revision"] == meta["revid"] == 630146
    label = "Improved Deception +17"
    assert row["prefix"][3] == label
    direct = dict(
        source_revision_url="https://ddowiki.com/index.php?title=Item:Epic_Golden_Guile&oldid=630146",
        printed_index=3, printed=label,
        tooltip=("Improved Deception: This item makes your weapons hard to focus upon and thus provides "
                 "a +17 enhancement bonus to Bluff checks. In addition, while using this item your weapons "
                 "have a chance to envelop the target in darkness, making them vulnerable to sneak attacks "
                 "for a short time."),
        adjacent_bug=" (Bug: Provides +5 to bluff, not +17)",
    )
    assert row.get("improved_deception_receipt") == direct
    for key, bad in (("source_revision_url", direct["source_revision_url"] + "0"),
                     ("printed_index", 2), ("printed", "Improved Deception +5"),
                     ("tooltip", row["tooltips"][label]),
                     ("tooltip", direct["tooltip"].replace("a chance", "a 10% chance")),
                     ("adjacent_bug", ""), ("adjacent_bug", direct["adjacent_bug"].lstrip()),
                     ("adjacent_bug", direct["adjacent_bug"].replace("+5", "+17"))):
        changed = dict(row, improved_deception_receipt={**direct, key: bad})
        signed = dict(item, armor_effect_source=effects.signature(changed, [], None))
        with TestCase().assertRaisesRegex(ValueError, "changed qualified bonus"):
            effects.restore(signed, changed, meta)
    grants = effects.restore(item, row, meta)
    assert grants[3] == dict(name="Improved Deception +17 (Bug: Provides +5 to bluff, not", value="17")
    assert [a for a in grants if a["name"] == "Bluff"] == [dict(name="Bluff", type="Competence", value="17")]
    for changed in (dict(row, positions=row["positions"][:3] + [[4, 3]]),
                    dict(row, tooltips={**row["tooltips"], label: "Printed +17 Enhancement Bluff."}),
                    dict(row, prefix=[*row["prefix"][:3], "Improved Deception +5", *row["prefix"][4:]])):
        signed = dict(item, armor_effect_source=effects.signature(changed, [], None))
        with TestCase().assertRaises(ValueError):
            effects.restore(signed, changed, meta)


def test_elemental_resistance_occurrences_keep_four_element_insight_separate():
    from src.wiki_literal_grants import resolve_raw
    from src import wiki_affix_carriers as c
    scope = json.loads(c.SHARD.with_name("elemental_resistance.json").read_text())["harvested"]
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    rows = c.item_occurrence_hosts()
    for name, revision in (("Epic Chain of Conviction", 684804), ("Epic Death's Rampart", 684797)):
        row = rows[name]
        assert row["positions"] == [[3, 2, 0]] and row["revision"] == revision
        assert row["prefix"][3] == "Elemental Resistance +30"
        assert raw[name]["affixes"] == []
        assert resolve_raw(raw[name])["affixes"] == [dict(name="Elemental Resistance", type="Competence", value="10")]
        enhancement, insight = scope[name]["affixes"]
        assert (enhancement["type"], enhancement["value"], enhancement["sonic"]) == ("Enhancement", 30, True)
        assert (insight["type"], insight["value"], insight["sonic"]) == ("Insight", 10, False)


def test_docent_and_platemail_effects_keep_scoped_tooltips_and_printed_order():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    hosts = effects.armor_effect_hosts()
    items = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    expected = {
        "Docent of the Celestial Avenger": [[7, 0]],
        "Docent of the Celestial Sage": [[7, 0]],
        "Platemail of the Celestial Avenger": [[6, 0]],
        "Platemail of the Celestial Sage": [[7, 0]],
        "Docent of the Claw": [[2, 0], [3, 1]],
        "Epic Blademark's Docent": [[1, 0], [5, 1]],
        "Legendary Blademark's Docent": [[5, 0]],
    }
    for name, positions in expected.items():
        row = hosts[name]
        assert row["positions"] == positions
        for printed, _ in positions:
            label = row["prefix"][printed]
            altered = dict(row["tooltips"], **{label: "untyped"})
            with TestCase().assertRaises(ValueError):
                effects.restore(items[name], dict(row, tooltips=altered), meta[name])
    for unsupported in ("Construct Fortification (25%)", "Exceptional Fortification (10%)",
                        "DR 15/Unknown", "Deathblock X"):
        with TestCase().assertRaises(ValueError):
            effects.printed_grants(unsupported)


def test_reviewed_dr_scopes_reject_swapped_bypass_and_magnitude():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    records = effects.armor_effect_hosts()
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, bypass, value in (("Epic Infested Armor", "Good", "15"),
                                ("Epic Templar's Docent", "Evil", "15"),
                                ("Epic Stonemeld Plate Armor", "-", "15")):
        row = records[name]
        label = f"DR {value}/{bypass}"
        assert effects.restore(raw[name], row, meta[name]) == [
            {"name": "DR", "type": bypass, "value": value}]
        for wrong in ("DR 50/Evil", "DR 15/Epic"):
            changed = dict(row, prefix=[*row["prefix"][:-1], wrong])
            with TestCase().assertRaises(ValueError):
                effects.restore(raw[name], changed, meta[name])
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={label: "Reduces damage."}), meta[name])


def test_cavalry_dr_receipts_reject_legacy_and_swapped_bypass():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    hosts = effects.armor_effect_hosts()
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, row in hosts.items():
        if "Cavalry Plate (level " not in name:
            continue
        assert row["positions"] == [[3, 0]]
        label = row["prefix"][3]
        assert label.endswith("/Chaotic")
        assert "except from Chaotic attacks" in row["tooltips"][label]
        for changed in (dict(row, name=name.replace("(level", "(legacy) (level")),
                        dict(row, positions=[[2, 0]]),
                        dict(row, tooltips={label: row["tooltips"][label].replace("Chaotic", "Lawful")})):
            with TestCase().assertRaises(ValueError):
                effects.restore(raw[name], changed, meta[name])


def test_livewood_core_rough_hide_has_its_own_natural_armor_type_and_position():
    from src import wiki_armor_effects as effects
    for ml, position, amount in ((15, 1, 3), (16, 1, 3), (17, 1, 4),
                                 (22, 3, 4), (23, 3, 5), (24, 3, 6)):
        row = effects.armor_effect_hosts()[f"Livewood Core (level {ml})"]
        assert row["positions"] == [[position, 0]]
        label = row["prefix"][position]
        assert effects.printed_grants(label) == [("Armor Class", "Primal Natural", str(amount))]
        assert f"+{amount} Primal bonus to your natural armor" in row["tooltips"][label]


def test_construct_fortification_docents_pin_scope_race_and_printed_position():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    label = "Construct Fortification (10%)"
    for name, pos in (("Docent of Grace", 5), ("Epic Docent of Grace", 5),
                      ("Legendary Docent of Grace", 5), ("Docent of the Flames", 2),
                      ("Dragontouched Docent", 1), ("Epic Red Dragonscale Docent", 7),
                      ("Legendary Red Dragonscale Docent", 7)):
        row = rows[name]
        assert row["required_race"] == "Warforged"
        assert row["positions"] == [[pos, 0]] and row["prefix"][pos] == label
        assert effects.restore(raw[name], row, meta[name]) == [
            {"name": "Fortification", "type": "Insight", "value": "10"}]
        for changed in (dict(row, required_race="any"),
                        dict(row, tooltip_scope={label: "10% Enhancement Fortification"})):
            with TestCase().assertRaises(ValueError):
                effects.restore(raw[name], changed, meta[name])


def test_docent_quality_grants_and_literal_starter_level():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    from src.wiki_affix_carriers import _ITEM_PREFIXES
    rows = effects.armor_effect_hosts()
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name in ("Docent of Insight", "Epic Docent of Insight", "Emissary's Stone",
                 "Legendary Emissary's Stone", "+1 Starter Docent", "Initiate's Docent"):
        row = rows[name]
        label = row["prefix"][-1]
        if label == "Starter":
            assert row["printed_minimum_level"] == "None" and row["ml"] == 1
            assert effects.printed_grants(label) == [("Starter", "Bool", 1)]
            changed = dict(row, printed_minimum_level="1")
        else:
            assert effects.printed_grants(label) == [_ITEM_PREFIXES[name, row["revision"]][label]]
            changed = dict(row, tooltip_scope={label: "untyped"})
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], changed, meta[name])


def test_four_heavy_armor_dr_receipts_pin_physical_scope_and_knight_restriction():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, enhancement, amount in (("Full Plate of Giants", 5, 5), ("Platemail of Giants", 1, 5),
                                      ("Gargoyle Granite Plate", 2, 2), ("Purple Dragon Knight's Armor", 5, 3)):
        row = rows[name]
        label = f"DR {amount}/-"
        assert row["prefix"] == [f"+{enhancement} Enhancement Bonus", label]
        assert row["positions"] == [[1, 0]]
        assert effects.restore(raw[name], row, meta[name]) == [{"name": "DR", "type": "-", "value": str(amount)}]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={label: "Except from Good attacks."}), meta[name])
    assert row["required_race"] == "Purple Dragon Knight"
    with TestCase().assertRaises(ValueError):
        effects.restore(raw[name], dict(row, required_race="Any"), meta[name])


def test_activated_armor_effects_restore_only_boolean_presence():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, spell, level, charges in (
        ("Gorgon Armor", "Gorgon Breath", 10, 3),
        ("Gorgon Docent", "Gorgon Breath", 10, 3),
        ("Legendary Gorgon Armor", "Gorgon Breath", 30, 3),
        ("Legendary Gorgon Docent", "Gorgon Breath", 30, 3),
        ("Titanic Docent", "Titan Shield", 10, 1),
    ):
        row = effects.armor_effect_hosts()[name]
        label = f"{spell} — {charges} Charges"
        assert row["prefix"] == [label] and row["positions"] == [[0, 0]]
        assert row["tooltips"][label] == f"Caster level: {level}, Charges: {charges} ({charges}/day)."
        if name.endswith("Docent"):
            assert row["required_race"] == "Warforged"
        assert effects.restore(raw[name], row, meta[name]) == [
            dict(name=f"{spell} clicky", type="Bool", value=1)
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={label: "Passive"}), meta[name])
        with TestCase().assertRaises(ValueError):
            effects.printed_grants(f"{spell} — 2 Charges")


def test_cyran_guard_absorption_preserves_five_element_scope_and_single_grant():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    scopes = json.loads(effects.SHARD.with_name("elemental_absorption.json").read_text())["harvested"]
    for ml, revision, enhancement, value in ((26, 649035, 8, 18), (27, 649039, 9, 19), (28, 649040, 9, 20)):
        name = f"Cyran Guard (level {ml})"
        label = f"Elemental Absorption +{value}%"
        row = effects.armor_effect_hosts()[name]
        assert row["revision"] == revision and row["required_race"] == "Warforged"
        assert row["prefix"] == [f"+{enhancement} Enhancement Bonus", label] and row["positions"] == [[1, 0]]
        tooltip = scopes[name]["tooltip"]
        assert scopes[name]["value"] == {"sonic": True}
        assert row["tooltips"][label] == tooltip and "Electrical, and Sonic Absorption" in tooltip
        assert effects.restore(raw[name], row, meta[name]) == [
            dict(name="Elemental Absorption", type="Enhancement", value=str(value))
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={label: tooltip.replace(", and Sonic", "")}), meta[name])


def test_jewelry_activation_and_passive_grants_preserve_separate_scopes():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, spell, level, middle, target, passive in (
        ("Bloodrage Symbiont", "Rage", 5, ["Constitution -2"], "DR 5/-", ("DR", "-", "5")),
        ("Thaarak Bracelet", "Acid Breath", 10, ["Vitality +20"], "DR 3/Lawful", ("DR", "Lawful", "3")),
        ("Silver Flame Bracers", "Protection from Evil", 1, [], "Protection +2", ("Armor Class", "Deflection", "2")),
    ):
        row = effects.armor_effect_hosts()[name]
        label = f"{spell} — 3 Charges"
        assert row["prefix"] == [label, *middle, target]
        assert row["positions"] == [[0, 0], [len(middle) + 1, 1]]
        assert row["tooltips"][label] == f"Caster level: {level}, Charges: 3 (3/day)."
        assert effects.restore(raw[name], row, meta[name]) == [
            dict(name=spell + " clicky", type="Bool", value=1),
            dict(zip(("name", "type", "value"), passive)),
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, prefix=[target, *middle, label]), meta[name])
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={**row["tooltips"], target: "While active"}), meta[name])


def test_shades_hood_keeps_elemental_choice_out_of_fixed_grants():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    activation = "Shadow Walk — 1 Charges (Recharged/Day:1)"
    for ml, revision, value, elemental_choice in (
        (14, 649461, 5, 25), (15, 649469, 6, 25), (16, 649463, 6, 30),
        (25, 649466, 8, 40), (26, 649471, 9, 40), (27, 649472, 9, 45),
    ):
        name = f"Shade's Hood (level {ml})"
        row = effects.armor_effect_hosts()[name]
        save = f"Resistance +{value}"
        assert row["prefix"] == [activation, save] and row["positions"] == [[0, 0], [1, 1]]
        assert row["revision"] == revision and row["tooltips"][activation] == "Caster level: 14, Charges: 1 (1/day)."
        assert row["tooltips"][save] == f"Passive: +{value} Resistance bonus to Fortitude, Reflex, and Will Saving Throws."
        assert raw[name]["ordered_roll_source"]
        assert effects.restore(raw[name], row, meta[name]) == [
            dict(name="Shadow Walk clicky", type="Bool", value=1),
            dict(name="Resistance", type="Resistance", value=str(value)),
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, prefix=[activation, f"Acid Resistance +{elemental_choice}"]), meta[name])


def test_activated_belt_spell_power_and_wizardry_use_distinct_units():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, spell, school in (
        ("Amara's Belt", "Greater Ardor", "Healing"), ("Singed Belt", "Greater Inferno", "Fire"),
        ("Telvi's Sash", "Greater Freeze", "Cold"), ("Thamor's Belt", "Greater Erosion", "Acid"),
        ("Tokala's Belt", "Greater Ardor", "Healing"),
    ):
        row = effects.armor_effect_hosts()[name]
        activation = spell + " — 3 Charges (Recharged/Day: 3)"
        assert row["prefix"] == [activation, "Wizardry VI"] and row["positions"] == [[0, 0], [1, 1]]
        assert row["wizardry_revision"] == 617801
        assert row["tooltips"][activation] == f"When activated: +20 Alchemical {school} spell power for three minutes."
        assert effects.restore(raw[name], row, meta[name]) == [
            dict(name=spell + " clicky", type="Bool", value=1),
            dict(name="Wizardry", type="Enhancement", value="6"),
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, wizardry_revision=0), meta[name])
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, prefix=[activation, "Wizardry X"]), meta[name])


def test_brawns_spirits_curses_remain_two_distinct_passive_flags():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    activations = json.loads(effects.SHARD.with_name("activated_prefix_rows.json").read_text())["records"]
    meta = HM.load()["records"]
    for name, caster_level, charges in (
        ("Brawn's Spirits", 5, 3), ("Epic Brawn's Spirits", 15, 5), ("Legendary Brawn's Spirits", 15, 5),
    ):
        row = effects.armor_effect_hosts()[name]
        prefix = activations[name]["lines"]
        foolishness, dullness = "Curse of Foolishness", "Curse of Dullness"
        assert row["prefix"] == [*prefix, foolishness, dullness]
        assert row["positions"] == [[0, 0], [len(prefix), 1], [len(prefix) + 1, 2]]
        tips = row["tooltips"]
        assert tips[prefix[0]] == f"Caster level: {caster_level}, Charges: {charges} ({charges}/day)."
        assert "Passive -1 Penalty to Wisdom." in tips[foolishness]
        assert "Passive -1 Penalty to Intelligence." in tips[dullness]
        assert effects.restore(raw[name], row, meta[name]) == [
            dict(name=flag, type="Bool", value=1) for flag in ("Rage clicky", foolishness, dullness)
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={**tips, foolishness: tips[dullness]}), meta[name])
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, prefix=[*prefix, dullness, foolishness]), meta[name])


def test_dark_six_fingered_glove_claim_preserves_activation_and_separate_sacred_level():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, revision, uses, level in (
        ("The Dark Six-Fingered Glove", 682160, "2", "9"),
        ("Legendary The Dark Six-Fingered Glove", 682161, "3", "14"),
    ):
        row, item = effects.armor_effect_hosts()[name], raw[name]
        assert row["revision"] == revision and row["positions"] == [[0, 0], [3, 2]]
        assert row["prefix"] == ["Dark Discorporation", "Extra Smites " + uses, "Temperance of Belief", "Sacred +" + level]
        assert row["tooltips"]["Dark Discorporation"] == "Caster level: 29, Charges: 6 (6/day)."
        assert item["affixes"] == [
            dict(name="Smite Evil Charges", type="Untyped", value=uses),
        ]
        assert effects.restore(item, row, meta[name]) == [
            dict(name="Dark Discorporation clicky", type="Bool", value=1), *item["affixes"],
            dict(name="Turn Undead", type="Enhancement", value=level),
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(item, dict(row, prefix=["Extra Smites " + uses]), meta[name])
        with TestCase().assertRaises(ValueError):
            effects.restore(item, dict(row, tooltips={"Dark Discorporation": "Passive"}), meta[name])

def test_mushroom_caps_keep_deathblock_pair_and_separate_false_life():
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, revision, rank, absorption, hp in (
        ("Mushroom Cap", 700837, "II", "6", "10"),
        ("Epic Mushroom Cap", 700836, "VIII", "24", "40"),
    ):
        row = effects.armor_effect_hosts()[name]
        assert (row["revision"], row["positions"], row["prefix"][1]) == (revision, [[1, 0]], "Deathblock " + rank)
        residual = [dict(name="False Life", type="Enhancement", value=hp)]
        assert raw[name]["affixes"] == residual
        assert effects.restore(raw[name], row, HM.load()["records"][name]) == [
            dict(name="Negative Energy Absorption", type="Enhancement", value=absorption),
            dict(name="Deathblock", type="Bool", value=1), *residual,
        ]

def test_glorious_dawn_deathblock_preserves_both_components():
    from src import wiki_armor_effects as effects
    from unittest import TestCase

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for level, revision, guard, rank, absorption in [
        (14, 649350, "III", "IV", "12"), (15, 649336, "IV", "IV", "12"), (16, 649358, "V", "IV", "12"),
        (25, 649360, "VI", "VI", "18"), (26, 649341, "VII", "VI", "18"), (27, 649342, "VIII", "VI", "18"),
    ]:
        label = "Deathblock " + rank
        name = f"Glorious Dawn (level {level})"
        row = effects.armor_effect_hosts()[name]
        assert row["revision"] == revision and row["positions"] == [[0, 0]]
        assert row["prefix"][:2] == [label, "Solar Guard " + guard]
        assert raw[name]["affixes"] == []
        meta = HM.load()["records"][name]
        assert effects.restore(raw[name], row, meta) == [
            dict(name="Negative Energy Absorption", type="Enhancement", value=absorption),
            dict(name="Deathblock", type="Bool", value=1),
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={label: "Instant death immunity only"}), meta)

def test_horn_and_belt_activations_preserve_charge_scope():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, revision, spell, tip in [
        ("Doctor Lifestone's Hunting Horn", 720046, "Summon Legendary Dinosaur", "1/day."),
        ("Eerie Belt", 629711, "Greater Efficacy", "Caster level: 12. Charges: 2 (2/day)."),
        ("Rahkir's Sash", 668589, "Greater Efficacy", "Caster level: 1. Charges: 3 (3/day)."),
    ]:
        row = effects.armor_effect_hosts()[name]
        assert row["revision"] == revision and row["positions"] == [[0, 0]]
        assert row["tooltips"] == {row["prefix"][0]: tip}
        residual = [dict(name="Spell: Summon Raptor", type="Bool", value=1)] if revision == 720046 else []
        meta = HM.load()["records"][name]
        from src.wiki_literal_grants import resolve_raw
        owner = resolve_raw(raw[name], metadata={name: meta})
        assert owner["affixes"] == residual
        assert effects.restore(owner, row, meta) == [
            dict(name=spell + " clicky", type="Bool", value=1), *residual,
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(owner, dict(row, tooltips={row["prefix"][0]: "Passive"}), meta)
    with TestCase().assertRaises(ValueError):
        effects.printed_grants("Spell: Summon Raptor")

def test_belt_amulet_and_staff_restore_only_the_charged_spell():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, revision, position, spell, tooltip in [
        ("Kormor's Belt", 631689, 0, "Wild Mage Surge", "Caster level: 15. Charges: 3 (3/day)."),
        ("Amulet of the Stormreaver", 628247, 0, "Chain Lightning", "Caster level: 12. Charges: 3 (3/day)."),
        ("Stave of the Seer", 635041, 4, "True Seeing", "Caster level: 9. Charges: 1 (1/day)."),
    ]:
        row = effects.armor_effect_hosts()[name]
        assert row["revision"] == revision and row["positions"] == [[position, 0]]
        assert row["tooltips"] == {row["prefix"][position]: tooltip}
        assert raw[name]["affixes"] == []
        meta = HM.load()["records"][name]
        assert effects.restore(raw[name], row, meta) == [dict(name=spell + " clicky", type="Bool", value=1)]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, prefix=[*row["prefix"][:position], spell]), meta)

def test_ml27_belt_and_outfits_restore_deathblock_only():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, revision, position, rank, absorption in [
        ("Epic Belt of Thoughtful Rememberance", 684803, 0, "VII", "21"),
        ("Outfit of the Celestial Avenger", 633847, 7, "IX", "27"),
        ("Outfit of the Celestial Guardian", 633848, 7, "IX", "27"),
    ]:
        row = effects.armor_effect_hosts()[name]
        label = "Deathblock " + rank
        assert row["revision"] == revision and row["positions"] == [[position, 0]]
        assert row["prefix"][position] == label and raw[name]["affixes"] == []
        meta = HM.load()["records"][name]
        assert effects.restore(raw[name], row, meta) == [
            dict(name="Negative Energy Absorption", type="Enhancement", value=absorption),
            dict(name="Deathblock", type="Bool", value=1),
        ]
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], dict(row, tooltips={label: "Instant death immunity only"}), meta)


def test_three_robe_receipts_preserve_separate_body_ac():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, revision, armor in [
        ("Epic Ironweave Robe", 686723, "6"),
        ("Epic Robe of Dissonance", 630342, "6"),
        ("Legendary Robe of Dissonance", 632780, "15"),
    ]:
        item = raw[name]
        row = effects.armor_effect_hosts()[name]
        meta = HM.load()["records"][name]
        assert row["revision"] == revision and row["positions"] == [[i, i + 1] for i in range(6)]
        body = [dict(name="Armor Class", type="Armor", value=armor)]
        assert item["affixes"] == []
        if revision != 632780:
            assert row["body_armor_cells"] == ["Armor Bonus", "+6"]
            assert row["race_exclusion_cells"] == ["Race Absolutely Excluded", "Warforged"]
            for key, value in (("body_armor_cells", ["Armor Bonus", "+7"]),
                               ("race_exclusion_cells", ["Race Absolutely Excluded", "None"])):
                bad = dict(row, **{key: value})
                with TestCase().assertRaisesRegex(ValueError, "exact robe body armor"):
                    effects.restore(dict(item, armor_effect_source=effects.signature(bad, [], item["affix_carrier_source"])), bad, meta)
        restored = effects.restore(item, row, meta)
        assert restored[:1] == body and len(restored) == 7
        names = ["Greater Spark clicky"] if name == "Epic Ironweave Robe" else ["Spell Resonance", "Soundproof"]
        assert [a["name"] for a in restored if a["type"] == "Bool" and a["value"] == 1] == names
        with TestCase().assertRaises(ValueError):
            effects.restore(item, dict(row, tooltips={}), meta)
        with TestCase().assertRaises(ValueError):
            effects.printed_grants(f"+{armor} Enhancement Bonus")


def test_regalia_and_dethek_keep_rank_upgrade_and_shield_scope_separate():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    rows = effects.armor_effect_hosts()
    meta = HM.load()["records"]
    name = "Regalia of the Phoenix"
    restored = effects.restore(raw[name], rows[name], meta[name])
    assert [(a["name"], a["value"]) for a in restored] == [
        ("Greater Inferno clicky", 1), ("Evocation Focus", "1"), ("Fire Spell Power", "78"),
        ("Fire Lore", "3"), ("Feather Falling", 1), ("Suppressed Power", 1),
    ]
    name = "Dethek Runestone"
    row = rows[name]
    assert raw[name]["affixes"] == []
    assert [i for i, _ in row["positions"]] == list(range(7))
    restored = effects.restore(raw[name], row, meta[name])
    assert restored[0] == dict(name="Armor Class", type="Shield", value="23")
    assert restored[2] == dict(name="Enhancement Bonus (Armor)", type="Enhancement", value="+13")
    evidence = row["shield_enhancement_evidence"]
    assert evidence["enhancement_rule"]["url"].endswith("oldid=699462")
    assert evidence["bash_rule"]["url"].endswith("oldid=706305")
    assert evidence["item_damage"] == "5.20[1d10]+13 Bludgeon, Magic"
    assert [a for a in restored if a["name"] == "Armor Class"] == [
        dict(name="Armor Class", type="Shield", value="23"), dict(name="Armor Class", type="Natural", value="13"),
    ]
    with TestCase().assertRaises(ValueError):
        effects.restore(raw[name], dict(row, shield_enhancement_evidence={}), meta[name])
    for changed in (dict(row, infobox_shield_bonus=13), dict(row, positions=[[1, 1]]),
                    dict(row, tooltips={}), dict(row, revision=681143)):
        with TestCase().assertRaises(ValueError):
            effects.restore(raw[name], changed, meta[name])


def test_projector_worn_imbue_rank_and_fired_shot_have_distinct_coordinates():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    for name, tier, rank in [("The Astral Projector", "3", "2"), ("The Epic Astral Projector", "5", "4")]:
        row = effects.armor_effect_hosts()[name]
        grants = effects._projector_grants(row)
        assert [a["value"] for a in grants[:3]] == [tier, rank, 1]
        assert [a["name"] for a in grants] == [
            "Maximum Charge Tier", "Rune Arm Imbue: Evil Shot", "Ghost Shot",
            "Radiance", "Ghostly", "Disrupting Weapons",
        ]
        for changed in (dict(row, positions=sorted(row["positions"])), dict(row, ml=0),
                        dict(row, prefix=[*row["prefix"][:7], "Imbue Dice", *row["prefix"][8:]])):
            with TestCase().assertRaises(ValueError):
                effects._projector_grants(changed)


def test_staff_selection_and_augmentation_keep_charge_rate_and_rank_distinct():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, rev, positions in [
        ("Epic Staff of Arcane Power", 689889, [[3, 0], [4, 1], [5, 2], [6, 3], [7, 4], [9, 5]]),
        ("Legendary Staff of Arcane Power", 720050, [[0, 0], [4, 1], [5, 2], [6, 3], [7, 4], [8, 5]]),
    ]:
        row, item = effects.armor_effect_hosts()[name], raw[name]
        assert row["revision"] == rev and row["positions"] == positions
        assert not item["affixes"]
        receipt = row["metamagic_receipt"]
        assert receipt["revision"] == 741329 and receipt["rank"] == 2
        assert receipt["stated_bonus_type"] is None
        assert receipt["discount_sp"] == {"Maximize": 4, "Empower": 2, "Enlarge": 2, "Extend": 2}
        meta = HM.load()["records"][name]
        grants = effects.restore(item, row, meta)
        for printed, exported in positions:
            label = row["prefix"][printed]
            expected = (dict(name="Arcane Augmentation", type="Untyped", value="9")
                        if label == "Arcane Augmentation IX"
                        else dict(name=label.removesuffix(" II"), type="Enhancement", value="2")
                        if label.startswith("Efficient Metamagic - ")
                        else dict(name=label + " clicky", type="Bool", value=1))
            assert grants[exported] == expected
        for changed in (
                dict(row, tooltips={"Spell Selection": "50 charges per day"}),
                dict(row, positions=row["positions"][:-1]),
                dict(row, metamagic_receipt=dict(receipt, rank=1)),
                dict(row, metamagic_receipt=dict(receipt, stated_bonus_type="Enhancement")),
                dict(row, metamagic_receipt=dict(receipt, discount_sp=dict(receipt["discount_sp"], Maximize=2)))):
            resigned = dict(item, armor_effect_source=effects.signature(changed, [], item["affix_carrier_source"]))
            if "Spell Selection" in changed.get("tooltips", {}):
                resigned = item
            with TestCase().assertRaises(ValueError):
                effects.restore(resigned, changed, meta)

def test_lolth_and_wind_howler_scopes_and_coordinates():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, revision, label, scope in (
        ("Lolth's Protection", 699699, "Sacred +7", "effective turning level"),
        ("Legendary Lolth's Protection", 712879, "Insightful Faith", "+4 total HD turned"),
        ("Wind Howler Bracers", 635823, "Deception +5", "+8 damage for qualifying sneak attacks"),
    ):
        row = effects.armor_effect_hosts()[name]
        assert row["revision"] == revision and scope in row["tooltips"][label]
        assert row["positions"] == [[0, 0], [2, 1], [3, 2], [5, 3]]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={label: "unconditional"}), HM.load()["records"][name])

def test_phiarlan_shield_charges_and_chaos_trigger_keep_their_scope():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, revision in effects.PHIARLAN_SHIELD_REVISIONS.items():
        row = effects.armor_effect_hosts()[name]
        item = owners[name]
        assert row["revision"] == revision
        assert item["affixes"] == []
        assert effects.restore(item, row, HM.load()["records"][name])[4] == dict(
            name="Absorb Enchantment Spells clicky", type="Bool", value=1)
        for changed in (dict(row, infobox_shield_bonus=3), dict(row, positions=[*row["positions"], [3, 4]])):
            resigned = dict(item, armor_effect_source=effects.signature(changed, item["affixes"], item["affix_carrier_source"]))
            with TestCase().assertRaises(ValueError):
                effects.restore(resigned, changed, HM.load()["records"][name])
    row = effects.armor_effect_hosts()["Chaos in a Bottle"]
    assert row["revision"] == 628937
    assert "one of those four" in row["tooltips"]["Spell Turmoil"]
    assert effects.CHAOS_BOTTLE_GRANTS["Spell Turmoil"] == ("Spell Turmoil", "Bool", 1)

def test_leaden_clouds_rejects_sibling_order_and_keeps_lore_rank():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name in effects.LEADEN_CLOUDS_VARIANTS:
        row, item = rows[name], owners[name]
        metadata = HM.load()["records"][name]
        grants = effects.restore(item, row, metadata)
        assert grants[2] == dict(name="Sonic Lore", type="Equipment", value="5")
        assert "15%" in row["tooltips"]["Sonic Lore V"]
        assert grants[3]["name"] == ("Thundering" if row["revision"] == 631358 else "Sonic Spell Power")
        changed = dict(row, prefix=row["prefix"][:3] + row["prefix"][3:][::-1])
        resigned = dict(item, armor_effect_source=effects.signature(changed, [], item["affix_carrier_source"]))
        with TestCase().assertRaises(ValueError):
            effects.restore(resigned, changed, metadata)

def test_whirling_belt_seconds_and_quiver_untyped_residual():
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, seconds in (("Belt of Whirling Blades", "6"), ("Legendary Belt of Whirling Blades", "11")):
        row = rows[name]
        assert row["tooltips"][row["prefix"][0]] == f"On hit, 6% chance to slow movement by 50% for {seconds} seconds."
        assert effects.restore(owners[name], row, HM.load()["records"][name])[0]["value"] == seconds
    name = "Seeker Tap of Spellsight"
    assert rows[name]["positions"] == [[0, 0], [2, 2], [3, 3]]
    assert owners[name]["affixes"] == []
    assert effects.restore(owners[name], rows[name], HM.load()["records"][name])[1] == dict(
        name="Arcane Casting Dexterity", type="Untyped", value="10")

def test_rune_arm_triggers_and_darkblade_fetters_gap():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    records = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, positions in (("Driftwood", [2, 3, 4, 5]), ("Legendary Toven's Hammer", [2, 3, 4, 5]),
                            ("The Hunter's Darkblade", [1, 2, 3, 5, 6])):
        row = records[name]
        assert row["positions"] == [[printed, i] for i, printed in enumerate(positions)]
        assert list(effects.SCOPED_ITEM_GRANTS[name]) == [row["prefix"][i] for i in positions]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={}), HM.load()["records"][name])
    assert effects.SCOPED_ITEM_GRANTS["Driftwood"]["Corrosive Salt Guard"] == ("Corrosive Salt Guard", "Bool", 1)
    assert effects.SCOPED_ITEM_GRANTS["Legendary Toven's Hammer"]["Transform Kinetic Energy"] == ("Transform Kinetic Energy", "Bool", 1)

def test_forge_and_resplendence_exclude_fired_shot_life_shield_and_menu():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name in (*effects.FORGES_FLAME_VARIANTS, *effects.RESPLENDENCE_RADIANCE):
        row, item = rows[name], raw[name]
        grants = effects.restore(item, row, HM.load()["records"][name])
        if name in effects.FORGES_FLAME_VARIANTS:
            assert row["positions"] == [[2, 0], [3, 1], [4, 2]]
            assert [(g["name"], g["type"]) for g in grants] == [
                ("Fire Intensity", "Enhancement"), ("Spell Lore", "Insight"), ("Rune Arm Focus", "Insight")]
        else:
            assert row["positions"] == [[2, 0], [3, 1], [5, 2]]
            assert grants == [dict(name="Radiance", type="Equipment", value=effects.RESPLENDENCE_RADIANCE[name]),
                              dict(name="Ghostly", type="Bool", value=1), dict(name="Undead Guard", type="Bool", value=1)]
        with TestCase().assertRaises(ValueError):
            effects.restore(item, dict(row, positions=[[1, 0], *row["positions"][1:]]), HM.load()["records"][name])

def test_wave_staff_shield_charges_stay_separate_from_armor_receipts():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    from src.wiki_literal_grants import resolve_raw
    rows = effects.armor_effect_hosts()
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, grant_map in effects.WAVE_STAFF_GRANTS.items():
        assert raw[name]["affixes"] == [] and "literal_wiki_source" in raw[name]
        item, row = resolve_raw(raw[name]), rows[name]
        assert [row["prefix"][p] for p, _ in row["positions"]] == list(grant_map)
        assert item["affixes"] == [dict(name="Swirling Icy Shield clicky", type="Bool", value=1)]
        with TestCase().assertRaises(ValueError):
            effects.restore(item, dict(row, tooltips={}), HM.load()["records"][name])

def test_solstice_channels_and_lute_tooltip_rank():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, indices in (("Staff of the Summer Solstice", [2, 3, 6]),
                          ("Staff of the Winter Solstice", [2, 6]), ("The Mad Lute", [4, 7, 8])):
        row = rows[name]
        assert row["positions"] == [[i, j] for j, i in enumerate(indices)]
        assert list(effects.SCOPED_ITEM_GRANTS[name]) == [row["prefix"][i] for i in indices]
    name = "Staff of the Winter Solstice"
    row = rows[name]
    tips = dict(row["tooltips"])
    assert tips["Winter's Impertenence"] == "+20% Enhancement critical damage with Force and Negative spells."
    tips["Winter's Impertenence"] += " Includes Poison."
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(row, tooltips=tips), HM.load()["records"][name])
    assert effects.SCOPED_ITEM_GRANTS["The Mad Lute"]["Sonic Lore V"] == ("Sonic Lore", "Equipment", "5")
    assert "15%" in rows["The Mad Lute"]["tooltips"]["Sonic Lore V"]

def test_mallet_maul_and_ward_token_preserve_conditional_presence():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, indices in (("Dagan's Mallet", [3, 4, 5]), ("The Fetid Prince's Fury", [1, 2, 3, 4]),
                          ("Ward Token", [1, 2, 3])):
        row = rows[name]
        assert row["positions"] == [[i, j] for j, i in enumerate(indices)]
        grants = effects.restore(owners[name], row, HM.load()["records"][name])
        if name == "Ward Token":
            assert grants[0] == dict(name="Armor Class", type="Deflection", value="10")
            grants = grants[1:]
        assert all(g["type"] == "Bool" and g["value"] == 1 for g in grants)
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={}), HM.load()["records"][name])

def test_stone_wall_bypasses_and_dwarven_thrower_target_order():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, rank, amount in (("Stone Wall", "5", 10), ("Epic Stone Wall", "7", 14)):
        row = rows[name]
        spear, axe = row["prefix"][1:3]
        tips = row["tooltips"]
        assert tips[spear] == f"Passive physical DR {amount}, bypassed by Bludgeoning or Slashing."
        assert tips[axe] == f"Passive physical DR {amount}, bypassed by Bludgeoning or Piercing."
        result = effects.restore(owners[name], row, HM.load()["records"][name])
        assert [(g["name"], g["value"]) for g in result[:2]] == [("Spearblock", rank), ("Axeblock", rank)]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={**tips, axe: tips[spear]}), HM.load()["records"][name])
    row = rows["Dwarven Thrower"]
    assert row["positions"] == [[1, 0], [2, 1], [3, 2]]
    assert row["prefix"][1:] == ["Extra damage vs Giants", "Returning", "Extra damage vs non-Giants"]

def test_elfcrafted_and_yeenoghu_keep_unverified_effects_in_residual():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    assert [g["name"] for g in owners["Elfcrafted Robe"]["affixes"]] == ["Arcane Lore", "Minor Spell Penetration"]
    name = "Yeenoghu's Reign"
    assert owners[name]["affixes"] == [dict(name="Major Anger", type="Enhancement", value="5")]
    row = rows[name]
    assert row["prefix"][0] == "Enhanced Bloodrage"
    assert effects.restore(owners[name], row, HM.load()["records"][name])[:2] == [
        dict(name="Bloodrage", type="Bool", value=1), dict(name="Ram's Might", type="Bool", value=1)]
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(row, prefix=["Blood Rage", *row["prefix"][1:]]), HM.load()["records"][name])


def test_starter_robe_receipts_preserve_literal_level_and_charged_spell():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    assert "Apprentice's Robe" not in rows
    for name, position in (("Alchemical Apprentice's Robe", 0), ("Disciple's Robe", 1)):
        row = rows[name]
        assert row["printed_minimum_level"] == "None" and row["ml"] == 1
        clicky = dict(name="Mage Armor clicky", type="Bool", value=1)
        if name == "Disciple's Robe":
            assert row["positions"] == [[0, 0], [1, 1], [2, 2]]
            assert owners[name]["affixes"] == []
        else:
            assert row["positions"] == [[position, position], [2, 2]]
            assert owners[name]["affixes"] == []
        metadata = HM.load()["records"][name]
        from src import wiki_literal_grants as source
        restored = source.resolve_raw(owners[name], {name: metadata})
        grants = effects.restore(restored, row, metadata)
        assert grants[1-position] == clicky
        assert grants[position] == dict(name="Concentration", type="Competence", value="1")
        assert grants[2] == dict(name="Starter", type="Bool", value=1)
        for changed in (dict(row, printed_minimum_level="1"), dict(row, positions=[[1-position, position], [2, 2]])):
            with TestCase().assertRaises(ValueError):
                effects.restore(restored, changed, metadata)


def test_weapon_menu_choices_stay_nested_and_wild_magic_presence_only():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    from src import wiki_literal_grants as source
    rows = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, indices in (("Celestia, Brightest Star of Day", [2, 4, 5]),
                          ("Nova, the Wild Star", [3, 5]), ("Waste, the Weak's End", [1, 2, 3])):
        row = rows[name]
        assert [i for i, _ in row["positions"]] == indices
        meta = HM.load()["records"][name]
        restored = source.resolve_raw(owners[name], {name: meta})
        assert len(effects.restore(restored, row, meta)) == 3
        with TestCase().assertRaises(ValueError):
            effects.restore(restored, dict(row, nested={}), meta)
    nova = owners["Nova, the Wild Star"]
    assert nova["affixes"] == []
    assert source.resolve_raw(nova)["affixes"] == [dict(name="Touched by Wild Magic", type="Bool", value=1)]


def test_envenomed_craft_fixed_grants_pin_critical_damage_chance_and_dc():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    name = "Legendary Envenomed Craft"
    row = effects.armor_effect_hosts()[name]
    owner = next(r for r in json.loads(Path(planner_items.RAW_PATH).read_text()) if r["name"] == name)
    metadata = HM.load()["records"][name]
    assert effects.restore(owner, row, metadata) == [
        dict(name="Acid Intensity", type="Enhancement", value="24"),
        dict(name="Spell Lore", type="Insight", value="5"),
        dict(name="Rune Arm Focus", type="Insight", value="6")]
    for changed in (dict(row, nested={}), dict(row, positions=[[2, 0], [3, 1], [5, 2]]),
                    dict(row, tooltips={**row["tooltips"], "Acid Intensity +24%": "Acid critical chance."})):
        with TestCase().assertRaises(ValueError):
            effects.restore(owner, changed, metadata)


def test_rune_arm_equipped_effects_pin_alignment_and_item_charge_rate():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    records = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, label, unsupported in (
        ("Animus", "Taint of Evil", "Lawful wearer loses a level."),
        ("Chimera's Breath", "Diehard", "Always stabilizes, even after removal."),
        ("Machination of Madness", "Rune Arm Charge Rate +30%", "30% Enhancement to all rune arms."),
    ):
        row = records[name]
        assert row["positions"] == [[2, 0], [3, 1]]
        assert row["required_feat"] == "Artificer Rune Arm Use"
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={**row["tooltips"], label: unsupported}),
                            HM.load()["records"][name])


def test_rune_arm_procs_keep_their_printed_trigger_and_threshold():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    records = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, positions, label, unsupported in (
        ("Glorious Obscenity", [4, 5], "Mind Turbulence", "Enemy loses 10 Concentration."),
        ("Knives Eternal", [2, 5], "Spiked", "Triggers only on being hit in melee."),
        ("Legendary Lucid Dreams", [4, 6], "Sovereign Nightmares", "Kills targets at exactly 5000 HP."),
    ):
        row = records[name]
        assert [i for i, _ in row["positions"]] == positions
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={**row["tooltips"], label: unsupported}),
                            HM.load()["records"][name])


def test_rune_arm_weapon_effects_and_enemy_debuff_scope():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    records = effects.armor_effect_hosts()
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    from src.wiki_literal_grants import resolve_raw
    owners["Toven's Hammer"] = resolve_raw(owners["Toven's Hammer"], HM.load()["records"])
    assert owners["Toven's Hammer"]["affixes"] == [dict(name="Missing Parts", type="Bool", value=1)]
    for name, label, unsupported in (
        ("Tira's Splendor", "Embodiment of Law", "Lawful wearer loses a level."),
        ("Toven's Hammer", "Lightning Strike Weapons", "Always strikes on hit."),
        ("The Unspeakable Maw", "Legendary Ash", "Reduces wearer spell power."),
    ):
        row = records[name]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={**row["tooltips"], label: unsupported}),
                            HM.load()["records"][name])


def test_giants_fist_impact_leaves_untyped_tactical_claims_in_residual():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for level in (26, 27, 28):
        name = f"Giant's Fist (level {level})"
        row = effects.armor_effect_hosts()[name]
        assert row["positions"] == [[3, 2]]
        assert [a["name"] for a in owners[name]["affixes"]] == ["Dazing", "Sundering"]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={"Impact": "Stacks with Improved Critical."}),
                            HM.load()["records"][name])


def test_ratkiller_base_grants_and_hammer_charges_stay_separate():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for level in (4, 8):
        name = f"Ratkiller (legacy) (level {level})"
        row = effects.armor_effect_hosts()[name]
        assert row["positions"] == [[1, 0], [2, 1], [3, 2]]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, upgrades={}), HM.load()["records"][name])
    from src.wiki_literal_grants import resolve_raw
    assert resolve_raw(owners["Legendary Hammer of Life"])["affixes"] == [dict(name="Heal, Mass clicky", type="Bool", value=1)]


def test_epic_ratkiller_stunning_upgrade_is_not_the_base_grant():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    name = "Epic Ratkiller (legacy) (level 20)"
    row = effects.armor_effect_hosts()[name]
    owner = next(r for r in json.loads(Path(planner_items.RAW_PATH).read_text()) if r["name"] == name)
    metadata = HM.load()["records"][name]
    assert effects.restore(owner, row, metadata) == [dict(name="Stunning", type="Enhancement", value="8")]
    assert "Stunning +8 to +10" in row["upgrades"]["Tier 2"]
    with TestCase().assertRaises(ValueError):
        effects.restore(owner, dict(row, prefix=[*row["prefix"][:2], "Stunning +10"]), metadata)


def test_leaden_clouds_lore_rank_and_banhammer_construct_scope():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    rows = effects.armor_effect_hosts()
    for level, rank, percent in ((13, "5", 15), (25, "6", 16)):
        name = f"Hammer of the Leaden Clouds (level {level})"
        row = rows[name]
        assert row["tooltips"][row["prefix"][2]].startswith(f"{percent}% Equipment")
        assert effects.restore(owners[name], row, HM.load()["records"][name])[1] == dict(
            name="Sonic Lore", type="Equipment", value=rank)
    name = "The Banhammer"
    row = rows[name]
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(row, positions=[[2, 0], [5, 1]]), HM.load()["records"][name])


def test_wicked_pull_uses_printed_sirocco_and_scrag_requires_chaotic_wielder():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    rows = effects.armor_effect_hosts()
    for name, dc in (("The Wicked Pull", 50), ("Legendary The Wicked Pull", 122)):
        row = rows[name]
        assert row["prefix"][2] == f"Sirocco +{dc}"
        assert effects.restore(owners[name], row, HM.load()["records"][name])[0] == dict(name="Sirocco", type="Bool", value=1)
    name = "Dampened Greatclub of the Scrag"
    assert rows[name]["required_trait"] == "Chaotic"
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(rows[name], required_trait="None"), HM.load()["records"][name])


def test_morningstar_smiting_threshold_and_unproven_clicky():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    name = "Epic Morningstar of the Heretic"
    row = effects.armor_effect_hosts()[name]
    assert owners[name]["affixes"] == [] and row["positions"] == [[1, 0], [4, 1]]
    assert effects.restore(owners[name], row, HM.load()["records"][name]) == [
        dict(name="Improved Quelling Strikes", type="Bool", value=1),
        dict(name="Unholy Blight clicky", type="Bool", value=1),
    ]
    name = "Legendary Suncrusher"
    row = effects.armor_effect_hosts()[name]
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(row, tooltips={"Sovereign Smiting": "Slays at exactly 3000 HP."}),
                        HM.load()["records"][name])


def test_morningstar_receipts_bind_roaring_smiting_and_vacuum():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, index, effect, unsupported in (
        ("Shrieking Star", 2, "Roaring", "On hit, shakes for six seconds."),
        ("Suncrusher", 4, "Smiting", "Slays constructs at exactly 1000 HP."),
        ("The Butcher's Mouth", 1, "Legendary Vacuum", "Applies five stacks."),
    ):
        row = effects.armor_effect_hosts()[name]
        assert row["positions"] == [[index, 0]] and row["prefix"][index] == effect
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={effect: unsupported}), HM.load()["records"][name])


def test_wraith_mace_force_keeps_ghost_touch_in_residual():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    name = "Mace of the Wraith"
    owner = next(r for r in json.loads(Path(planner_items.RAW_PATH).read_text()) if r["name"] == name)
    from src.wiki_literal_grants import resolve_raw
    owner = resolve_raw(owner)
    row = effects.armor_effect_hosts()[name]
    assert owner["affixes"] == [dict(name="Ghost Touch", type="Bool", value=1)]
    assert row["positions"] == [[2, 1]]
    with TestCase().assertRaises(ValueError):
        effects.restore(owner, dict(row, positions=[[1, 1]]), HM.load()["records"][name])


def test_heavy_mace_critical_effects_reject_unprinted_qualifiers():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, label, unsupported in (
        ("Hellstroke Heavy Mace", "Maiming 6", "Critical hits deal 6d8 Bludgeoning."),
        ("Legendary Beacon of Night", "Sovereign Disruption", "Slays undead at exactly 3000 HP."),
        ("Phosphor", "Sun Burst", "Blinds for six seconds."),
    ):
        row = effects.armor_effect_hosts()[name]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={label: unsupported}), HM.load()["records"][name])


def test_weapon_presence_effects_reject_unverified_amounts():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    from src.wiki_literal_grants import resolve_raw
    owners = {r["name"]: resolve_raw(r) for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, effect, unsupported in (
        ("Savior, the Breaker of Chains", "Memory of Chains Broken", "DC 100 negates paralysis."),
        ("Grix's Gouger", "Electric Vulnerability", "Increases electric damage only."),
        ("Legendary Planar Spike", "Maiming", "Deals piercing damage."),
        ("Epic Midnight Greetings", "Clever Strike", "Use INT for attack and damage rolls."),

        ("Legendary Midnight Greetings", "Utter Disintegration", "On hit 5% chance of 100 damage."),
        ("The Labrythine Edge", "Identity Crisis", "Slows by 50% for 5 seconds."),
        ("Calamity, a Brush with Death", "Crippling Flames", "Negative levels last one minute."),
        ("Duergarcraft Khopesh", "Banishing", "At exactly 1880 HP deals 3d20 Bane."),
        ("Ironwood Khopesh (level 25)", "Cosmic", "Critical hits deal 3d6 Force."),
        ("Epic Crisis Claw", "Maiming", "Deals piercing damage."),
        ("Legendary Maiming Rocksplitter", "Maiming", "Deals damage on every hit."),
        ("Vampiric Rocksplitter", "Vampirism", "Heals two HP per second."),
        ("Lightning Coil", "Static Attraction", "+10 Electric Spell Power per charge."),
        ("Mori's Focus", "Soul Tear", "On hit, reduces PRR by 10."),
        ("The Butcher's Tongue", "Legendary Vacuum", "Applies five stacks."),
    ):
        row = effects.armor_effect_hosts()[name]
        meta = HM.load()["records"][name]
        printed, coordinate = row["positions"][-1]
        assert effects.restore(owners[name], row, meta)[coordinate] == dict(name=effect, type="Bool", value=1)
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={**row["tooltips"], row["prefix"][printed]: unsupported}), meta)

    name = "The Labrythine Edge"
    row = effects.armor_effect_hosts()[name]
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(row, positions=[[1, 1]]), HM.load()["records"][name])


def test_great_axe_grants_reject_changed_scope_or_type():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, unsupported in (
        ("Drysvayla's Axe", "3d8 bleeding on every hit."),
        ("Legendary Drysvayla's Axe", "+21% Enhancement fortification bypass."),
        ("Epic Riftmaker", "+6 Quality bonus to Melee Power."),
    ):
        row = effects.armor_effect_hosts()[name]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={row["prefix"][-1]: unsupported}),
                            HM.load()["records"][name])


def test_tailara_and_untold_preserve_critical_and_fixed_scopes():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, label, incorrect in (
        ("Axe of Savaran", "Dragon's Edge 3", "Bleeding damage on each hit."),
        ("Legendary Axe of Savaran", "Dragon's Edge 7", "21% fortification bypass."),
        ("Epic Riftmaker", "Bloodletter VII", "15d10 at every critical multiplier."),
        ("Wing of Tailara", "Dragon's Edge 3", "Bleeding damage on each hit."),
        ("Legendary Wing of Tailara", "Dragon's Edge 7", "21% fortification bypass."),
        ("Untold, Crack in the Sky", "Greater Electric Storm", "On every critical hit."),
        ("Untold, Crack in the Sky", "Electrifying 6", "6d6 Lightning only on critical hits."),
    ):
        row = effects.armor_effect_hosts()[name]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, tooltips={**row["tooltips"], label: incorrect}),
                            HM.load()["records"][name])
    name = "Untold, Crack in the Sky"
    row = effects.armor_effect_hosts()[name]
    with TestCase().assertRaises(ValueError):
        effects.restore(owners[name], dict(row, positions=[[1, 0], [4, 1]]), HM.load()["records"][name])


def test_blade_receipts_reject_changed_scope_and_identity():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    owners = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    for name, change in (
        ("Savaran's Tooth", {"tooltips": {"Dragon's Edge 3": "3d8 Bleeding damage on hit."}}),
        ("Legendary Savaran's Tooth", {"tooltips": {"Dragon's Edge 7": "21% fortification bypass."}}),
        ("Epic Leopard's Chill", {"tooltips": {"Epic Freezing Ice": "Weapon freezes for nine seconds."}}),
        ("Fang of Siberys", {"tooltips": {"Peals of Thunder": "Always triggers on hit."}}),
        ("Legendary Mirage", {"tooltips": {"Legendary Cursespewing": "Deals negative energy damage."}}),
        ("Legendary Envenomed Blade", {"tooltips": {"Enervation": "Drains two levels on each strike."}}),
        ("The Willbreaker", {"tooltips": {"Shattermantle": "Stacks spell resistance reductions."}}),
        ("Tiefling Assassin's Blade", {"tooltips": {"Poison": "Deals 1d6 damage only on critical hits."}}),
        ("Sword of Pain", {"printed_minimum_level": "1"}),
        ("Sword of Pain", {"tooltips": {"Acid Touch": "Deals 1d6 acid damage."}}),
        ("Finality, the Fall of the Sun", {"tooltips": {"Legendary Negation": "Always inflicts three levels."}}),
        ("Nightshard", {"tooltips": {"Byeshk": "Adds 3d6 against aberrations."}}),
        ("Ancient Vulkoorim Dagger", {"positions": [[3, 0]]}),
        ("Epic Ancient Vulkoorim Dagger", {"tooltips": {"Giant Slayer": "5% chance to slay a Giant."}}),
        ("Legendary Ancient Vulkoorim Dagger", {"tooltips": {"Giant Slayer": "DC 25 Fortitude or die."}}),
        ("Assassin's Kiss", {"tooltips": {"Greater Dispelling": "Dispels on any attack roll of 20."}}),
        ("Epic Assassin's Kiss", {"tooltips": {"Greater Dispelling": "Casts at level 26."}}),
        ("Cursed Shard", {"positions": [[3, 0]]}),
        ("Cursed Shard", {"tooltips": {"Weakening 1": "Deals Strength damage only on critical hits."}}),
        ("Epic Cursed Shard", {"positions": [[3, 0]]}),
        ("Epic Cursed Shard", {"tooltips": {"Weakening 2": "Each hit deals 1 Strength damage."}}),
        ("Grievous Blade", {"tooltips": {"Puncturing": "Critical hits deal 1d6 Strength damage."}}),
        ("Whisperdoom's Fang", {"tooltips": {"Enfeebling": "Each hit deals 1d6 Strength damage."}}),
        ("Fell Shiv (level 14)", {"positions": [[2, 0]]}),
        ("Fell Shiv (level 15)", {"tooltips": {"Improved Vorpal": "Slays targets at or below 1500 HP."}}),
        ("Fell Shiv (level 16)", {"tooltips": {"Improved Vorpal": "Deals 150 slashing damage above 1500 HP."}}),
        ("Fell Shiv (level 25)", {"positions": [[2, 0]]}),
        ("Fell Shiv (level 26)", {"tooltips": {"Greater Vorpal": "Slays targets at or below 2000 HP."}}),
        ("Fell Shiv (level 27)", {"tooltips": {"Greater Vorpal": "Deals 200 piercing damage above 2000 HP."}}),
        ("Risk", {"race": "None"}),
        ("Risk", {"tooltips": {"Vicious": "Wielder takes 2d6, opponent takes 1d3."}}),
        ("The Deep Father's Fang", {"tooltips": {"Legendary Ash": "Always reduces enemy MRR by 10."}}),
        ("Hunter's Slayer (level 24)", {"positions": [[2, 0]]}),
        ("Hunter's Slayer (level 25)", {"tooltips": {"Greater Bane of the Unnatural": "3d6 damage against all creatures."}}),
        ("Hunter's Slayer (level 26)", {"tooltips": {"Greater Bane of the Unnatural": "+4 effective Enhancement against undead."}}),
        ("Legendary Maiming Cleaver", {"tooltips": {"Maiming 6": "On hit: 6d8 Slashing."}}),
        ("Nightblade", {"tooltips": {"Byeshk": "Bypasses all damage reduction."}}),
        ("Vampiric Cleaver", {"positions": [[3, 0]]}),
        ("Vampiric Cleaver", {"tooltips": {"Vampirism 1": "On critical hit: 15 temporary HP."}}),
        ("Omen, Herald of the Fall", {"positions": [[2, 0], [4, 1]]}),
        ("Omen, Herald of the Fall", {"tooltips": {"Wrath of the Zealot": "Sacred damage equal to all Religious Lore feats.", "Favored Weapon": "Gains bonuses as a Favored Weapon regardless of Deity."}}),
        ("Tail of Suulomades", {"tooltips": {"Harnessed Lightning": "12d6 Electric on every hit."}}),
        ("Tail of Suulomades", {"tooltips": {"Aligned": "Bypasses all physical DR."}}),
        ("Windlasher (level 25)", {"tooltips": {"Wailing": "3d6 Sonic on critical hits only."}}),
        ("Windlasher (level 25)", {"tooltips": {"Weapon Focus: Falchion": "+1 attack with every slashing weapon."}}),
        ("Windlasher (level 12)", {"positions": [[1, 0]]}),
        ("Windlasher (level 13)", {"tooltips": {"Weapon Focus: Falchion": "+1 attack with all slashing weapons."}}),
        ("Windlasher (level 14)", {"prefix": ["+5 Enhancement Bonus", "Shrieking 2", "Weapon Focus: Falchion"]}),
        ("Windlasher (level 23)", {"positions": [[2, 0]]}),
        ("Windlasher (level 24)", {"prefix": ["+7 Enhancement Bonus", "Shrieking 2", "Cacophony", "Weapon Focus: Falchion"]}),
        ("Spinal Tap", {"positions": [[4, 0]]}),
        ("Epic Spinal Tap", {"tooltips": {"Greater Puncturing": "3 Constitution on hit.", "Greater Wounding": "3d4 Constitution on critical hit."}}),
        ("Chimera's Fang", {"tooltips": {"Maiming 2": "2d8 Slashing on hit.", "Dragonshard Focus: Sentinel": "Unconditional +25% Fortification."}}),
        ("Epic Chimera's Fang", {"positions": [[5, 0]]}),
        ("Epic Chimera's Fang", {"tooltips": {"Greater Chimera's Ferocity": "Grants all Dragonmark benefits."}}),
        ("Legendary Chimera's Fang", {"dragonmark_options": {"Storm": "Immunity to knockback and contact."}}),
        ("Axe of Famine", {"wiki_type": "Great Axe"}),
        ("Axe of Famine", {"tooltips": {"Life-Devouring": "Restores the enemy.", "Strength Sapping": "Exhausts the wielder."}}),
        ("+1 Starter Great Axe", {"positions": [[1, 0]]}),
        ("+2 Starter Great Axe", {"tooltips": {"Starter": "Can be fed to sentient jewels."}}),
        ("Drow Captain's Mask", {"positions": [[0, 0], [1, 1], [2, 2], [4, 3]]}),
        ("Legendary Lantern of the Abyss", {"tooltips": {"Power of Firestorm +169": "Fire only."}}),
        ("Adamantine Cloak of the Wolf", {"positions": [[0, 1], [3, 2]]}),
        ("Bard's Cloak", {"revision": 628428}),
        ("Crystallized Eternity (level 28)", {"tooltips": {"Tendon Slice 10": "10% chance."}}),
        ("Dream Cloak", {"revision": 690603}),
        ("Divinity, the Morninglord's Goal", {"tooltips": {"Metalline": "Always bypasses metal DR."}}),
        ("Legendary Dusk Heart", {"tooltips": {"Mass Death Ward": "Caster level 15, one charge per day."}}),
        ("Legendary Flamewhip Belt", {"tooltips": {"Fire Intensity +24%": "Equipment Fire spell critical chance."}}),
        ("Legendary Immaculate Globe", {"tooltips": {"Superior Stability": "All alignments gain AC and saves."}}),
        ("Legendary Precision Lenses", {"tooltips": {"Manslayer": "Only works when this item is a weapon."}}),
        ("Legendary Ring of Baphomet", {"tooltips": {"Bestow Curse": "Caster level 5, three charges per day."}}),
        ("Legendary Ring of Baphomet", {"tooltips": {"Curse of Foolishness": "Passive -1 Penalty to enemy Charisma."}}),
        ("Legendary Stinkpelt's Hide", {"tooltips": {"Curse of Repulsiveness": "Penalty to enemy Charisma."}}),
        ("Legendary Stinkpelt's Hide", {"tooltips": {"Cloudkill": "Five charges per day."}}),
        ("Litany of the Dead", {"tooltips": {"Litany of the Dead - Combat Bonus": "+1 Profane attack only."}}),
        ("Litany of the Dead", {"positions": [[0, 0], [1, 1], [2, 2]]}),
        ("Official Kobold Union Buckle", {"tooltips": {"Carrying Capacity +5": "+5 Enhancement to Strength."}}),
        ("Assassin Initiate's Leathers (level 14)", {"positions": [[0, 0]]}),
        ("Assassin Initiate's Leathers (level 14)", {"tooltips": {"Sneak Attack Bonus +2": "+3 general damage."}}),
        ("Assassin Initiate's Leathers (level 13)", {"positions": [[2, 0]]}),
        ("Assassin Initiate's Leathers (level 13)", {"tooltips": {"Sneak Attack Bonus +2": "General damage."}}),
        ("Assassin Initiate's Leathers (level 15)", {"positions": [[2, 0]]}),
        ("Assassin Initiate's Leathers (level 15)", {"tooltips": {"Sneak Attack Bonus +3": "General damage."}}),
        ("Backstabber's Gloves (level 12)", {"positions": [[2, 0]]}),
        ("Backstabber's Gloves (level 12)", {"tooltips": {"Sneak Attack Bonus +3": "General damage."}}),
        ("Backstabber's Gloves (level 13)", {"positions": [[2, 0]]}),
        ("Backstabber's Gloves (level 13)", {"tooltips": {"Sneak Attack Bonus +4": "General damage."}}),
        ("Backstabber's Gloves (level 14)", {"positions": [[2, 0]]}),
        ("Backstabber's Gloves (level 14)", {"tooltips": {"Sneak Attack Bonus +4": "General damage."}}),
        ("Backstabber's Gloves (level 23)", {"positions": [[2, 0]]}),
        ("Backstabber's Gloves (level 23)", {"tooltips": {"Insightful Sneak Attack Bonus +1": "General damage."}}),
        ("Backstabber's Gloves (level 24)", {"positions": [[2, 0], [1, 1]]}),
        ("Backstabber's Gloves (level 24)", {"tooltips": {"Insightful Sneak Attack Bonus +2": "General damage."}}),
        ("Backstabber's Gloves (level 25)", {"positions": [[2, 0], [1, 1]]}),
        ("Backstabber's Gloves (level 25)", {"tooltips": {"Insightful Sneak Attack Bonus +3": "General damage."}}),
        ("Shard of the Shadowfell", {"positions": [[1, 0]]}),
        ("Shard of the Shadowfell", {"tooltips": {"Sneak Attack Bonus +4": "General damage."}}),
        ("Bravo's Sword", {"positions": [[0, 0]]}),
        ("Bravo's Sword", {"tooltips": {"Sneak Attack Bonus +5": "General damage."}}),
        ("Drow Piwafwi", {"positions": [[1, 0]]}),
        ("Drow Piwafwi", {"tooltips": {"Sneak Attack Bonus +5": "General damage."}}),
        ("Rebellion", {"positions": [[1, 0]]}),
        ("Rebellion", {"tooltips": {"Sneak Attack Bonus +5": "General damage."}}),
        ("Ring of Balance", {"revision": 634226}),
        ("Ring of Balance", {"positions": [[0, 0], [2, 1]]}),
        ("Ring of Balance", {"tooltips": {"Stability": "Unconditional bonus."}}),
        ("Ring of Baphomet", {"revision": 712586}),
        ("Ring of Baphomet", {"positions": [[0, 0], [2, 1]]}),
        ("Ring of Baphomet", {"tooltips": {"Curse of Repulsiveness": "Unconditional bonus."}}),
        ("Ring of Prowess", {"positions": [[0, 0], [1, 1]]}),
        ("Ring of Prowess", {"tooltips": {"Ranged Power +2": "Equipment bonus."}}),
        ("Ring of the High Priest", {"positions": [[0, 0], [1, 1]]}),
        ("Ring of the High Priest", {"tooltips": {"Wisdom +6": "Equipment bonus."}}),
        ("Sanctity, the Morninglord's Keep", {"tooltips": {"Coruscating 6": "Adds 6d6 Light on every hit for all wielders."}}),
        ("Sanctity, the Morninglord's Keep", {"tooltips": {"Cold Iron": "Bypasses all damage reduction."}}),
        ("Scepter of the Fleshweaver", {"revision": 689645}),
        ("Scepter of the Fleshweaver", {"positions": [[0, 0], [1, 1], [5, 2]]}),
        ("Shen's Robe", {"printed_minimum_level": "1"}),
        ("Shen's Robe", {"positions": [[1, 0]]}),
        ("Shen's Robe", {"tooltips": {"Solid Fog": "Caster level 3, seven charges."}}),
        ("Shield of Morning (level 17)", {"revision": 649754}),
        ("Shield of Morning (level 17)", {"positions": [[2, 0]]}),
        ("Shield of Morning (level 26)", {"tooltips": {"Shield of Greater Sunburst": "On every critical bash."}}),
        ("Sightless", {"positions": [[3, 0], [2, 1]]}),
        ("Sightless", {"tooltips": {"Ranged Power +6": "+6 Equipment Melee Power."}}),
        ("Signet of Caustic Persuasion", {"revision": 634755}),
        ("Signet of Caustic Persuasion", {"tooltips": {"Corrosion +66": "+66 Enhancement Acid Spell Power."}}),
        ("Signet of the Prince of Pleasure", {"positions": [[0, 0], [1, 1]]}),
        ("Signet of the Prince of Pleasure", {"tooltips": {"Healing Intensity +12%": "+12% Equipment critical chance."}}),
        ("Sinister Handaxe", {"positions": [[0, 0], [1, 1], [4, 2]]}),
        ("Sinister Handaxe", {"tooltips": {"Bleed": "Unconditional bleeding damage."}}),
        ("Sir Squilliam V, Esq.", {"tooltips": {"Legendary Ice Shards Guard": "On ranged attack, deals 10 Cold damage to wearer."}}),
        ("Small Shield of the Fallen Age", {"positions": [[2, 0], [4, 1]]}),
        ("Small Shield of the Fallen Age", {"tooltips": {"Rough Hide +7": "+7 Shield bonus to Armor Class."}}),
        ("Small Shield of the Golden Age", {"positions": [[4, 0]]}),
        ("Small Shield of the Golden Age", {"tooltips": {"Legendary Conditioning +10%": "+10 Legendary Hit Points."}}),
        ("Smuggler's Gear", {"race_excluded": "None"}),
        ("Smuggler's Gear", {"tooltips": {"Blur": "Permanent passive concealment."}}),
        ("Song-Chime Locket", {"positions": [[1, 0]]}),
        ("Song-Chime Locket", {"tooltips": {"Melody: Bulwark": "Unconditional +3 Enhancement PRR."}}),
        ("Soren's Handwraps", {"positions": [[0, 0]]}),
        ("Soren's Handwraps", {"printed_minimum_level": "1"}),
        ("Soren's Handwraps", {"accepts_sentience": "Yes"}),
        ("Soren's Handwraps", {"tooltips": {"Starter": "Can be fed to sentient jewels."}}),
        ("Spear of the Hunter", {"revision": 634916}),
        ("Spear of the Hunter", {"positions": [[2, 0], [1, 1]]}),
        ("Spear of the Hunter", {"tooltips": {"The Falling Star": "Always knocks down the target."}}),
        ("Spear of the Hunter", {"tooltips": {"Thrill of the Hunt": "+5 Will saves for wearer."}}),
        ("Spear of the Mournlands", {"positions": [[0, 1]]}),
        ("Spear of the Mournlands", {"tooltips": {"Touch of the Mournlands": "Requires Lord of Blades."}}),
        ("Spider Silk Robe", {"positions": [[1, 1]]}),
        ("Spider Silk Robe", {"tooltips": {"Move Silently +5": "+5 Enhancement bonus."}}),
        ("Spite, the Fractured Shards", {"revision": 634916}),
        ("Spite, the Fractured Shards", {"positions": [[2, 0], [1, 1]]}),
        ("Spite, the Fractured Shards", {"tooltips": {"Sovereign Disruption": "Instantly slays Undead at exactly 3000 HP."}}),
        ("Spite, the Fractured Shards", {"tooltips": {"Hemorrhaging": "Only triggers on critical hits."}}),
        ("Spiral, the Voice of the Elements", {"linked_mechanics": {"revision": 664388}}),
        ("Spiral, the Voice of the Elements", {"tooltips": {"Elemental Spiral": "Always active for every element."}}),
        ("St. Mu'Ray's Fire", {"positions": [[4, 0], [6, 1]]}),
        ("St. Mu'Ray's Fire", {"tooltips": {"Lightning Lore VII": "+7% to all spells."}}),
        ("Staff of Arcane Power", {"positions": [[3, 1]]}),
        ("Staff of Arcane Power", {"tooltips": {"Staff of Arcane Power: Spell Selection": "25 charges recharged every day."}}),
        ("Staff of Fleshshaping", {"positions": [[5, 0], [3, 1]]}),
        ("Staff of Fleshshaping", {"tooltips": {"Void Lore V": "+5% Equipment for Negative spells only."}}),
        ("Staff of Irian", {"positions": [[2, 0], [6, 2], [5, 3]]}),
        ("Staff of Irian", {"tooltips": {"Deific Focus III": "Always +3 to every school."}}),
        ("Staff of Irian", {"tooltips": {"Irian's Might": "Always active on equip."}}),
        ("Starter Heavy Wooden Shield", {"positions": [[1, 0]]}),
        ("Starter Heavy Wooden Shield", {"race": "Druid"}),
        ("Starter Rags", {"race_excluded": "None"}),
        ("Starter Rags", {"printed_minimum_level": "1"}),
        ("Starter Rags", {"tooltips": {"Starter": "Can be crafted."}}),
        ("Statica, the Concentrated Charge", {"positions": [[1, 0]]}),
        ("Statica, the Concentrated Charge", {"tooltips": {"Lightning Lash": "Every attack deals 10 Electric damage."}}),
        ("Steady Handed Armbands (level 12)", {"ml": 13}),
        ("Steady Handed Armbands (level 12)", {"tooltips": {"Attack Bonus +1": "+1 Enhancement to attack rolls."}}),
        ("Steady Handed Armbands (level 13)", {"ml": 14}),
        ("Steady Handed Armbands (level 13)", {"positions": [[1, 0]]}),
        ("Steady Handed Armbands (level 14)", {"tooltips": {"Attack Bonus +2": "+2 Enhancement to attack rolls."}}),
        ("Steady Handed Armbands (level 14)", {"revision": 649820}),
        ("Steady Handed Armbands (level 23)", {"ml": 24}),
        ("Steady Handed Armbands (level 23)", {"positions": [[1, 0]]}),
        ("Steady Handed Armbands (level 24)", {"tooltips": {"Attack Bonus +4": "+4 Enhancement to attack rolls."}}),
        ("Steady Handed Armbands (level 24)", {"revision": 649381}),
        ("Steady Handed Armbands (level 25)", {"ml": 24}),
        ("Steady Handed Armbands (level 25)", {"positions": [[1, 0]]}),
        ("Steel-Toed Steps", {"tooltips": {"Diehard": "Grants a permanent feat."}}),
        ("Steel-Toed Steps", {"positions": [[2, 0]]}),
        ("Steps' Lenses of Seein' Hidden Hand Secrets", {"printed_minimum_level": "1"}),
        ("Steps' Lenses of Seein' Hidden Hand Secrets", {"tooltips": {"Hidden Hand Secret Visibility": "While equipped, the wearer sees selected hidden chests in The Hand and the Eyes, The Evil We Know, Taken in Hand, Vecna Denied, and Dust of Vile Darkness."}}),
        ("Steps' Lenses of Seein' Hidden Hand Secrets", {"tooltips": {"Hidden Hand Secret Visibility": "Reveals every chest."}}),
        ("Stinkpelt's Hide", {"positions": [[4, 0]]}),
        ("Stinkpelt's Hide", {"tooltips": {"Curse of Repulsiveness": "+1 Enhancement Charisma."}}),
        ("Stone Shoes", {"positions": [[1, 0]]}),
        ("Stone Shoes", {"tooltips": {"Weighty Asset": "+100 Enhancement to hit points."}}),
        ("Stonework Beam", {"positions": [[0, 0]]}),
        ("Stonework Beam", {"tooltips": {"Percussive Maintenance 2": "Adds 2 Wisdom to the wearer."}}),
        ("Storm in a Bottle", {"positions": [[1, 0]]}),
        ("Storm in a Bottle", {"tooltips": {"Stormrage": "Permanent passive; recharge 1 per day."}}),
        ("Storm's Harness", {"positions": [[3, 1], [4, 2], [6, 3]]}),
        ("Storm's Harness", {"tooltips": {"Shocking Blast": "12d120 on every hit."}}),
        ("Storna's Pendant", {"tooltips": {"Insightful Faith": "Always grants four effective turning levels."}}),
        ("Stygian Wrath", {"positions": [[4, 0]]}),
        ("Stygian Wrath", {"tooltips": {"Sinister Chill": "Passive +50 maximum spell points."}}),
        ("Sun Blade", {"positions": [[2, 1]]}),
        ("Sun Blade", {"tooltips": {"Extra damage vs Undead": "All weapons deal 1d10+45 Light damage."}}),
        ("Syne, the Way of the Melody", {"positions": [[1, 0]]}),
        ("Syne, the Way of the Melody", {"tooltips": {"Melody: Imperial Resonance": "Always grants Sonic Spell Power."}}),
        ("Templar's Bastion", {"positions": [[1, 0]]}),
        ("Templar's Bastion", {"tooltips": {"DR 5/Evil": "Reduces damage only from Evil attacks."}}),
        ("Tenderizer", {"positions": [[4, 0]]}),
        ("Tenderizer", {"tooltips": {"Maladroit": "Wearer loses one Dexterity while equipped."}}),
        ("Terror", {"positions": [[2, 1]]}),
        ("Terror", {"tooltips": {"Phantasmal Killer": "Automatic vorpal proc, no activation or charges."}}),
        ("Terrorweb Chitin Breastplate", {"positions": [[2, 0]]}),
        ("Terrorweb Chitin Breastplate", {"listed_maximum_dexterity_bonus": 14}),
        ("Terrorweb Chitin Breastplate", {"listed_armor_check_penalty": -4}),
        ("Thaarak Wraps", {"positions": [[5, 0]]}),
        ("Thaarak Wraps", {"tooltips": {"Phantasmal Killer": "Only triggers on a vorpal hit."}}),
        ("Thayan Pactmage's Bangle", {"positions": [[1, 0]]}),
        ("Thayan Pactmage's Bangle", {"tooltips": {"Power in Pact +3": "Grants +3 Enhancement to all Imbue Dice."}}),
        ("The Baron's Bandolier", {"positions": [[1, 0]]}),
        ("The Baron's Bandolier", {"tooltips": {"Blood Rage": "Wearer always gains +8 Strength and Constitution."}}),
        ("The Big Top", {"positions": [[1, 0]]}),
        ("The Big Top", {"tooltips": {"Otto's Resistible Dance": "Caster level 6, unlimited charges."}}),
        ("The Blood of Demons", {"positions": [[0, 0]]}),
        ("The Blood of Demons", {"tooltips": {"Blood Rage": "Wearer always gains +8 Strength and Constitution."}}),
        ("The Butcher's Mind", {"positions": [[2, 0]]}),
        ("The Butcher's Mind", {"tooltips": {"Legendary Ash": "Passive personal Magical Resistance Rating and Universal Spell Power."}}),
        ("The Darkwood Skull", {"positions": [[2, 0]]}),
        ("The Darkwood Skull", {"sheet": {"armor_check_penalty": -5}}),
        ("The Disciplinator", {"positions": [[1, 0]]}),
        ("The Disciplinator", {"tooltips": {"Smiting Weapons": "Deals 4d6 Bane on every hit."}}),
        ("The Dragon Dagger", {"positions": [[3, 0]]}),
        ("The Dragon Dagger", {"tooltips": {"Dragon's Edge 3": "3% bypass and bleeding on each hit."}}),
        ("The Dumpster Fire", {"positions": [[3, 0]]}),
        ("The Dumpster Fire", {"tooltips": {"Shield +8": "+8 Enhancement AC while blocking."}}),
        ("The Hallowed Splinters", {"positions": [[1, 0]]}),
        ("The Hallowed Splinters", {"tooltips": {"Mind Tear": "On critical hits increase wearer MRR."}}),
        ("The Heart of the Prince", {"positions": [[2, 0]]}),
        ("The Heart of the Prince", {"tooltips": {"Lifeblood of the Undead Prince": "+53 Competence Repair Amplification."}}),
        ("The Heart's Walls", {"positions": [[0, 0]]}),
        ("The Heart's Walls", {"tooltips": {"Legendary Conditioning +20%": "While blocking gain 20 hit points."}}),
        ("The Immortal Sun Flask", {"positions": [[0, 0]]}),
        ("The Immortal Sun Flask", {"tooltips": {"Brilliance of the Shattered Sun": "Activated Light spell, one charge daily."}}),
        ("The Inferno's Demands", {"positions": [[2, 0]]}),
        ("The Inferno's Demands", {"tooltips": {"Fire Vulnerability": "Target takes 1% more fire damage only."}}),
        ("The Inferno's Desire", {"positions": [[2, 0]]}),
        ("The Inferno's Desire", {"tooltips": {"Mind Tear": "On critical hit grant personal spell power."}}),
        ("The Iron Tabernacle", {"tooltips": {"Sunburst 45": "Caster level 45."}}),
        ("The Iron Tabernacle", {"positions": [[2, 0]]}),
        ("The Labrythine Edge", {"tooltips": {"Keen": "Permanent Fortification bypass."}}),
        ("The Legendary Dumpster Fire", {"positions": [[3, 0]]}),
        ("The Legendary Dumpster Fire", {"tooltips": {"Shield +13": "While blocking gain +13 Enhancement AC."}}),
        ("The Legendary Iron Tabernacle", {"revision": 699181}),
        ("The Legendary Iron Tabernacle", {"tooltips": {"Sunburst 117": "Caster level 117."}}),
        ("The Legendary Magic Conch", {"caster_level": 3}),
        ("The Legendary Magic Conch", {"recharge_per_day": 30}),
        ("The Legendary Mistfallen", {"positions": [[2, 0]]}),
        ("The Legendary Mistfallen", {"tooltips": {"Illusory Death 3": "Increases maximum caster level for all spells by 3."}}),
        ("The Legendary Willbreaker", {"positions": [[2, 0]]}),
        ("The Legendary Willbreaker", {"tooltips": {"Improved Shattermantle": "+6 personal Spell Penetration."}}),
        ("The Magic Conch", {"caster_level": 30}),
        ("The Magic Conch", {"recharge_per_day": 5}),
        ("The Masque", {"caster_level": 28}),
        ("The Masque", {"recharge_per_day": 29}),
        ("The Mistfallen", {"revision": 689876}),
        ("The Mistfallen", {"tooltips": {"Illusory Death 1": "Raises maximum caster level for all spells."}}),
        ("The Sixth Toe of the Shadow King", {"positions": [[2, 0]]}),
        ("The Sixth Toe of the Shadow King", {"tooltips": {"Smoke Screen +40%": "+40% Insight bonus to Concealment Percentage."}}),
        ("The Skull of the Horned King", {"positions": [[2, 0]]}),
        ("The Skull of the Horned King", {"tooltips": {"Enhanced Bloodrage": "Passively increases Constitution."}}),
        ("The Slayer of the Living", {"positions": [[2, 0]]}),
        ("The Slayer of the Living", {"tooltips": {"Revel in Blood (Magic)": "Every weapon strike deals 2d6 Force damage."}}),
        ("The Slime Father's Staff", {"positions": [[2, 0], [1, 1]]}),
        ("The Slime Father's Staff", {"tooltips": {"Legendary Slime": "Grants the wearer PRR and MRR."}}),
        ("The Slime Father's Staff", {"tooltips": {"Revel in Blood (Bludgeoning)": "On every hit: 16d6 Bludgeoning."}}),
        ("The Turmoil Within (level 13)", {"positions": [[1, 0]]}),
        ("The Turmoil Within (level 13)", {"tooltips": {"Attack Bonus +2": "+2 Insight bonus to attack rolls."}}),
        ("The Turmoil Within (level 23)", {"positions": [[1, 0]]}),
        ("The Turmoil Within (level 23)", {"tooltips": {"Attack Bonus +4": "+4 Insight bonus to attack rolls."}}),
        ("The Turmoil Within (level 24)", {"positions": [[1, 0]]}),
        ("The Turmoil Within (level 24)", {"tooltips": {"Attack Bonus +4": "+4 Insight bonus to attack rolls."}}),
        ("The Turmoil Within (level 25)", {"positions": [[3, 0]]}),
        ("The Turmoil Within (level 25)", {"tooltips": {"Attack Bonus +4": "+4 Insight bonus to attack rolls."}}),
        ("The Unbreakable Divinity", {"positions": [[2, 1]]}),
        ("The Unbreakable Divinity", {"tooltips": {"Temperance of Spirit": "+1 Quality Physical Resistance Rating for all wearers."}}),
        ("The Unspeakable Power", {"positions": [[4, 0]]}),
        ("The Unspeakable Power", {"tooltips": {"Legendary Ash": "Grants the wearer Magical Resistance Rating and Universal Spell Power."}}),
        ("The Volley's Aria", {"positions": [[1, 0]]}),
        ("The Volley's Aria", {"tooltips": {"Shadow Striker": "Passively grants +3% Enhancement Doublestrike and Doubleshot."}}),
        ("The Wide Open Sky", {"positions": [[3, 0]]}),
        ("The Wide Open Sky", {"tooltips": {"Soul Tear": "Grants the wearer Physical Resistance Rating and Healing Amplification."}}),
        ("Thorn Blade (level 10)", {"identity_revision": 739684}),
        ("Thorn Blade (level 10)", {"revision": 707096}),
        ("Thorn Blade (level 10)", {"positions": [[3, 0]]}),
        ("Thorn Blade (level 10)", {"tooltips": {"Critical Wounding 2": "Wearer gains 2 Constitution."}}),
        ("Thorn Blade (level 15)", {"identity_revision": 739685}),
        ("Thorn Blade (level 15)", {"revision": 707097}),
        ("Thorn Blade (level 15)", {"positions": [[3, 0]]}),
        ("Thorn Blade (level 15)", {"tooltips": {"Critical Wounding 2": "Wearer gains 2 Constitution."}}),
        ("Thorn Blade (level 15)", {"tooltips": {"Cursespewing": "Every hit grants the wearer +4 Morale."}}),
        ("Thorn Blade (level 20)", {"revision": 707098}),
        ("Thorn Blade (level 20)", {"identity_revision": 739686}),
        ("Thorn Blade (level 20)", {"positions": [[3, 0]]}),
        ("Thorn Blade (level 20)", {"tooltips": {"Critical Wounding 2": "Wearer gains Constitution."}}),
        ("Thorn Blade (level 25)", {"revision": 707099}),
        ("Thorn Blade (level 25)", {"identity_revision": 739687}),
        ("Thorn Blade (level 25)", {"positions": [[3, 0]]}),
        ("Thorn Blade (level 25)", {"tooltips": {"Critical Wounding 3": "Wearer gains Constitution."}}),
        ("Thorn Blade (level 25)", {"tooltips": {"Cursespewing": "Every hit grants the wearer +4 Morale."}}),
        ("Thorn Blade (level 30)", {"revision": 707100}),
        ("Thorn Blade (level 30)", {"positions": [[3, 0], [5, 1]]}),
        ("Thorn Blade (level 30)", {"tooltips": {"Critical Wounding 3": "Grants wearer Constitution."}}),
        ("Thorn Blade (level 30)", {"tooltips": {"Legendary Cursespewing": "Deals 1–6 damage."}}),
        ("Thorn Boots", {"positions": [[3, 0]]}),
        ("Thorn Boots", {"tooltips": {"Rough Hide +3": "+3 Natural Armor bonus."}}),
        ("Thunderstorm Crescent (level 17)", {"positions": [[1, 0]]}),
        ("Thunderstorm Crescent (level 17)", {"revision": 672978}),
        ("Thunderstorm Crescent (level 17)", {"tooltips": {"Voltaic": "Grants personal Electricity spell power."}}),
        ("Thunderstorm Crescent (level 22)", {"positions": [[1, 0]]}),
        ("Thunderstorm Crescent (level 22)", {"revision": 672979}),
        ("Thunderstorm Crescent (level 22)", {"tooltips": {"Voltaic": "Grants personal Electricity spell power."}}),
        ("Topaz of the Twelve", {"positions": [[2, 0]]}),
        ("Topaz of the Twelve", {"revision": 635561}),
        ("Topaz of the Twelve", {"prefix": ["Other spell — 1 Charges"]}),
        ("Topaz of the Twelve", {"caster_level": 15}),
        ("Topaz of the Twelve", {"charges": 2}),
        ("Topaz of the Twelve", {"recharge_per_day": 1}),
        ("Totemic Staff of Splinterskull", {"positions": [[2, 0]]}),
        ("Totemic Staff of Splinterskull", {"revision": 635575}),
        ("Totemic Staff of Splinterskull", {"prefix": ["Other spell — 1 Charges"]}),
        ("Totemic Staff of Splinterskull", {"caster_level": 6}),
        ("Totemic Staff of Splinterskull", {"charges": 4}),
        ("Totemic Staff of Splinterskull", {"recharge_per_day": 1}),
        ("Tower Shield of the Fallen Age", {"positions": [[0, 0]]}),
        ("Tower Shield of the Fallen Age", {"revision": 635580}),
        ("Tower Shield of the Fallen Age", {"type": "Small shields"}),
        ("Tower Shield of the Fallen Age", {"tooltips": {"Rough Hide +7": "+7 Primal bonus to natural armor on the wearer.", "Legendary Conditioning +20%": "While blocking, +20 hit points."}}),
        ("Tower Shield of the Fallen Age", {"tooltips": {"Rough Hide +7": "+7 Natural Armor bonus.", "Legendary Conditioning +20%": "+20% Legendary bonus to Maximum Hit Points."}}),
        ("Tower Shield of the Golden Age", {"positions": [[0, 0]]}),
        ("Tower Shield of the Golden Age", {"revision": 678601}),
        ("Tower Shield of the Golden Age", {"type": "Small shields"}),
        ("Tower Shield of the Golden Age", {"tooltips": {"Legendary Conditioning +20%": "While blocking, +20 hit points."}}),
        ("Trapsmith's Crossbow (level 14)", {"revision": 666385}),
        ("Trapsmith's Crossbow (level 14)", {"positions": [[1, 0]]}),
        ("Trapsmith's Crossbow (level 14)", {"prefix": ["Poison V"]}),
        ("Trapsmith's Crossbow (level 14)", {"tooltips": {"Poison IV": "Grants Poison Spell Power."}}),
        ("Trapsmith's Crossbow (level 14)", {"tooltips": {"Poison IV": "Does 1d4 Constitution damage on every hit."}}),
        ("Trapsmith's Crossbow (level 15)", {"revision": 666387}),
        ("Trapsmith's Crossbow (level 15)", {"positions": [[1, 0]]}),
        ("Trapsmith's Crossbow (level 15)", {"prefix": ["Poison IV"]}),
        ("Trapsmith's Crossbow (level 15)", {"tooltips": {"Poison V": "Grants Poison Spell Power."}}),
        ("Trapsmith's Crossbow (level 15)", {"tooltips": {"Poison V": "Does 1d4 Constitution damage on every hit."}}),
        ("Trapsmith's Crossbow (level 16)", {"revision": 666392}),
        ("Trapsmith's Crossbow (level 16)", {"positions": [[1, 0]]}),
        ("Trapsmith's Crossbow (level 16)", {"prefix": ["Poison VII"]}),
        ("Trapsmith's Crossbow (level 16)", {"tooltips": {"Poison V": "Grants Poison Spell Power."}}),
        ("Trapsmith's Crossbow (level 16)", {"tooltips": {"Poison V": "Deals ability damage on every hit."}}),
        ("Trapsmith's Crossbow (level 25)", {"revision": 666403}),
        ("Trapsmith's Crossbow (level 25)", {"positions": [[1, 0]]}),
        ("Trapsmith's Crossbow (level 25)", {"prefix": ["Poison V"]}),
        ("Trapsmith's Crossbow (level 25)", {"tooltips": {"Poison VII": "Grants Poison Spell Power."}}),
        ("Trapsmith's Crossbow (level 25)", {"tooltips": {"Poison VII": "Deals ability damage on every hit."}}),
        ("Trapsmith's Crossbow (level 26)", {"revision": 666404}),
        ("Trapsmith's Crossbow (level 26)", {"positions": [[1, 0]]}),
        ("Trapsmith's Crossbow (level 26)", {"prefix": ["Poison VII"]}),
        ("Trapsmith's Crossbow (level 26)", {"tooltips": {"Poison VIII": "Grants Poison Spell Power."}}),
        ("Trapsmith's Crossbow (level 26)", {"tooltips": {"Poison VIII": "Deals ability damage on every hit."}}),
        ("Trapsmith's Crossbow (level 27)", {"revision": 666403}),
        ("Trapsmith's Crossbow (level 27)", {"positions": [[1, 0]]}),
        ("Trapsmith's Crossbow (level 27)", {"prefix": ["Poison VII"]}),
        ("Trapsmith's Crossbow (level 27)", {"tooltips": {"Poison VIII": "Grants Poison Spell Power."}}),
        ("Trapsmith's Crossbow (level 27)", {"tooltips": {"Poison VIII": "Deals ability damage on every hit."}}),
        ("Treasure Hunter's Spyglass (level 4)", {"revision": 718912}),
        ("Treasure Hunter's Spyglass (level 4)", {"positions": [[1, 0]]}),
        ("Treasure Hunter's Spyglass (level 4)", {"caster_level": 1}),
        ("Treasure Hunter's Spyglass (level 4)", {"charges": 5}),
        ("Treasure Hunter's Spyglass (level 4)", {"recharge_per_day": 5}),
        ("Treasure Hunter's Spyglass (level 4)", {"tooltips": {"Detect Secret Doors \u2014 1 Charges": "Permanent detection."}}),
        ("Treasure Hunter's Spyglass (level 8)", {"revision": 718905}),
        ("Treasure Hunter's Spyglass (level 8)", {"positions": [[1, 0]]}),
        ("Treasure Hunter's Spyglass (level 8)", {"caster_level": 1}),
        ("Treasure Hunter's Spyglass (level 8)", {"charges": 5}),
        ("Treasure Hunter's Spyglass (level 8)", {"recharge_per_day": 5}),
        ("Treasure Hunter's Spyglass (level 8)", {"tooltips": {"Detect Secret Doors \u2014 1 Charges": "Permanent detection."}}),
        ("Tumbleweed", {"revision": 635626}),
        ("Tumbleweed", {"positions": [[1, 0]]}),
        ("Tumbleweed", {"tooltips": {"Attack Bonus +2": "Grants +2 Enhancement Accuracy."}}),
        ("Tumbleweed", {"prefix": ["Attack Bonus +3"]}),
        ("Twisted Talisman", {"revision": 635640}),
        ("Twisted Talisman", {"positions": [[1, 0]]}),
        ("Twisted Talisman", {"tooltips": {"Blood Sacrifice — 3 Charges (Recharged/Day:1)": "Passive 50 spell points."}}),
        ("Twisted Talisman", {"caster_level": 3}),
        ("Twisted Talisman", {"charges": 1}),
        ("Twisted Talisman", {"recharge_per_day": 3}),
        ("Twisted Talisman", {"prefix": ["Blood Sacrifice"]}),
        ("Wall of Wood (level 15)", {"revision": 635746}),
        ("Wall of Wood (level 15)", {"positions": [[5, 0]]}),
        ("Wall of Wood (level 15)", {"ml": 16}),
        ("Wall of Wood (level 15)", {"tooltips": {"DR 5/Slashing": "While blocking, reduces all damage."}}),
        ("Wall of Wood (level 15)", {"tooltips": {"DR 5/Slashing": "Bypasses enemy damage reduction on slashing attacks."}}),
        ("Wall of Wood (level 15)", {"prefix": ["Spellcasting Implement +12", "+4 Enhancement Bonus", "Shield Bashing +10%", "Natural Armor +5", "Healing Amplification +20", "Devotion +78", "DR 10/Slashing"]}),
        ("Wall of Wood (level 16)", {"revision": 635745}),
        ("Wall of Wood (level 16)", {"positions": [[5, 0]]}),
        ("Wall of Wood (level 16)", {"ml": 15}),
        ("Wall of Wood (level 16)", {"tooltips": {"DR 5/Slashing": "While blocking, reduces all damage."}}),
        ("Wall of Wood (level 16)", {"tooltips": {"DR 5/Slashing": "Bypasses enemy damage reduction on slashing attacks."}}),
        ("Wall of Wood (level 16)", {"prefix": ["Spellcasting Implement +15", "+5 Enhancement Bonus", "Shield Bashing +10%", "Natural Armor +5", "Healing Amplification +20", "Devotion +78", "DR 11/Slashing"]}),
        ("Wall of Wood (level 17)", {"revision": 635748}),
        ("Wall of Wood (level 17)", {"positions": [[5, 0]]}),
        ("Wall of Wood (level 17)", {"ml": 22}),
        ("Wall of Wood (level 17)", {"tooltips": {"DR 10/Slashing": "Reduces all damage while blocking."}}),
        ("Wall of Wood (level 17)", {"tooltips": {"DR 10/Slashing": "Bypasses enemy damage reduction with Slashing attacks."}}),
        ("Wall of Wood (level 17)", {"prefix": ["Spellcasting Implement +15", "+5 Enhancement Bonus", "Shield Bashing +10%", "Natural Armor +5", "Healing Amplification +40", "Devotion +84", "DR 11/Slashing"]}),
        ("Wall of Wood (level 22)", {"revision": 635747}),
        ("Wall of Wood (level 22)", {"positions": [[5, 0]]}),
        ("Wall of Wood (level 22)", {"ml": 17}),
        ("Wall of Wood (level 22)", {"tooltips": {"DR 10/Slashing": "Reduces all damage while blocking."}}),
        ("Wall of Wood (level 22)", {"tooltips": {"DR 10/Slashing": "Bypasses enemy damage reduction with Slashing attacks."}}),
        ("Wall of Wood (level 22)", {"prefix": ["Spellcasting Implement +18", "+6 Enhancement Bonus", "Shield Bashing +20%", "Natural Armor +6", "Healing Amplification +40", "Devotion +102", "DR 13/Slashing"]}),
        ("Wall of Wood (level 23)", {"revision": 635750}),
        ("Wall of Wood (level 23)", {"positions": [[5, 0]]}),
        ("Wall of Wood (level 23)", {"ml": 24}),
        ("Wall of Wood (level 23)", {"tooltips": {"DR 10/Slashing": "Reduces all damage while blocking."}}),
        ("Wall of Wood (level 23)", {"tooltips": {"DR 10/Slashing": "Bypasses enemy damage reduction with Slashing attacks."}}),
        ("Wall of Wood (level 23)", {"prefix": ["Spellcasting Implement +18", "+6 Enhancement Bonus", "Shield Bashing +20%", "Natural Armor +6", "Healing Amplification +60", "Devotion +108", "DR 13/Slashing"]}),
        ("Wall of Wood (level 24)", {"revision": 635749}),
        ("Wall of Wood (level 24)", {"positions": [[5, 0]]}),
        ("Wall of Wood (level 24)", {"ml": 23}),
        ("Wall of Wood (level 24)", {"tooltips": {"DR 15/Slashing": "Reduces all damage while blocking."}}),
        ("Wall of Wood (level 24)", {"tooltips": {"DR 15/Slashing": "Bypasses enemy damage reduction with Slashing attacks."}}),
        ("Wall of Wood (level 24)", {"prefix": ["Spellcasting Implement +21", "+7 Enhancement Bonus", "Shield Bashing +20%", "Natural Armor +6", "Healing Amplification +60", "Devotion +114", "DR 14/Slashing"]}),
        ("Weathered Targe", {"revision": 635790}),
        ("Weathered Targe", {"positions": [[5, 0]]}),
        ("Weathered Targe", {"printed_material": "Densewood"}),
        ("Weathered Targe", {"tooltips": {"Densewood": "Adds 21 hardness and 5 pounds."}}),
        ("Weathered Targe", {"type": "Large shields"}),
        ("Wither, the Venomous Voice", {"tooltips": {"Grip of Venom": "Adds passive Poison spell power."}}),
        ("Wither, the Venomous Voice", {"positions": [[3, 0]]}),
        ("Wolfinson's Monocular Enhancer", {"caster_level": 1}),
        ("Wolfinson's Monocular Enhancer", {"charges": 3}),
        ("Wolfinson's Monocular Enhancer", {"recharge_per_day": 3}),
        ("Wooden Prayer Beads", {"caster_level": 10}),
        ("Wooden Prayer Beads", {"recharge_per_day": 1}),
        ("Wooden Prayer Beads", {"prefix": ["Passive Bless"]}),
        ("Xachosian Eardweller", {"recharge_per_day": 3}),
        ("Xachosian Eardweller", {"charges": 1}),
        ("Xachosian Eardweller", {"caster_level": 17}),
        ("Xachosian Eardweller", {"prefix": ["Passive Spell Frenzy"]}),
        ("Alabaster of the Twelve", {"recharge_per_day": 3}),
        ("Alabaster of the Twelve", {"caster_level": 13}),
        ("Yogg-Ratha Plate", {"positions": [[0, 0]]}),
        ("Yogg-Ratha Plate", {"recharge_per_day": 1}),
        ("Epic Scorched Bracers", {"recharge_per_day": 1}),
        ("Epic Scorched Bracers", {"positions": [[0, 0], [1, 1], [2, 2], [4, 3]]}),
        ("Epic Scorched Bracers", {"tooltips": {"Combustion +111": "+111 Enhancement Fire Spell Power."}}),
        ("Slaver's Hand Crossbow", {"tooltips": {"Poison Burst": "1d10 Poison on every hit."}}),
        ("Slaver's Hand Crossbow", {"tooltips": {"Constitution Poison, Virulent": "+1 wearer Constitution."}}),
        ("Epic Diabolist's Robe", {"charges": 5}),
        ("Epic Diabolist's Robe", {"caster_level": 19}),
        ("Embrace of the Spider Queen", {"tooltips": {"Exceptional Fortification +10%": "+10% Enhancement."}}),
        ("Embrace of the Spider Queen", {"tooltips": {"DR 5/-": "Except Slashing."}}),
        ("Epic Marshreed Cloak", {"tooltips": {"Exceptional Nimble Skills +8": "+8 Search."}}),
        ("Epic Marshreed Cloak", {"caster_level": 5}),
        ("Epic Ring of Baphomet", {"tooltips": {"Curse of Foolishness": "+1 Wisdom."}}),
        ("Epic Ring of Baphomet", {"charges": 5}),
        ("Epic Barbette's Bracer", {"positions": [[0, 0]]}),
        ("Gilvaenor's Necklace", {"positions": [[0, 0]]}),
        ("Gloves of Forgotten Craft (level 12)", {"revision": 649350}),
        ("Gloves of Forgotten Craft (level 13)", {"revision": 649355}),
        ("Gloves of Forgotten Craft (level 14)", {"positions": [[0, 0]]}),
        ("Gloves of Forgotten Craft (level 23)", {"revision": 649354}),
        ("Gloves of Forgotten Craft (level 24)", {"positions": [[1, 0]]}),
        ("Gloves of Forgotten Craft (level 25)", {"revision": 649354}),
        ("Goggles of Insight", {"positions": [[1, 0]]}),
        ("Goggles of Perception", {"revision": 631180}),
        ("Greater Nimble Trinket", {"positions": [[0, 0]]}),
        ("Knight's Gauntlets", {"revision": 631182}),
        ("Lesser Nimble Trinket", {"positions": [[0, 0]]}),
        ("Nimble Trinket", {"positions": [[0, 0]]}),
        ("Obsidian of the Twelve", {"revision": 633780}),
        ("Obsidian of the Twelve", {"recharge_per_day": 2}),
        ("Page Regalia: Exiled Tactica", {"tooltips": {"Undying +270": "+270 Enhancement to maximum HP."}}),
        ("Purple Chiton Pouch", {"tooltips": {"Power in Pact +1": "+1 Enhancement to Imbue Dice."}}),
        ("Official Risia Ice Games Ice Skates", {"printed_minimum_level": 1}),
        ("Official Risia Ice Games Ice Skates", {"trigger": "on hit"}),
        ("Morgana's Belt", {"revision": 631671}),
        ("Needle, Quill-slinger", {"positions": [[2, 0]]}),
        ("Fists of Justice", {"tooltips": {"Attack Bonus +2": "+2 Insight to attack rolls."}}),
        ("Creation Forge Gauntlets", {"positions": [[0, 0]]}),
        ("Bold Trinket", {"tooltips": {"Damage Bonus +1": "+1 Insight to damage."}}),
        ("Brass Beaver", {"caster_level": 5}),
        ("Barbette's Bracers", {"positions": [[0, 0]]}),
        ("Corsair's Cufflinks", {"tooltips": {"Attack Bonus +1": "+1 Insight to attack rolls."}}),
        ("Battle Coin", {"recharge_per_day": 3}),
        ("Circle of Malevolence", {"charges": 5}),
        ("Legendary Madness of the Demon Lords", {"positions": [[1, 1], [2, 2]]}),
        ("Epic Eye of the Beholder", {"positions": [[1, 1], [2, 2]]}),
        ("Epic Eye of the Beholder", {"tooltips": {"Deathblock VII": "21% Equipment absorption."}}),
        ("Ring of Master Artifice (level 3)", {"recharge_per_day": 3}),
        ("Ring of Master Artifice (level 3)", {"revision": 650157}),
        ("Iron Cloak of the Wolf", {"positions": [[0, 1]]}),
        ("Iron Cloak of the Wolf", {"tooltips": {"Attack Bonus +2": "+2 Enhancement damage."}}),
        ("Circle of Hatred", {"charges": 5}),
        ("Circle of Hatred", {"recharge_per_day": 5}),
        ("Circle of Hatred", {"tooltips": {"Incite +20": "+30% universal threat."}}),
        ("Reflection of the Warblade", {"positions": [[1, 1], [4, 2]]}),
        ("Reflection of the Warblade", {"tooltips": {"Dripping with Magma": "Permanent Fire spell power."}}),
        ("Wolf Whistle", {"caster_level": 11}),
        ("Wolf Whistle", {"charges": 1}),
        ("Wolf Whistle", {"recharge_per_day": 1}),
        ("Wolf Whistle", {"prefix": ["Passive Charm Canine"]}),
        ("Wind Howler Mask", {"tooltips": {"Tendon Slice +11": "11% chance to slow for six seconds."}}),
        ("Wind Howler Mask", {"positions": [[2, 0]]}),
        ("Witchdoctor's Mantle", {"tooltips": {"Will Save +2": "+2 Resistance to all saves."}}),
        ("Witchdoctor's Mantle", {"printed_minimum_level": "1"}),
        ("Webs of the Drow Penitent", {"revision": 708331}),
        ("Webs of the Drow Penitent", {"positions": [[4, 0]]}),
        ("Webs of the Drow Penitent", {"race_excluded": "None"}),
        ("Webs of the Drow Penitent", {"tooltips": {"Enhanced Ki +1": "Passively regenerates Ki."}}),
        ("Webs of the Drow Penitent", {"tooltips": {"Enhanced Ki +1": "Increases Ki by 3 with each successful attack."}}),
        ("Volley, Arbalest of the Damned", {"revision": 666234}),
        ("Volley, Arbalest of the Damned", {"positions": [[1, 0], [4, 1]]}),
        ("Volley, Arbalest of the Damned", {"type": "Heavy Crossbows"}),
        ("Volley, Arbalest of the Damned", {"tooltips": {"Nightmares": "On every hit cast Phantasmal Killer.", "Blunted Ammunition": "Ammunition fired by this weapon deals blunt damage in addition to its other damage types."}}),
        ("Volley, Arbalest of the Damned", {"tooltips": {"Nightmares": "On hit deal 5d40 Force damage.", "Blunted Ammunition": "Ammunition fired by this weapon deals blunt damage in addition to its other damage types."}}),
        ("Volley, Arbalest of the Damned", {"tooltips": {"Nightmares": "On successful hits this weapon applies Mind Thrust to foes for 5d8 Force damage; Will vs Enchantments negates. On vorpal hits it applies a Phantasmal Killer spell effect.", "Blunted Ammunition": "All weapons gain extra blunt damage."}}),
        ("Visions of Precision", {"revision": 635729}),
        ("Visions of Precision", {"positions": [[0, 0]]}),
        ("Visions of Precision", {"prefix": [None, "Enhanced Ki +4"]}),
        ("Visions of Precision", {"tooltips": {"Enhanced Ki +3": "Passive Ki regeneration."}}),
        ("Vial of Slumberdust", {"revision": 635718}),
        ("Vial of Slumberdust", {"positions": [[3, 0]]}),
        ("Vial of Slumberdust", {"caster_level": 2}),
        ("Vial of Slumberdust", {"charges": 1}),
        ("Vial of Slumberdust", {"recharge_per_day": 1}),
        ("Vial of Slumberdust", {"prefix": ["Passive spell"]}),
        ("Vial of Slumberdust", {"tooltips": {"Sleep — 3 Charges": "Passive spell."}}),
        ("Vial of Slumberdust", {"printed_minimum_level": "1"}),
        ("Vile Blasphemy", {"revision": 739970}),
        ("Vile Blasphemy", {"positions": [[3, 0]]}),
        ("Vile Blasphemy", {"caster_level": 13}),
        ("Vile Blasphemy", {"charges": 3}),
        ("Vile Blasphemy", {"recharge_per_day": 3}),
        ("Vile Blasphemy", {"prefix": ["Passive spell"]}),
        ("Vile Blasphemy", {"tooltips": {"Power Drain — 1 Charges": "Passive spell."}}),
        ("Vile Blasphemy", {"identity_revision": 739969}),
        ("Vestments of Light", {"revision": 708510}),
        ("Vestments of Light", {"positions": [[1, 0]]}),
        ("Vestments of Light", {"caster_level": 3}),
        ("Vestments of Light", {"charges": 1}),
        ("Vestments of Light", {"recharge_per_day": 1}),
        ("Vestments of Light", {"prefix": ["Cure Serious Wounds"]}),
        ("Vestments of Light", {"tooltips": {"Cure Light Wounds — 3 Charges": "Passive healing."}}),
        ("Undying Gaze", {"revision": 635653}),
        ("Undying Gaze", {"positions": [[1, 0]]}),
        ("Undying Gaze", {"caster_level": 1}),
        ("Undying Gaze", {"charges": 3}),
        ("Undying Gaze", {"recharge_per_day": 3}),
        ("Undying Gaze", {"tooltips": {"Fear — 1 Charges": "Permanent Fear."}}),
        ("Tourney Armor", {"positions": [[3, 0]]}),
        ("Tourney Armor", {"revision": 635576}),
        ("Tourney Armor", {"identity_revision": 740931}),
        ("Tourney Armor", {"tooltips": {"DR 5/Adamantine": "Reduces all damage by 5."}}),
        ("Tourney Armor", {"race_excluded": "None"}),
        ("Tourney Armor", {"prefix": ["+5 Enhancement Bonus", "Sheltering +14", "Protection +5", "Parrying +2", "DR 5/Evil"]}),
        ("Token of the Proven", {"positions": [[1, 0]]}),
        ("Token of the Proven", {"revision": 635558}),
        ("Token of the Proven", {"prefix": ["Feather Falling"]}),
        ("Token of the Proven", {"caster_level": 3}),
        ("Token of the Proven", {"charges": 1}),
        ("Token of the Proven", {"recharge_per_day": 1}),
        ("Token of the Proven", {"tooltips": {"Feather Fall — 3 Charges": "Continuous Feather Falling."}}),
        ("The Repulsor Boots", {"positions": [[1, 0]]}),
        ("The Repulsor Boots", {"tooltips": {"Enhanced Jet Propulsion": "Passively increases movement speed by 30%."}}),
        ("Sly Gloves", {"race_required": "None"}),
        ("Sly Gloves", {"positions": [[0, 0]]}),
        ("Sly Gloves", {"tooltips": {"Attack Bonus +2": "+2 Enhancement to attack rolls."}}),
        ("Small Shard Trinket", {"printed_minimum_level": "1"}),
        ("Small Shard Trinket", {"tooltips": {"Cure Serious Wounds": "Twenty charges, replenishes daily."}}),
        ("Sir Squilliam V, Esq.", {"required_feat": "None"}),
        ("Silence of the Tasty Hams", {"printed_minimum_level": "1"}),
        ("Silence of the Tasty Hams", {"tooltips": {"Shadow Weapons": "Three charges per day."}}),
        ("Shard of Xoriat", {"positions": [[0, 0]]}),
        ("Shard of Xoriat", {"tooltips": {"Summon Xoriat Horror": "Caster level 3, twenty charges."}}),
        ("Shimmering Arrowhead", {"positions": [[1, 0]]}),
        ("Shimmering Arrowhead", {"tooltips": {"Attack Bonus +2": "+2 Enhancement bonus to attack rolls."}}),
        ("Rahl's Might", {"positions": [[4, 0]]}),
        ("Rahl's Might", {"tooltips": {"Improved Destruction": "On each critical hit, reduce wearer AC by 15."}}),
        ("Rahl's Might", {"tooltips": {"Hidden threat increase": "15% Enhancement melee threat."}}),
        ("Shadow Dragonplate Armor", {"positions": [[7, 0]]}),
        ("Shadow Dragonscale Armor", {"revision": 708437}),
        ("Shadow Dragonscale Armor", {"tooltips": {"Flawed Shadowscale Armor": "Shadow Guardian is fixed."}}),
        ("Shadow Dragonhide Armor", {"positions": [[7, 0]]}),
        ("Shadow Dragonhide Armor", {"tooltips": {"Shadow Phase": "Caster level 30, one charge per day."}}),
        ("Shadow Dragonhide Armor", {"tooltips": {"Flawed Shadowscale Armor": "All three upgrades are fixed effects."}}),
        ("Ruby Encrusted Gauntlets", {"revision": 634396}),
        ("Ruby Encrusted Gauntlets", {"tooltips": {"Radiance +73": "Fire Spell Power only."}}),
        ("Sacrificial Dagger", {"positions": [[1, 0], [2, 1], [4, 2], [5, 3]]}),
        ("Sacrificial Dagger", {"tooltips": {"Life Stealing": "Guaranteed on hit."}}),
        ("Epic Robe of Shadow (level 20)", {"tooltips": {"Void Lore VI": "6% Equipment critical chance for Negative Energy alone."}}),
        ("Epic Robe of Shadow (level 24)", {"positions": [[3, 0]]}),
        ("Epic Robe of Shadow (level 24)", {"revision": 722756}),
        ("Robe of Shadow (level 12)", {"tooltips": {"Void Lore IV": "4% Equipment critical chance for Negative Energy alone."}}),
        ("Robe of Shadow (level 16)", {"positions": [[3, 0]]}),
        ("Robe of Shadow (level 16)", {"revision": 722207}),
        ("Robe of Shadow (level 4)", {"tooltips": {"Void Lore II": "2% Equipment critical chance for Negative Energy alone."}}),
        ("Robe of Shadow (level 8)", {"positions": [[0, 0], [2, 1]]}),
        ("Robe of Shadow (level 8)", {"race_excluded": "None"}),
        ("Goggles of Intuition", {"tooltips": {"Sneak Attack Bonus +2": "+3 general damage."}}),
        ("Lenses of Opportunity", {"positions": [[0, 1]]}),
        ("Lenses of Opportunity", {"projection_scope": "Entire compound grant."}),
        ("Treason", {"positions": [[1, 0]]}),
        ("Treason", {"tooltips": {"Sneak Attack Bonus +3": "+4 hit and +6 damage on the base weapon."}}),
        ("Tharne's Goggles", {"positions": [[0, 0]]}),
        ("Tharne's Goggles", {"projection_scope": "Complete unconditional weapon damage grant."}),
        ("Wretched Twilight", {"positions": [[4, 0]]}),
        ("Wretched Twilight", {"projection_scope": "Complete hit and damage grant."}),
        ("Seal of House Avithoul", {"positions": [[2, 0], [1, 1]]}),
        ("Seal of House Avithoul", {"tooltips": {"Insightful Sneak Attack Bonus +3": "+3 Enhancement attack and +5 general damage."}}),
        ("Purging the Pantheon", {"revision": 634068}),
        ("Purging the Pantheon", {"tooltips": {"Quell": "Caster level 12, five uses per day."}}),
        ("Purging the Pantheon", {"prefix": ["Quell", "Fortification +100%", "Protection +5"]}),
        ("Purple Dragon Armor", {"linked_fortification": {"revision": 723726}}),
        ("Quorforged Docent of Battle", {"required_race": "any"}),
        ("Bluefire Necklace", {"prefix": ['Fire Shield — 3 Charges']}),
        ("Boneshard Flute", {"prefix": ['+2 Enhancement Bonus', 'Perform +8', None, 'Command Undead']}),
        ("Slave Master's Staff", {"tooltips": {"Elemental Resonance +70": "Universal spell power"}}),
        ("Blessed Goggles", {"recharge_per_day": 20}),
        ("Bouquet of Flowers", {"recharge_per_day": 20}),
        ("Bete Noir", {"recharge_per_day": 20}),
        ("Bracers of Spiderkind", {"recharge_per_day": 20}),
        ("Cape of the Roc", {"recharge_per_day": 8}),
        ("Brilliant Docent of the Dawn", {"caster_level": 7}),
        ("Bubble Belt", {"caster_level": 7}),
        ("Cloak of Faith", {"clicky_category": "Other clicky items"}),
        ("Corsair's Cap", {"caster_level": 99}),
        ("Crystal Prism", {"caster_level": 99}),
        ("Darkstorm Helm", {"caster_level": 99}),
        ("Deezil's Ornament", {"caster_level": 99}),
        ("Diabolist's Docent", {"caster_level": 99}),
        ("Disciple's Robe", {"caster_level": 2}),
        ("Draconic Necklace", {"charges": 2}),
        ("Elocator's Habiliment", {"recharge_per_day": 5}),
        ("Elocator's Habiliment", {"activation": "Passive Displacement"}),
        ("Emerald of the Twelve", {"caster_level": 99}),
        ("Epic Helm of Frost", {"caster_level": 99}),
        ("Epic Illusionist's Garb", {"caster_level": 99}),
        ("Epic Hellfire Crossbow", {"caster_level": 99}),
        ("Epic Mask of Tragedy", {"caster_level": 99}),
        ("Epic Morningstar of the Heretic", {"caster_level": 99}),
        ("Curative Cloak", {"clicky_category": "Other clicky items"}),
        ("Boneshard Flute", {"positions": [[2,0]]}),
        ("Belt of Braided Beards", {"caster_level": 3}),
        ("Bluefire Necklace", {"recharge_per_day": 1}),
        ("Purple Dragon Armor", {"positions": [[1, 0], [2, 1], [3, 2]]}),
        ("Purple Dragon Armor", {"tooltips": {"DR 5/-": "Reduces physical damage except Good attacks."}}),
        ("Poniard of Pain", {"positions": [[2, 0], [4, 1]]}),
        ("Poniard of Pain", {"tooltips": {"Freezing 4": "4d6 Cold damage on every hit."}}),
        ("Precision Lenses", {"positions": [[0, 0], [3, 1]]}),
        ("Precision Lenses", {"tooltips": {"Manslayer": "Slays any creature on an unconfirmed critical."}}),
        ("Polycurse Dagger", {"positions": [[3, 0], [5, 1]]}),
        ("Polycurse Dagger", {"tooltips": {"Corrosive Salt": "On every critical hit, deals 6d6 Acid damage."}}),
        ("Polycurse Dagger", {"tooltips": {"Deception": "+5 Enhancement sneak attack damage."}}),
        ("Epic Helm of the Red Dragon", {"revision": 632461}),
        ("Epic Helm of the Red Dragon", {"positions": [[3, 0]]}),
        ("Epic Helm of the Red Dragon", {"tooltips": {"Fire Shield (fire version)": "Caster level 7, three charges per day."}}),
        ("Epic Helm of the Red Dragon", {"prefix": ["Fire Shield (cold version)"]}),
        ("Perfected Helm of the Red Dragon", {"positions": [[0, 0], [3, 1]]}),
        ("Perfected Helm of the Red Dragon", {"tooltips": {"Fire Shield (fire version)": "Cold version, three charges."}}),
        ("Planar Lariat", {"positions": [[0, 0], [1, 1]]}),
        ("Planar Lariat", {"tooltips": {"Quality Shield +1": "+1 base shield bonus."}}),
        ("Official Kobold Union Buckle", {"positions": [[0, 0], [3, 1]]}),
        ("Palisade, the Ward of Karliath", {"tooltips": {"Legendary Conditioning +15%": "+15 hit points."}}),
        ("Palisade, the Ward of Karliath", {"positions": [[1, 0]]}),
        ("Noxious Embers", {"tooltips": {"Lesser Maximize": "Five charges per day on the base item."}}),
        ("Noxious Embers", {"positions": [[0, 0]]}),
        ("Null, the Darkness Without", {"positions": [[0, 0], [8, 8], [9, 9]]}),
        ("Null, the Darkness Without", {"tooltips": {"Nullification +145": "Off hand: +145 Equipment Negative and Poison Spell Power."}}),
        ("Null, the Darkness Without", {"tooltips": {"Healing Lore 21%": "Either hand: +21% Equipment Positive spell critical chance."}}),
        ("Null, the Darkness Without", {"tooltips": {"Spellcasting Implement +28": "Main hand only: +28 Implement Universal Spell Power."}}),
        ("Nicked Kama", {"tooltips": {"Tendon Slice +3": "On hit, 3% chance to slow for six seconds."}}),
        ("Nicked Kama", {"positions": [[3, 0], [2, 1]]}),
        ("Nightforge Armbands", {"positions": [[0, 0], [1, 1]]}),
        ("Nightforge Armbands", {"tooltips": {"Heroism": "Caster level 3, five charges."}}),
        ("Nether Grasps (level 16)", {"revision": 739838}),
        ("Nether Grasps (level 16)", {"positions": [[0, 0], [1, 1]]}),
        ("Nether Grasps (level 16)", {"tooltips": {"Diversion 20% (Insight)": "Reduces all threat."}}),
        ("Necklace of Contemplation", {"positions": [[1, 0], [2, 1]]}),
        ("Necklace of Contemplation", {"tooltips": {"Attack Bonus +1": "+1 Enhancement to attack rolls."}}),
        ("Mysterious Bauble", {"positions": [[0, 0], [1, 1]]}),
        ("Mysterious Bauble", {"tooltips": {"Major Mnemonic Aid": "Restores 600 Spell Points, three charges per day."}}),
        ("Mycelic Mauler", {"positions": [[1, 0], [3, 1], [2, 2], [4, 3]]}),
        ("Mycelic Mauler", {"tooltips": {"Corroding 7": "7d6 Acid on every hit."}}),
        ("Mycelic Mauler", {"tooltips": {"Staggering 45": "Knockdown with no Balance check."}}),
        ("Mycelic Mauler", {"tooltips": {"Crippling": "Always slows movement by half."}}),
        ("Mithral Cloak of the Wolf", {"positions": [[0, 0], [1, 1], [2, 2], [3, 3]]}),
        ("Mithral Cloak of the Wolf", {"tooltips": {"Diversion 20% (Insight)": "Reduces all threat by 20%."}}),
        ("Mummy Wrappings", {"positions": [[2, 0], [4, 1]]}),
        ("Mummy Wrappings", {"tooltips": {"Fearsome": "Inflicts fear when the wearer attacks."}}),
        ("Marilith Chain", {"positions": [[5, 1]]}),
        ("Marilith Chain", {"tooltips": {"DR 5/Good or Lawful": "Bypassed only by Good attacks."}}),
        ("Lenses of the Woodsman", {"positions": [[1, 0], [2, 1], [3, 2]]}),
        ("Lenses of the Woodsman", {"tooltips": {"Seeker +6": "Critical damage after multipliers."}}),
        ("Lenses of the Woodsman", {"tooltips": {"Woodsman's Guile": "The lenses alone grant +6 sneak attack damage."}}),
        ("Legendary Tower Shield of the Fallen Age", {"positions": [[2, 0], [3, 1]]}),
        ("Legendary Tower Shield of the Fallen Age", {"tooltips": {"Legendary Conditioning 20%": "+20 flat hit points."}}),
        ("Legendary Wind Howler Bracers", {"positions": [[0, 0], [5, 1]]}),
        ("Legendary Wind Howler Bracers", {"tooltips": {"Cyclonic Blast": "Caster level 20, one charge."}}),
        ("Legendary Sunken Radiance", {"positions": [[3, 0], [6, 1]]}),
        ("Legendary Sunken Radiance", {"tooltips": {"Sovereign Banishing": "Slays Outsiders at or below 3000 HP."}}),
        ("Legendary Sinister Handaxe", {"revision": 671299}),
        ("Legendary Sinister Handaxe", {"tooltips": {"Better Offhanded": "+2[W] in either hand."}}),
        ("Legendary Small Shield of the Fallen Age", {"tooltips": {"Rough Hide +14": "+14 Shield AC."}}),
        ("Legendary Small Shield of the Fallen Age", {"tooltips": {"Conditioning 10%": "+10 flat hit points."}}),
        ("Legendary Ring of Unbridled Might", {"positions": [[1, 0], [3, 1]]}),
        ("Legendary Ring of Unbridled Might", {"tooltips": {"Insightful Stunning +7": "All tactical DCs."}}),
        ("Legendary Severed Tentacle", {"positions": [[0, 0], [3, 1]]}),
        ("Legendary Severed Tentacle", {"tooltips": {"Raging Strength 3": "Always grants +3 Untyped Strength."}}),
        ("Legendary Ring of Prowess", {"positions": [[3, 0], [2, 1]]}),
        ("Legendary Ring of Prowess", {"tooltips": {"Melee Power +8": "+8 Competence Melee Power."}}),
        ("Legendary Precision Lenses", {"positions": [[0, 0], [3, 1]]}),
        ("Legendary Resplendant Fury", {"tooltips": {"Insightful Radiance +71": "Light Spell Power only."}}),
        ("Legendary Resplendant Fury", {"tooltips": {"Coalesced Flame": "Grants 50 permanent spell points."}}),
        ("Legendary Immaculate Globe", {"positions": [[1, 0], [2, 1]]}),
        ("Legendary Planar Lariat", {"tooltips": {"Quality Shield +3": "+3 Shield Armor Class."}}),
        ("Legendary Planar Lariat", {"positions": [[0, 0], [4, 1]]}),
        ("Legendary Flamewhip Belt", {"positions": [[1, 0], [2, 1]]}),
        ("Legendary Helm of the Red Dragon", {"positions": [[0, 0], [3, 1]]}),
        ("Legendary Helm of the Red Dragon", {"tooltips": {"Fire Shield (fire version)": "Cold version, caster level 9."}}),
        ("Legendary Dusk Heart", {"tooltips": {"Dusk": "10% incorporeal miss chance."}}),
        ("Legendary Dwarven Brawler's Wraps", {"positions": [[1, 0], [3, 1]]}),
        ("Legendary Dwarven Brawler's Wraps", {"tooltips": {"Glass Jaw Strike": "All attacks always knock down."}}),
        ("Legendary Drow Captain's Mask", {"revision": 710276}),
        ("Legendary Drow Captain's Mask", {"positions": [[0, 0], [1, 1], [3, 2]]}),
        ("Legendary Duergarcraft Buckler", {"tooltips": {"Legendary Conditioning": "+5 flat hit points."}}),
        ("Legendary Duergarcraft Buckler", {"positions": [[2, 0], [4, 1]]}),
        ("Legendary Book of Spirits", {"tooltips": {"Diversion +20%": "Reduces spell threat."}}),
        ("Legendary Book of Spirits", {"positions": [[0, 0], [1, 1], [3, 2]]}),
        ("Legendary Bracers of the Spider Queen", {"revision": 707260}),
        ("Legendary Bracers of the Spider Queen", {"tooltips": {"Efficient Metamagic - Empower II": "2 Enhancement."}}),
        ("Lantern of the Abyss", {"tooltips": {"Burning Glory 1": "Adds scaling damage on any spell."}}),
        ("Lantern of the Abyss", {"positions": [[0, 0], [2, 1], [3, 2]]}),
        ("Lash, the Arbalest of Arcs", {"tooltips": {"Lightning Lash": "15d6 Electric damage on hit."}}),
        ("Lash, the Arbalest of Arcs", {"tooltips": {"Legendary Armor-Piercing 5%": "Enhancement Fortification Bypass."}}),
        ("Keeper of the Crimson Covenant", {"revision": 722376}),
        ("Keeper of the Crimson Covenant", {"tooltips": {"Second Litany of the Crimson Covenant": "Heals the enemy."}}),
        ("Kelas' Volatile Mixture", {"positions": [[2, 0], [4, 1], [5, 2]]}),
        ("Kelas' Volatile Mixture", {"tooltips": {"The Golden Curse": "Grants 100 shielding."}}),
        ("Epic Quiver of Alacrity", {"tooltips": {"Stealth Strike": "Reduces melee threat."}}),
        ("Implement of the Deep Woods", {"tooltips": {"Lightning Lore VI": "6% critical chance."}}),
        ("Epic Locus of Vol", {"positions": [[1, 0], [3, 1]]}),
        ("Epic Docent of Shadow (level 20)", {"revision": 722713}),
        ("Epic Litany of the Dead", {"tooltips": {"Litany of the Dead II - Combat Bonus": "+4 attack only."}}),
        ("Docent of Shadow (level 4)", {"tooltips": {"Void Lore II": "Equipment critical chance to Negative Energy alone."}}),
        ("Docent of Shadow (level 16)", {"positions": [[3, 0]]}),
        ("Docent of Shadow (level 12)", {"positions": [[1, 0], [2, 1], [3, 2]]}),
        ("Epic Golden Guile", {"positions": [[0, 0], [1, 1], [2, 2], [3, 4]]}),
        ("Legendary Null Blade", {"revision": 719379}),
        ("Legendary Null Blade", {"tooltips": {"Unholy 7": "Damages Evil-aligned enemies."}}),
        ("Epic Seraphim", {"positions": [[0, 0], [1, 1], [4, 2]]}),
        ("Epic Seraphim", {"tooltips": {"Deathblock VII": "Immunity only."}}),
        ("Legendary Lantern of the Abyss", {"revision": 699721}),
        ("Legendary Mycelic Mauler", {"tooltips": {"Corroding 16": "Every hit deals 16d6 acid."}}),
        ("The Brass Admiral", {"artifact_tips": {"minor_artifact": True, "maximum_filigree_slots": 4}}),
        ("The Brass Admiral", {"tooltips": {"Tendon Slice 11": "11% chance for 6 seconds."}}),
        ("Brine Shaman's Staff", {"positions": [[0, 0], [1, 1], [4, 4], [7, 5]]}),
        ("Brine Shaman's Staff", {"tooltips": {"Gust of Wind": "Three per rest."}}),
        ("Epic Cavalry Plate (legacy) (level 24)", {"prefix": ["Upgradeable Tier 2", "+7 Enhancement Bonus"]}),
        ("Epic Cavalry Plate (legacy) (level 24)", {"positions": [[1, 0], [2, 1], [3, 2], [5, 4], [6, 5]]}),
        ("Esper, the Shadowblade", {"revision": 686434}),
        ("Esper, the Shadowblade", {"positions": [[0, 0], [1, 1], [2, 2], [3, 3], [4, 4], [5, 5]]}),
        ("Esper, the Shadowblade", {"tooltips": {"Constricting Nightmare": "-10 Physical Resistance only."}}),
        ("Restored Elfcraft Breastplate", {"armor_proficiency": "Medium Armor Proficiency"}),
        ("Restored Elfcraft Breastplate", {"tooltips": {"Spell Penetration III": "Third-level spells only."}}),
        ("Drow Captain's Mask", {"revision": 702010}),
        ("Legendary Tinder", {"tooltips": {"Legendary Magma Surge": "When enemies hit the wearer."}}),
        ("Legendary Twisted Missile", {"tooltips": {"Maiming 6": "6d8 Cold damage."}}),
        ("Legendary Twisted Missile", {"identity_revision": 724194}),
        ("Epic Cloak of Night (level 24)", {"revision": 738691}),
        ("Epic Cloak of Night (level 28)", {"positions": [[0, 0], [1, 1], [2, 2], [4, 3], [5, 4]]}),
        ("Epic Cape of the Roc", {"tooltips": {"Speed +30%": "30% attack speed."}}),
        ("Epic Smuggler's Gear", {"tooltips": {"Physical Sheltering +24": "Both PRR and MRR."}}),
        ("Epic Diabolist's Docent", {"body_armor_bonuses": {"Composite": 6}}),
        ("Infested Chainmail", {"positions": [[1, 0], [3, 1], [5, 2]]}),
        ("Epic Cloak of Night (level 20)", {"revision": 738685}),
        ("Cloak of Night (level 16)", {"tooltips": {"Nightmare Guard": "Always triggers."}}),
        ("Epic Infested Chainmail", {"revision": 708305}),
        ("Epic Infested Scalemail", {"identity_revision": 708305}),
        ("Epic Infested Chainmail", {"positions": [[1, 0], [3, 1], [4, 2], [6, 3]]}),
        ("Epic Infested Scalemail", {"tooltips": {"Sheltering +24": "Physical resistance only."}}),
        ("Amulet of the Brute", {"printed_minimum_level": "1"}),
        ("Amulet of the Brute", {"tooltips": {"Curse of Dullness": "Penalty to Wisdom."}}),
        ("+1 Starter Dagger", {"positions": [[2, 0]]}),
        ("+1 Starter Heavy Steel Shield", {"revision": 627670}),
        ("+1 Starter Heavy Wooden Shield", {"tooltips": {"Starter": "Can be fed to sentient jewels."}}),
        ("+1 Starter Greatsword", {"positions": [[1, 0]]}),
        ("+1 Starter Handwraps", {"weapon_group": "Slashing"}),
        ("+1 Starter Kama", {"tooltips": {"Starter": "Can be traded and crafted."}}),
        ("+1 Starter Rapier", {"positions": [[1, 0]]}),
        ("+1 Starter Scimitar", {"weapon_group": "Piercing"}),
        ("+1 Starter Shortsword", {"tooltips": {"Starter": "Can be fed to sentient jewels."}}),
        ("+1 Starter Longsword", {"positions": [[1, 0]]}),
        ("+1 Starter Quarterstaff", {"positions": [[2, 0]]}),
        ("Ember Great Axe", {"printed_minimum_level": "1"}),
        ("Ember Repeating Light Crossbow", {"printed_minimum_level": "1"}),
        ("Ember Shortbow", {"positions": [[1, 0]]}),
        ("Ember Sickle", {"tooltips": {"Starter": "Can be traded."}}),
        ("Rusty Great Axe", {"printed_minimum_level": "1"}),
        ("Rusty Rapier", {"printed_minimum_level": "1"}),
        ("Moldy Light Crossbow", {"positions": [[1, 0]]}),
        ("Moldy Quarterstaff", {"tooltips": {"Starter": "Can be traded."}}),
        ("Rusty Heavy Mace", {"positions": [[1, 0]]}),
        ("Rusty Longsword", {"tooltips": {"Starter": "Can be traded."}}),
        ("Ember Heavy Mace", {"printed_minimum_level": "1"}),
        ("Ember Longsword", {"positions": [[1, 0]]}),
        ("Ember Rapier", {"tooltips": {"Starter": "Can be traded."}}),
        ("Forgeblade", {"race": "None"}),
        ("Forgeblade", {"tooltips": {"True Law": "Deals 1d6 Lawful damage to all enemies."}}),
        ("Retribution", {"positions": [[3, 0]]}),
        ("Retribution", {"required_trait": "None"}),
        ("Retribution", {"tooltips": {"True Law": "Deals 1d6 Lawful damage to every target."}}),
        ("Sting", {"positions": [[2, 0]]}),
        ("Epic Sting", {"tooltips": {"Large Scorpion Poison": "Immediate second Constitution loss."}}),
        ("Envenomed Blade", {"tooltips": {"Deadly Spider Venom": "Fortitude negates Poison damage."}}),
        ("Turbulent Epee", {"tooltips": {"Treason": "Reduces all threat by 20%."}}),
        ("Tyrzza's Bane", {"required_trait": "Lawful"}),
        ("Tyrzza's Bane", {"tooltips": {"True Law": "Deals 1d6 Lawful damage."}}),
        ("Vivace, the Dreamcarver", {"positions": [[4, 0]]}),
        ("Bloody Bite", {"race": "None"}),
        ("Bloody Bite", {"damage_infobox": "[1d6]+3 Pierce, Magic"}),
        ("Bloody Bite", {"tooltips": {"Proficiency: Rapier": "Permanent rapier proficiency."}}),
    ):
        row = effects.armor_effect_hosts()[name]
        with TestCase().assertRaises(ValueError):
            effects.restore(owners[name], dict(row, **change), HM.load()["records"][name])


def test_sacred_turning_occurrences_reject_equal_hallowed_and_wrong_scope():
    from unittest import TestCase
    from src import wiki_armor_effects as effects, wiki_literal_grants as source

    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_text())}
    meta = HM.load()["records"]
    for name, (revision, printed, rank) in effects.SACRED_TURNING_OCCURRENCES.items():
        item, row = raw[name], effects.armor_effect_hosts()[name]
        if "literal_wiki_source" in item:
            # Exact Faith is restored before the independent Sacred armor owner.
            item = source.resolve_raw(item, meta)
        label = f"Sacred +{rank}"
        assert row["revision"] == revision and row["prefix"][printed] == label
        result = effects.restore(item, row, meta[name])
        assert result.count(dict(name="Turn Undead", type="Enhancement", value=str(rank))) == 1
        if "Chainmail Coif" in name:
            assert row["prefix"][printed - 1] == f"Hallowed +{rank}"
            assert item["affixes"] == [dict(name="Turning", type="Enhancement", value="3")]
        swapped = row["prefix"].copy()
        swapped[printed] = f"Hallowed +{rank}"
        for bad in (dict(row, prefix=swapped), dict(row, positions=[]),
                    dict(row, tooltips={**row["tooltips"], label: f"+{rank} Enhancement to maximum HD turned."})):
            # Re-sign the bad row to exercise semantic checks independently of the digest.
            signed = dict(item, armor_effect_source=effects.signature(bad, item["affixes"], item.get("affix_carrier_source")))
            with TestCase().assertRaises(ValueError):
                effects.restore(signed, bad, meta[name])

def test_tchurvul_touch_is_separate_from_the_wearer_curse():
    from unittest import TestCase
    from src import wiki_armor_effects as effects

    name = "Tchurvul's Kukri"
    owner = next(r for r in json.loads(Path(planner_items.RAW_PATH).read_text()) if r["name"] == name)
    row = effects.armor_effect_hosts()[name]
    meta = HM.load()["records"][name]
    curse, touch = "Curse of Repulsiveness", "Tchurvul's Touch"
    assert row["revision"] == 672534 and row["ml"] == 8 and row["wiki_type"] == "Kukri"
    assert row["prefix"] == ["+1 Enhancement Bonus", curse, "Melee Alacrity 10%", touch]
    assert row["positions"] == [[1, 0], [3, 1]] and owner["affixes"] == []
    assert effects.restore(owner, row, meta) == [dict(name=n, type="Bool", value=1) for n in (curse, touch)]
    for change in (dict(prefix=["+1 Enhancement Bonus", touch, "Melee Alacrity 10%", curse]),
                   dict(tooltips={curse: row["tooltips"][touch], touch: row["tooltips"][curse]}),
                   dict(tooltips={**row["tooltips"], touch: "5% chance for six seconds."})):
        with TestCase().assertRaises(ValueError):
            effects.restore(owner, dict(row, **change), meta)

def test_maximize_source_rank_is_separate_from_discount_and_engine_key():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    rows = effects.armor_effect_hosts()
    corrections = json.loads(effects.SHARD.with_name("item_value_corrections.json").read_text())
    for name, rank, discount in (("Plume of Adherence", "1", "2"),
                                 ("Legendary Defiled Reliquary Blessed Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Booming Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Burning Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Caustic Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Deathly Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Freezing Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Gleaming Sceptre", "2", "4"),
                                 ("Defiled Reliquary Blessed Sceptre", "1", "2"),
                                 ("Defiled Reliquary Booming Sceptre", "1", "2"),
                                 ("Defiled Reliquary Burning Sceptre", "1", "2"),
                                 ("Defiled Reliquary Caustic Sceptre", "1", "2"),
                                 ("Defiled Reliquary Deathly Sceptre", "1", "2"),
                                 ("Defiled Reliquary Freezing Sceptre", "1", "2"),
                                 ("Defiled Reliquary Gleaming Sceptre", "1", "2"),
                                 ("Defiled Reliquary Kinetic Sceptre", "1", "2"),
                                 ("Defiled Reliquary Mending Sceptre", "1", "2"),
                                 ("Defiled Reliquary Shocking Sceptre", "1", "2"),
                                 ("Legendary Defiled Reliquary Kinetic Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Mending Sceptre", "2", "4"),
                                 ("Legendary Defiled Reliquary Shocking Sceptre", "2", "4")):
        row = rows[name]
        corr, = corrections[name]
        assert effects._maximize_rank(row, corr) == dict(name=corr["name"], type="Enhancement", value=rank)
        assert str(row["discount_sp"]) == discount
        for changes in (dict(ml=0), dict(revision=0), dict(positions=[[9, 0]]), dict(discount_sp=6),
                        dict(url="/page/Item:Other"), dict(definition_revision=0),
                        dict(prefix=[*row["prefix"], row["prefix"][row["positions"][0][0]]])):
            with TestCase().assertRaises(ValueError):
                effects._maximize_rank(dict(row, **changes), corr)
        for changes in (dict(type="Insight"), dict(to="6"), dict(tooltip="Maximize III"), dict(wiki_url="")):
            with TestCase().assertRaises(ValueError):
                effects._maximize_rank(row, dict(corr, **changes))


def test_mad_brew_quicken_requires_exact_visible_rank_and_independent_ownership():
    import hashlib
    from unittest import TestCase
    from src import wiki_affix_carriers as c

    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    passive = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    occurrence = c.item_occurrence_hosts()
    for index, legend, rank, eq, ins, rev in (
            (5611, False, 1, 4, 2, 707241), (4699, True, 2, 13, 6, 711508)):
        item = raw[index]
        name = item["name"]
        assert name == ("Legendary Mad Brew Bottle" if legend else "Mad Brew Bottle")
        assert item["affixes"] == []
        row = (occurrence if legend else passive)[name]
        receipt = receipts[name]
        assert receipt["revid"] == rev

        def restore(changed_item, changed_row, changed_receipt):
            if not legend:
                return c.passive_item_carrier(changed_item, changed_receipt, changed_row)[1]
            # Even a modifier with a recomputed signature cannot change the source rule.
            payload = [changed_row, c.signature(name, changed_receipt),
                       changed_item["affixes"], changed_item["affix_carrier_source"]]
            token = hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            return c.restore_item_occurrences(dict(changed_item, occurrence_source=token),
                                              changed_receipt, changed_row)

        expected = [
            {"name": "Conjuration Focus", "type": "Equipment", "value": str(eq)},
            {"name": "Conjuration Focus", "type": "Insight", "value": str(ins)},
            {"name": "Efficient Metamagic - Quicken", "type": "Enhancement", "value": str(rank)},
        ]
        assert restore(item, row, receipt) == expected
        lines = "prefix" if legend else "lines"
        coords = "positions" if legend else "coordinates"
        mutations = (
            dict(row, **{lines: [*row[lines][:-1], "Efficient Metamagic - Quicken III"]}),
            dict(row, **{coords: [*row[coords][:-1], [2, 2, 1]]}),
            dict(row, metamagic_receipt={"discount_sp": rank + 1, "stated_bonus_type": None}),
            dict(row, metamagic_receipt={"discount_sp": rank, "stated_bonus_type": "Enhancement"}),
        )
        for changed in mutations:
            with TestCase().assertRaises(ValueError):
                restore(item, changed, receipt)
        with TestCase().assertRaises(ValueError):
            restore(dict(item, affixes=[expected[-1]]), row, receipt)
        with TestCase().assertRaises(ValueError):
            restore(item, row, dict(receipt, affixes=receipt["affixes"][::-1]))


def test_level_four_shadow_false_life_requires_exact_item_receipts():
    from unittest import TestCase
    from src import wiki_affix_carriers as carriers
    from src import wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    health = dict(name="False Life", type="Enhancement", value="5")
    for index, rev, race_field in ((1478,722708,"race_required"), (6623,722205,"race_excluded")):
        item = raw[index]
        name = item["name"]
        row = effects.armor_effect_hosts()[name]
        assert not item["affixes"] and row["revision"] == rev
        with_preceding = carriers.carrier_affixes(item)[1] if index == 1478 else effects.restore(item, row, metas[name])
        assert with_preceding == [dict(name="Negative Spell Power",type="Equipment",value="42"),
                                  dict(name="Negative Lore",type="Equipment",value="2"), health]
        def repair(change, tail=()):
            modified = dict(row, **change)
            residual = list(tail)
            signed = dict(item, affixes=residual, armor_effect_source=effects.signature(modified,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"Shadow False Life"):
                effects.restore(signed,modified,metas[name])
        for mismatch in ({"position":1},{"scope":"party"},{"hit_points":6},{"stated_bonus_type":"Insight"}):
            repair({"false_life_receipt":dict(row["false_life_receipt"],**mismatch)})
        repair({race_field:"Human"})
        repair({"positions":row["positions"][:-1]})
        repair({},[health])


def test_level_eight_shadow_false_life_does_not_claim_adjacent_clicky_or_reaper_effect():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    health = dict(name="False Life", type="Enhancement", value="10")
    for i, rev, field in ((1479,722709,"race_required"), (6624,722206,"race_excluded")):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev
        assert effects.restore(item,row,metas[name])==[dict(name="Negative Spell Power",type="Equipment",value="54"),
                                                     dict(name="Negative Lore",type="Equipment",value="3"),health]
        def reject(change, tail=()):
            mutated=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(mutated,residual,None))
            with TestCase().assertRaisesRegex(ValueError,"level-eight Shadow False Life"):
                effects.restore(resigned,mutated,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":11},{"stated_bonus_type":"Insight"},{"following":"Nightshield"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"positions":[[0,0],*row["positions"]]})
        reject({},[health])


def test_level_twelve_shadow_false_life_does_not_claim_adjacent_clicky_or_reaper_effect():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    health = dict(name="False Life", type="Enhancement", value="20")
    for i, rev, field in ((1476,730310,"race_required"), (6621,722207,"race_excluded")):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev
        expected=[dict(name="Negative Lore",type="Equipment",value="4"),health]
        if i==1476: expected=[dict(name="Negative Spell Power",type="Equipment",value="66"),*expected,dict(name="Necromancy Focus",type="Equipment",value="1")]
        assert effects.restore(item,row,metas[name])==expected
        def reject(change, tail=()):
            mutated=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(mutated,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"level-twelve Shadow False Life"):
                effects.restore(resigned,mutated,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":21},{"stated_bonus_type":"Insight"},{"following":"Nightshield"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"positions":[[0,0],*row["positions"]]})
        reject({},[health])


def test_level_sixteen_shadow_false_life_does_not_claim_adjacent_clicky_or_reaper_effect():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    health = dict(name="False Life", type="Enhancement", value="30")
    for i, rev, field in ((1477,722711,"race_required"), (6622,722754,"race_excluded")):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev
        expected=[dict(name="Negative Lore",type="Equipment",value="5"),health]
        assert effects.restore(item,row,metas[name])==expected
        def reject(change, tail=()):
            mutated=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(mutated,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"level-sixteen Shadow False Life"):
                effects.restore(resigned,mutated,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":31},{"stated_bonus_type":"Insight"},{"following":"Nightshield"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"positions":[[0,0],*row["positions"]]})
        reject({},[health])


def test_level_twenty_shadow_false_life_does_not_claim_adjacent_clicky_or_reaper_effect():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    health = dict(name="False Life", type="Enhancement", value="40")
    for i, rev, field in ((1954,722712,"race_required"), (2213,722756,"race_excluded")):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev
        expected=[dict(name="Negative Lore",type="Equipment",value="6"),health]
        assert effects.restore(item,row,metas[name])==expected
        def reject(change, tail=()):
            mutated=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(mutated,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"level-twenty Shadow False Life"):
                effects.restore(resigned,mutated,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":41},{"stated_bonus_type":"Insight"},{"following":"Nightshield"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"prefix":[*row["prefix"][:-2],*reversed(row["prefix"][-2:])]})
        reject({"positions":[[0,0],*row["positions"]]})
        reject({},[health])


def test_level_twenty_four_shadow_false_life_does_not_claim_adjacent_clicky_or_reaper_effect():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    health = dict(name="False Life", type="Enhancement", value="40")
    for i, rev, field in ((1955,722713,"race_required"), (2214,722757,"race_excluded")):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev
        expected=[dict(name="Negative Lore",type="Equipment",value="6"),health]
        assert effects.restore(item,row,metas[name])==expected
        def reject(change, tail=()):
            mutated=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(mutated,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"level-twenty-four Shadow False Life"):
                effects.restore(resigned,mutated,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":41},{"stated_bonus_type":"Insight"},{"following":"Nightshield"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"prefix":[*row["prefix"][:-2],*reversed(row["prefix"][-2:])]})
        reject({"positions":[[0,0],*row["positions"]]})
        reject({},[health])


def test_level_twenty_eight_shadow_false_life_keeps_independent_ordered_owners():
    from unittest import TestCase
    from src import wiki_armor_effects as effects, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    hp = dict(name="False Life", type="Enhancement", value="40")
    for i, rev, field, printed in ((1956,722202,"race_required",[1,2]), (2215,722758,"race_excluded",[1,2,4])):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        ordered=carriers.ordered_numeric_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev and ordered["printed_positions"]==printed
        assert effects.restore(item,row,metas[name])==[hp]
        legacy=dict(item,affixes=[hp]); legacy.pop("armor_effect_source")
        assert carriers.carrier_affixes(legacy)==carriers.carrier_affixes(item)
        def reject(change, tail=()):
            changed=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(changed,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"level-twenty-eight Shadow False Life"):
                effects.restore(resigned,changed,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":41},{"stated_bonus_type":"Insight"},{"following":"Boon of Undeath"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"positions":[[2,0],[3,1]]})
        reject({"prefix":[*row["prefix"][:-2],*reversed(row["prefix"][-2:])]})
        reject({},[hp])


def test_level_thirty_two_shadow_false_life_keeps_independent_ordered_owners():
    from unittest import TestCase
    from src import wiki_armor_effects as effects, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    hp = dict(name="False Life", type="Enhancement", value="40")
    for i, rev, field, printed in ((4048,722714,"race_required",[1,2]), (4954,722759,"race_excluded",[1,2,4])):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        ordered=carriers.ordered_numeric_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev and ordered["printed_positions"]==printed
        occurrence=carriers.item_occurrence_hosts().get(name)
        if i==4048:
            assert occurrence['positions']==[[4,2,1]] and item.get('occurrence_source')
        else:
            assert occurrence is None and 'occurrence_source' not in item
        assert effects.restore(item,row,metas[name])==[hp]
        legacy=dict(item,affixes=[hp]); legacy.pop("armor_effect_source")
        assert carriers.carrier_affixes(legacy)==carriers.carrier_affixes(item)
        def reject(change, tail=()):
            changed=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(changed,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"level-thirty-two Shadow False Life"):
                effects.restore(resigned,changed,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":41},{"stated_bonus_type":"Insight"},{"following":"Boon of Undeath"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"positions":[[2,0],[3,1]]})
        reject({"prefix":[*row["prefix"][:-2],*reversed(row["prefix"][-2:])]})
        reject({},[hp])


def test_level_thirty_six_shadow_false_life_keeps_independent_ordered_owners():
    from unittest import TestCase
    from src import wiki_armor_effects as effects, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    metas = HM.load()["records"]
    hp = dict(name="False Life", type="Enhancement", value="40")
    for i, rev, field, printed in ((4049,722204,"race_required",[1,2]), (4955,722760,"race_excluded",[1,2,4])):
        item=raw[i]; name=item["name"]; row=effects.armor_effect_hosts()[name]
        ordered=carriers.ordered_numeric_hosts()[name]
        assert not item["affixes"] and row["revision"]==rev and ordered["printed_positions"]==printed
        occurrence=carriers.item_occurrence_hosts().get(name)
        if i==4049:
            assert occurrence['positions']==[[4,2,1]] and item.get('occurrence_source')
        else:
            assert occurrence is None and 'occurrence_source' not in item
        assert effects.restore(item,row,metas[name])==[hp]
        legacy=dict(item,affixes=[hp]); legacy.pop("armor_effect_source")
        assert carriers.carrier_affixes(legacy)==carriers.carrier_affixes(item)
        def reject(change, tail=()):
            changed=dict(row,**change); residual=list(tail)
            resigned=dict(item,affixes=residual,armor_effect_source=effects.signature(changed,residual,item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError,"level-thirty-six Shadow False Life"):
                effects.restore(resigned,changed,metas[name])
        for change in ({"position":2},{"scope":"party"},{"hit_points":41},{"stated_bonus_type":"Insight"},{"following":"Boon of Undeath"}):
            reject({"false_life_receipt":dict(row["false_life_receipt"],**change)})
        reject({field:"Human"})
        reject({"positions":[[2,0],[3,1]]})
        reject({"prefix":[*row["prefix"][:-2],*reversed(row["prefix"][-2:])]})
        reject({},[hp])


def test_sourced_dream_visors_restore_only_spot_and_reject_resigned_drift():
    import hashlib
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    from src.wiki_literal_grants import resolve_raw
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    rows = c.item_occurrence_hosts()
    for i, ml, rank, value in ((1571, 12, 1, 10), (1572, 13, 1, 13), (1573, 14, 2, 15), (1574, 23, 3, 17), (1575, 24, 4, 20), (1576, 25, 5, 20)):
        item = resolve_raw(raw[i]); name = f"Dream Visor (level {ml})"
        row, receipt = rows[name], receipts[name]
        vision = dict(name="Dream Vision",type="Competence",value=str(rank))
        spot = dict(name="Spot",type="Competence",value=str(value))
        assert item["name"] == name and item["affixes"] == [vision]
        assert c.carrier_affixes(item) == (receipt["revid"],[vision,spot])
        resolved_item = dict(item, url=row["url"])
        del resolved_item["url_source"]
        assert c.carrier_affixes(resolved_item) == (receipt["revid"],[vision,spot])
        def reject(change=None, raw_change=None, receipt_change=None):
            altered = dict(row, **(change or {}))
            raw_item = dict(item, **(raw_change or {}))
            claimed = dict(receipt, **(receipt_change or {}))
            raw_item["occurrence_source"] = hashlib.sha256(json.dumps(
                [altered, c.signature(name,claimed), raw_item["affixes"], raw_item["affix_carrier_source"]],
                sort_keys=True,separators=(",",":")).encode()).hexdigest()
            with TestCase().assertRaisesRegex(ValueError,"changed (Dream Visor Spot source or ownership|item occurrence receipt)"):
                c.restore_item_occurrences(raw_item,claimed,altered)
        for field, wrong in (("scope","Triggered"),("bonus_type","Insight"),
                             ("skill","Search"),("position",0),("value",value+1),
                             ("color","Green"),("location","End chest")):
            reject({"spot_receipt":dict(row["spot_receipt"],**{field:wrong})})
        reject({"positions":[[0,0,1]]})
        reject({"prefix":list(reversed(row["prefix"]))})
        reject({"url":"/page/Item:Other"})
        reject({"ml":ml+1})
        reject({"revision":row["revision"]+1})
        reject(raw_change={"url_source":"unsupported"})
        reject(raw_change={"affixes":[vision,spot]})
        reject(raw_change={"affixes":[dict(vision,value=str(rank+1))]})
        reject(receipt_change={"affixes":[["Spot","Insight",value]]})


def test_siren_test_empower_separates_rendered_and_exported_positions():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw=json.loads(Path(planner_items.RAW_PATH).read_text())
    rows=c.ordered_numeric_hosts(); receipts=json.loads(c.SHARD.read_text())["records"]
    e=dict(name="Efficient Metamagic - Empower",type="Enhancement",value="2")
    for i,rev in ((6354,690547),(4876,690527)):
        item=raw[i]; name=item["name"]; row=rows[name]; receipt=receipts[name]
        token,values=c.ordered_numeric_carrier(item,receipt,row)
        assert token==item["affix_carrier_source"] and not item["affixes"]
        assert row["item_revision"]==rev and len(values)==4 and values[-1]==e
        for delta in ({"rendered_position":6}, {"normalized_position":5},
                      {"discount_sp":3}, {"stated_bonus_type":"Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError,"Siren Test Empower"):
                c.ordered_numeric_carrier(item,receipt,dict(row,metamagic_receipt=dict(row["metamagic_receipt"],**delta)))
        with TestCase().assertRaisesRegex(ValueError,"Siren Test Empower"):
            c.ordered_numeric_carrier(dict(item,affixes=[e]),receipt,row)


def test_cooling_mechanism_empower_preserves_independent_rune_arm_facts():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw=json.loads(Path(planner_items.RAW_PATH).read_text())
    rows=c.ordered_numeric_hosts(); receipts=json.loads(c.SHARD.read_text())["records"]
    e=dict(name="Efficient Metamagic - Empower",type="Enhancement",value="2")
    for i,rev,power,lore,focus in ((6355,690548,52,15,5),(4877,690529,76,22,10)):
        item=raw[i]; name=item["name"]; row=rows[name]; receipt=receipts[name]
        token,grants=c.ordered_numeric_carrier(item,receipt,row)
        assert token==item["affix_carrier_source"] and not item["affixes"] and row["item_revision"]==rev
        assert grants==[dict(name="Cold Spell Power",type="Insight",value=str(power)),
                        dict(name="Cold Lore",type="Equipment",value=str(lore)),
                        dict(name="Rune Arm Focus",type="Equipment",value=str(focus)),e]
        for delta in ({"rendered_position":6},{"normalized_position":5},{"discount_sp":3},
                      {"stated_bonus_type":"Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError,"Cooling Mechanism Empower"):
                c.ordered_numeric_carrier(item,receipt,dict(row,metamagic_receipt=dict(row["metamagic_receipt"],**delta)))
        with TestCase().assertRaisesRegex(ValueError,"Cooling Mechanism Empower"):
            c.ordered_numeric_carrier(dict(item,affixes=[e]),receipt,row)


def test_propulsion_module_empower_preserves_independent_rune_arm_facts():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw=json.loads(Path(planner_items.RAW_PATH).read_text())
    rows=c.ordered_numeric_hosts(); receipts=json.loads(c.SHARD.read_text())["records"]
    e=dict(name="Efficient Metamagic - Empower",type="Enhancement",value="2")
    for i,rev,power,lore,focus in ((6356,690549,52,15,5),(4878,690530,76,22,10)):
        item=raw[i]; name=item["name"]; row=rows[name]; receipt=receipts[name]
        token,grants=c.ordered_numeric_carrier(item,receipt,row)
        assert token==item["affix_carrier_source"] and not item["affixes"] and row["item_revision"]==rev
        assert grants==[dict(name="Fire Spell Power",type="Insight",value=str(power)),
                        dict(name="Fire Lore",type="Equipment",value=str(lore)),
                        dict(name="Rune Arm Focus",type="Equipment",value=str(focus)),e]
        for delta in ({"rendered_position":6},{"normalized_position":5},{"discount_sp":3},
                      {"stated_bonus_type":"Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError,"Propulsion Module Empower"):
                c.ordered_numeric_carrier(item,receipt,dict(row,metamagic_receipt=dict(row["metamagic_receipt"],**delta)))
        with TestCase().assertRaisesRegex(ValueError,"Propulsion Module Empower"):
            c.ordered_numeric_carrier(dict(item,affixes=[e]),receipt,row)


def test_discharge_system_empower_preserves_independent_rune_arm_facts():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw=json.loads(Path(planner_items.RAW_PATH).read_text())
    rows=c.ordered_numeric_hosts(); receipts=json.loads(c.SHARD.read_text())["records"]
    e=dict(name="Efficient Metamagic - Empower",type="Enhancement",value="2")
    for i,rev,power,lore,focus in ((6357,690550,52,15,5),(4879,690531,76,22,10)):
        item=raw[i]; name=item["name"]; row=rows[name]; receipt=receipts[name]
        token,grants=c.ordered_numeric_carrier(item,receipt,row)
        assert token==item["affix_carrier_source"] and not item["affixes"] and row["item_revision"]==rev
        assert grants==[dict(name="Electric Spell Power",type="Insight",value=str(power)),
                        dict(name="Lightning Lore",type="Equipment",value=str(lore)),
                        dict(name="Rune Arm Focus",type="Equipment",value=str(focus)),e]
        for delta in ({"rendered_position":6},{"normalized_position":5},{"discount_sp":3},
                      {"stated_bonus_type":"Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError,"Discharge System Empower"):
                c.ordered_numeric_carrier(item,receipt,dict(row,metamagic_receipt=dict(row["metamagic_receipt"],**delta)))
        with TestCase().assertRaisesRegex(ValueError,"Discharge System Empower"):
            c.ordered_numeric_carrier(dict(item,affixes=[e]),receipt,row)


def test_byproduct_disposal_empower_preserves_independent_rune_arm_facts():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw=json.loads(Path(planner_items.RAW_PATH).read_text())
    rows=c.ordered_numeric_hosts(); receipts=json.loads(c.SHARD.read_text())["records"]
    e=dict(name="Efficient Metamagic - Empower",type="Enhancement",value="2")
    for i,rev,power,lore,focus in ((6358,690551,52,15,5),(4880,690532,76,22,10)):
        item=raw[i]; name=item["name"]; row=rows[name]; receipt=receipts[name]
        token,grants=c.ordered_numeric_carrier(item,receipt,row)
        assert token==item["affix_carrier_source"] and not item["affixes"] and row["item_revision"]==rev
        assert grants==[dict(name="Acid Spell Power",type="Insight",value=str(power)),
                        dict(name="Acid Lore",type="Equipment",value=str(lore)),
                        dict(name="Rune Arm Focus",type="Equipment",value=str(focus)),e]
        for delta in ({"rendered_position":6},{"normalized_position":5},{"discount_sp":3},
                      {"stated_bonus_type":"Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError,"Byproduct Disposal Empower"):
                c.ordered_numeric_carrier(item,receipt,dict(row,metamagic_receipt=dict(row["metamagic_receipt"],**delta)))
        with TestCase().assertRaisesRegex(ValueError,"Byproduct Disposal Empower"):
            c.ordered_numeric_carrier(dict(item,affixes=[e]),receipt,row)


def test_impact_redistributor_empower_preserves_independent_rune_arm_facts():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw=json.loads(Path(planner_items.RAW_PATH).read_text())
    rows=c.ordered_numeric_hosts(); receipts=json.loads(c.SHARD.read_text())["records"]
    e=dict(name="Efficient Metamagic - Empower",type="Enhancement",value="2")
    for i,rev,power,lore,focus in ((6359,690552,52,15,5),(4881,690533,76,22,10)):
        item=raw[i]; name=item["name"]; row=rows[name]; receipt=receipts[name]
        token,grants=c.ordered_numeric_carrier(item,receipt,row)
        assert token==item["affix_carrier_source"] and not item["affixes"] and row["item_revision"]==rev
        assert grants==[dict(name="Force Spell Power",type="Insight",value=str(power)),
                        dict(name="Kinetic Lore",type="Equipment",value=str(lore)),
                        dict(name="Rune Arm Focus",type="Equipment",value=str(focus)),e]
        for delta in ({"rendered_position":6},{"normalized_position":5},{"discount_sp":3},
                      {"stated_bonus_type":"Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError,"Impact Redistributor Empower"):
                c.ordered_numeric_carrier(item,receipt,dict(row,metamagic_receipt=dict(row["metamagic_receipt"],**delta)))
        with TestCase().assertRaisesRegex(ValueError,"Impact Redistributor Empower"):
            c.ordered_numeric_carrier(dict(item,affixes=[e]),receipt,row)


def test_flash_transferal_empower_preserves_independent_rune_arm_facts():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw=json.loads(Path(planner_items.RAW_PATH).read_text())
    rows=c.ordered_numeric_hosts(); receipts=json.loads(c.SHARD.read_text())["records"]
    e=dict(name="Efficient Metamagic - Empower",type="Enhancement",value="2")
    for i,rev,power,lore,focus in ((6360,690553,52,15,5),(4882,690534,76,22,10)):
        item=raw[i]; name=item["name"]; row=rows[name]; receipt=receipts[name]
        token,grants=c.ordered_numeric_carrier(item,receipt,row)
        assert token==item["affix_carrier_source"] and not item["affixes"] and row["item_revision"]==rev
        assert grants==[dict(name="Radiance",type="Insight",value=str(power)),
                        dict(name="Radiance Lore",type="Equipment",value=str(lore)),
                        dict(name="Rune Arm Focus",type="Equipment",value=str(focus)),e]
        for delta in ({"rendered_position":6},{"normalized_position":5},{"discount_sp":3},
                      {"stated_bonus_type":"Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError,"Flash Transferal Empower"):
                c.ordered_numeric_carrier(item,receipt,dict(row,metamagic_receipt=dict(row["metamagic_receipt"],**delta)))
        with TestCase().assertRaisesRegex(ValueError,"Flash Transferal Empower"):
            c.ordered_numeric_carrier(dict(item,affixes=[e]),receipt,row)


def test_fixed_empower_migration_owns_exact_ranks_and_preserves_adjacent_grants():
    from unittest import TestCase
    from src import wiki_affix_carriers as c, wiki_armor_effects as armor
    from src.wiki_literal_grants import resolve_raw
    raw = [resolve_raw(r) for r in json.loads(Path(planner_items.RAW_PATH).read_text())]
    receipts = json.loads(c.SHARD.read_text())["records"]
    numeric = c.ordered_numeric_hosts()
    passive = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    occurrence = c.item_occurrence_hosts()
    armor_rows = armor.armor_effect_hosts()
    meta = HM.load()["records"]
    family = (
        (408, 690948, 690948, 2, "2", "occurrence", ["Enhancement Bonus (Weapon)", "Single-Mindedness"]),
        (612, 707256, 707256, 2, "1", "occurrence", ["Necromancy Focus", "Necromancy Focus"]),
        (687, 685051, 685051, 0, "1", "occurrence", []),
        (2208, 690520, 690520, 3, "2", "passive", ["Cold Spell Power", "Cold Spell Power", "Evocation Focus"]),
        (2858, 685181, 685181, 0, "1", "passive", ["Potency", "Mystic Diversion"]),
        (3685, 723038, 723038, 2, "2", "armor", ["Necromancy Focus", "Necromancy Focus"]),
        (3707, 685282, 685282, 0, "2", "occurrence", []),
        (4372, 710245, 710245, 0, "2", "passive", ["Potency", "Mystic Diversion"]),
        (4932, 632761, 632761, 2, "2", "numeric", ["Wizardry", "Spell Resistance"]),
        (4949, 690541, 690541, 3, "2", "passive", ["Cold Spell Power", "Cold Spell Power", "Evocation Focus"]),
        (6543, 634268, 634268, 0, "2", "passive", ["Wizardry", "Spell Resistance"]),
        (6585, 690560, 690560, 3, "1", "passive", ["Cold Spell Power", "Cold Spell Power", "Evocation Focus"]),
        (7711, 689876, 689876, 4, "2", "armor", ["Orb Bonus", "Mystic Diversion", "Spell Focus Mastery", "Illusory Death"]),
        (7726, 690667, 690667, 4, "2", "armor", ["Orb Bonus", "Mystic Diversion", "Spell Focus Mastery", "Illusory Death"]),
    )
    for idx, rev, effect_rev, pos, rank, owner, neighbor_names in family:
        item = raw[idx]; name = item["name"]
        grant = dict(name="Efficient Metamagic - Empower", type="Enhancement", value=rank)
        assert grant not in item["affixes"]
        output_rev, restored = (c.carrier_affixes(item) if "affix_carrier_source" in item
                                else c.armor_effect_affixes(item))
        assert output_rev == rev and restored[pos] == grant and restored.count(grant) == 1, name
        assert [a["name"] for a in restored if a != grant] == neighbor_names, name
        if owner == "armor":
            row = armor_rows[name]
            assert row["revision"] == effect_rev
            def validate(changed):
                resigned = dict(item, armor_effect_source=armor.signature(changed, item["affixes"], item.get("affix_carrier_source")))
                armor.restore(resigned, changed, meta[name])
        else:
            row = {"numeric":numeric, "passive":passive, "occurrence":occurrence}[owner][name]
            fn = {"numeric":c.ordered_numeric_carrier, "passive":c.passive_item_carrier, "occurrence":c.restore_item_occurrences}[owner]
            def validate(changed):
                tested = item
                if owner == "occurrence":
                    digest = hashlib.sha256(json.dumps(
                        [changed, c.signature(name, receipts[name]), item["affixes"], item["affix_carrier_source"]],
                        sort_keys=True, separators=(",", ":")).encode()).hexdigest()
                    tested = dict(item, occurrence_source=digest)
                fn(tested, receipts[name], changed)
        for change in ({"position": 99}, {"discount_sp": 99}, {"stated_bonus_type": "Enhancement"}):
            with TestCase().assertRaisesRegex(ValueError, "Empower"):
                validate(dict(row, metamagic_receipt=dict(row["metamagic_receipt"], **change)))


def test_fixed_empower_healing_source_binds_thirteen_exact_placements():
    from unittest import TestCase
    from src import wiki_affix_carriers as c, wiki_armor_effects as armor
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    meta = HM.load()["records"]
    numeric = c.ordered_numeric_hosts()
    passive = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    armor_rows = armor.armor_effect_hosts()
    for i, rank, p, owner in (
        (537, "2", 0, "passive"), (642, "2", 2, "passive"), (1279, "1", 2, "passive"),
        (1822, "2", 6, "numeric"), (3124, "1", 3, "numeric"), (3606, "2", 6, "numeric"),
        (3963, "2", 1, "passive"), (4500, "2", 3, "numeric"), (4692, "2", 2, "numeric"),
        (5127, "2", 0, "armor"), (5546, "2", 2, "numeric"), (7055, "1", 1, "armor"),
        (7296, "2", 6, "armor"),
    ):
        item = raw[i]
        n = item["name"]
        assert not item["affixes"], n
        _, out = c.carrier_affixes(item) if "affix_carrier_source" in item else c.armor_effect_affixes(item)
        e = dict(name="Efficient Metamagic - Empower Healing", type="Enhancement", value=rank)
        assert out[p:p+1] == [e] and out.count(e) == 1, (n, out)
        if owner == "armor":
            row = armor_rows[n]
            def validate(changed):
                signed = dict(item, armor_effect_source=armor.signature(changed, item["affixes"], item.get("affix_carrier_source")))
                armor.restore(signed, changed, meta[n])
        else:
            row = (numeric if owner=="numeric" else passive)[n]
            validator = c.ordered_numeric_carrier if owner=="numeric" else c.passive_item_carrier
            def validate(changed):
                validator(item, receipts[n], changed)
        key = "discount_receipt" if "discount_receipt" in row else "metamagic_receipt"
        with TestCase().assertRaisesRegex(ValueError, "Empower Healing"):
            validate(dict(row, **{key: dict(row[key], discount_sp=99)}))


def test_blurfingered_maximize_source_checks_keep_neighboring_effects():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    for i, rank, div, rev in ((527, "1", "9", 628649), (3650, "2", "20", 631849)):
        item = raw[i]
        n = item["name"]
        row = rows[n]
        exact = [dict(name="Lesser Displacement", type="Bool", value=1),
                 dict(name="Efficient Metamagic - Maximize", type="Enhancement", value=rank),
                 dict(name="Mystic Diversion", type="Enhancement", value=div)]
        assert not item["affixes"] and c.carrier_affixes(item)[1] == exact
        assert row["item_revision"] == rev
        for changes in ({"position": 1}, {"rules_revision": 0}, {"rank": 0},
                        {"discount_sp": 3}, {"stated_bonus_type": "Enhancement"}):
            altered = dict(row, metamagic_receipt=dict(row["metamagic_receipt"], **changes))
            with TestCase().assertRaisesRegex(ValueError, "Blurfingered Maximize"):
                c.passive_item_carrier(item, receipts[n], altered)
        with TestCase().assertRaisesRegex(ValueError, "Blurfingered Maximize"):
            c.passive_item_carrier(dict(item, affixes=[exact[1]]), receipts[n], row)


def test_artblade_maximize_source_leaves_creeping_dust_and_sheltering_intact():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    for i, rank, dust, mrr, prr, rev in ((3194, "1", "87", "17", "8", 685230),
                                        (4541, "2", "156", "37", "18", 685368)):
        from src.wiki_literal_grants import resolve_raw
        item = resolve_raw(raw[i])
        n = item["name"]
        row = rows[n]
        exact = [dict(name="Power of Creeping Dust", type="Equipment", value=dust),
                 dict(name="Magical Sheltering", type="Enhancement", value=mrr),
                 dict(name="Physical Sheltering", type="Insight", value=prr),
                 dict(name="Efficient Metamagic - Maximize", type="Enhancement", value=rank)]
        assert item["affixes"] == exact[:1] and c.carrier_affixes(item)[1] == exact
        assert row["item_revision"] == rev
        for changes in ({"position": 2}, {"rules_revision": 0}, {"rank": 0},
                        {"discount_sp": 3}, {"stated_bonus_type": "Enhancement"}):
            altered = dict(row, metamagic_receipt=dict(row["metamagic_receipt"], **changes))
            with TestCase().assertRaisesRegex(ValueError, "Artblade Maximize"):
                c.passive_item_carrier(item, receipts[n], altered)
        with TestCase().assertRaisesRegex(ValueError, "Artblade Maximize"):
            c.passive_item_carrier(dict(item, affixes=[exact[0], exact[-1]]), receipts[n], row)


def test_red_abishai_maximize_source_binds_exact_host_without_changing_fire_stats():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    for i, rank, rev in ((6571, "1", 690559), (2205, "2", 690519), (4945, "2", 690540)):
        item = raw[i]
        n = item["name"]
        row = rows[n]
        exact = [dict(name=k,type=t,value=str(v)) for k,t,v in receipts[n]["affixes"]]
        exact.append(dict(name="Efficient Metamagic - Maximize", type="Enhancement", value=rank))
        assert not item["affixes"] and c.carrier_affixes(item)[1] == exact
        assert row["item_revision"] == rev
        for changes in ({"position": 2}, {"rules_revision": 0}, {"rank": 0},
                        {"discount_sp": 3}, {"stated_bonus_type": "Enhancement"}):
            altered = dict(row, metamagic_receipt=dict(row["metamagic_receipt"], **changes))
            with TestCase().assertRaisesRegex(ValueError, "Red Abishai Maximize"):
                c.passive_item_carrier(item, receipts[n], altered)
        with TestCase().assertRaisesRegex(ValueError, "Red Abishai Maximize"):
            c.passive_item_carrier(dict(item, affixes=[exact[-1]]), receipts[n], row)


def test_mantle_maximize_rejects_changed_binding_and_duplicate_raw_owner():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    from src.wiki_literal_grants import resolve_raw
    item = resolve_raw(json.loads(Path(planner_items.RAW_PATH).read_text())[5679])
    n = item["name"]
    assert n == "Mantle of the Deep"
    row = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"][n]
    receipt = json.loads(c.SHARD.read_text())["records"][n]
    for changed in ({"rank": 1}, {"position": 1}, {"discount_sp": 2},
                    {"rules_revision": 690655}, {"stated_bonus_type": "Enhancement"}):
        with TestCase().assertRaisesRegex(ValueError, "Mantle Maximize"):
            c.passive_item_carrier(item, receipt, dict(row, metamagic_receipt=dict(row["metamagic_receipt"], **changed)))
    grant = c.carrier_affixes(item)[1][0]
    with TestCase().assertRaisesRegex(ValueError, "Mantle Maximize"):
        c.passive_item_carrier(dict(item, affixes=[grant, *item["affixes"]]), receipt, row)


def test_legacy_cove_daggers_pin_passive_maximize_and_separate_clicky():
    from unittest import TestCase
    from src import wiki_affix_carriers as c
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    rows = json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"]
    receipts = json.loads(c.SHARD.read_text())["records"]
    for i, ml, rev in ((2151, 20, 742544), (2152, 24, 742545)):
        from src.wiki_literal_grants import resolve_raw
        item = resolve_raw(raw[i])
        n = f"Epic Ornamented Dagger (legacy) (level {ml})"
        assert item["name"] == n and rows[n]["item_revision"] == rev
        row = rows[n]
        rebuilt = c.carrier_affixes(item)[1]
        for change in ({"separate_clicky_charges": 2}, {"position": 6},
                       {"discount_sp": 2}, {"stated_bonus_type": "Enhancement"}):
            altered = dict(row, metamagic_receipt=dict(row["metamagic_receipt"], **change))
            with TestCase().assertRaisesRegex(ValueError, "legacy Cove Maximize"):
                c.passive_item_carrier(item, receipts[n], altered)
        with TestCase().assertRaisesRegex(ValueError, "legacy Cove Maximize"):
            c.passive_item_carrier(dict(item, affixes=[rebuilt[4], *item["affixes"]]), receipts[n], row)



def _assert_fixed_followon_placements(*, include_armor):
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_affix_carriers as c, wiki_armor_effects as effects

    evidence = (
        (593, 'Bracers of Twisting Shade (level 18)', 'ordered_numeric_category_rows', (('Seeker', 'Exceptional', '3'),)),
        (594, 'Bracers of Twisting Shade (level 23)', 'ordered_numeric_category_rows', (('Seeker', 'Exceptional', '4'),)),
        (595, 'Bracers of Twisting Shade (level 24)', 'ordered_numeric_category_rows', (('Seeker', 'Exceptional', '4'),)),
        (596, 'Bracers of Twisting Shade (level 25)', 'ordered_numeric_category_rows', (('Seeker', 'Exceptional', '5'),)),
        (1680, 'Dusk Lenses', 'passive_item_prefix_rows', (('Efficient Metamagic - Empower', 'Enhancement', '2'), ('Efficient Metamagic - Maximize', 'Enhancement', '1'))),
        (1694, 'Dynamistic Quiver', 'armor_effect_prefixes', (('Ranged Power', 'Enhancement', '2'),)),
        (1970, 'Epic Dynamistic Quiver', 'armor_effect_prefixes', (('Ranged Power', 'Enhancement', '4'),)),
        (2254, "Epic Shaman's Beads", 'item_occurrence_prefixes', (('Efficient Metamagic - Maximize', 'Enhancement', '2'),)),
        (2390, 'Epic Vulkoorim Dervish Robe', 'item_occurrence_prefixes', (('Efficient Metamagic - Maximize', 'Enhancement', '2'),)),
        (2891, 'Gloves of the Glacier', 'armor_effect_prefixes', (('Efficient Metamagic - Maximize', 'Enhancement', '2'), ('Efficient Metamagic - Extend', 'Enhancement', '2'))),
        (3012, 'Greater Cunning Trinket', 'item_occurrence_prefixes', (('Efficient Metamagic - Maximize', 'Enhancement', '1'),)),
        (4156, 'Legendary Dusk Lenses', 'passive_item_prefix_rows', (('Efficient Metamagic - Empower', 'Enhancement', '2'), ('Efficient Metamagic - Maximize', 'Enhancement', '2'))),
        (4379, 'Legendary Gloves of the Glacier', 'armor_effect_prefixes', (('Efficient Metamagic - Maximize', 'Enhancement', '2'), ('Efficient Metamagic - Extend', 'Enhancement', '2'))),
        (5028, "Legendary Shaman's Beads", 'armor_effect_prefixes', (('Efficient Metamagic - Intensify', 'Enhancement', '2'), ('Efficient Metamagic - Maximize', 'Enhancement', '2'))),
        (5203, 'Legendary Storm Signet', 'ordered_numeric_category_rows', (('Efficient Metamagic - Maximize', 'Enhancement', '2'),)),
        (5394, "Legendary Vizeran's Band", 'passive_item_prefix_rows', (('Efficient Metamagic - Maximize', 'Enhancement', '2'),)),
        (5396, 'Legendary Vulkoorim Dervish Robe', 'armor_effect_prefixes', (('Efficient Metamagic - Maximize', 'Enhancement', '2'), ('Efficient Metamagic - Intensify', 'Enhancement', '2'))),
        (5445, 'Lenses of Opportunity', 'armor_effect_prefixes', (('Seeker', 'Enhancement', '4'),)),
        (7333, 'Steady Handed Armbands (level 23)', 'armor_effect_prefixes', (('Seeker', 'Exceptional', '3'),)),
        (7334, 'Steady Handed Armbands (level 24)', 'armor_effect_prefixes', (('Seeker', 'Exceptional', '4'),)),
        (7335, 'Steady Handed Armbands (level 25)', 'armor_effect_prefixes', (('Seeker', 'Exceptional', '5'),)),
        (7369, 'Storm Signet', 'ordered_numeric_category_rows', (('Efficient Metamagic - Maximize', 'Enhancement', '1'),)),
        (8084, "Vizeran's Band", 'passive_item_prefix_rows', (('Efficient Metamagic - Maximize', 'Enhancement', '1'),)),
        (8091, 'Vulkoorim Dervish Robe', 'item_occurrence_prefixes', (('Efficient Metamagic - Maximize', 'Enhancement', '1'),)),
    )
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    receipts = json.loads(c.SHARD.read_text())["records"]
    meta = HM.load()["records"]
    rows = {
        "armor_effect_prefixes": effects.armor_effect_hosts(),
        "item_occurrence_prefixes": json.loads(c.SHARD.with_name("item_occurrence_prefixes.json").read_text())["records"],
        "ordered_numeric_category_rows": c.ordered_numeric_hosts(),
        "passive_item_prefix_rows": json.loads(c.SHARD.with_name("passive_item_prefix_rows.json").read_text())["records"],
    }
    proof_fields = ("metamagic_receipt", "metamagic_rule", "maximize_receipt", "maximize_rule",
                    "seeker_receipt", "seeker_tooltip_receipt", "ranged_power_receipt")
    checked = 0
    for i, name, kind, targets in evidence:
        item = raw[i]
        assert item["name"] == name
        if kind == "armor_effect_prefixes" and not include_armor:
            continue
        row = rows[kind][name]
        recipe = receipts.get(name)

        def resolve(item, row):
            if kind == "armor_effect_prefixes":
                return effects.restore(item, row, meta[name])
            if kind == "item_occurrence_prefixes":
                return c.restore_item_occurrences(item, recipe, row)
            if kind == "ordered_numeric_category_rows":
                return c.ordered_numeric_carrier(item, recipe, row)[1]
            return c.passive_item_carrier(item, recipe, row)[1]

        fixed = [dict(name=k, type=t, value=v) for k, t, v in targets]
        rebuilt = resolve(item, row)
        for grant in fixed:
            assert grant not in item["affixes"] and rebuilt.count(grant) == 1, (name, grant, rebuilt)
            checked += 1
        if not include_armor:
            continue
        # Alter the reviewed payload, re-binding the owner so the semantic
        # checks, not merely a stale receipt digest, reject the altered proof.
        changed = deepcopy(row)
        proof, = [k for k in proof_fields if k in changed]
        changed[proof]["unexpected_scope"] = "near-miss fixture"
        candidate = dict(item)
        if kind == "armor_effect_prefixes":
            candidate["armor_effect_source"] = effects.signature(changed, item["affixes"], item.get("affix_carrier_source"))
        if kind == "item_occurrence_prefixes":
            candidate["occurrence_source"] = hashlib.sha256(json.dumps(
                [changed, c.signature(name, recipe), item["affixes"], item["affix_carrier_source"]],
                sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        with TestCase().assertRaises(ValueError):
            resolve(candidate, changed)
        with TestCase().assertRaises(ValueError):
            resolve(dict(item, affixes=[*item["affixes"], fixed[0]]), row)
    return checked


def test_followon_thirty_placement_receipts_restore_each_fixed_grant_once():
    assert _assert_fixed_followon_placements(include_armor=True) == 30


def test_followon_third_thirty_scoped_placements_do_not_change_other_owners():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_affix_carriers as c

    expected = (
        (793, "Capelet of Cuisine", "Cooking By the Book", "Bool", 1),
        (1067, "Cook's Coat", "Cooking By the Book", "Bool", 1),
        (2499, "Feast of the Four Fighters Commemorative Cookbook", "Cooking By the Book", "Bool", 1),
        (2592, "First Course Finder", "Cooking By the Book", "Bool", 1),
        (2593, "First Course Finder", "Cooking By the Book", "Bool", 1),
        (2736, "Fried Sword Fish", "Cooking By the Book", "Bool", 1),
        (2755, "Frozen Sword Fish", "Cooking By the Book", "Bool", 1),
        (3153, "Hat of the Head Chef", "Cooking By the Book", "Bool", 1),
        (7438, "Sword Fish", "Cooking By the Book", "Bool", 1),
        (3766, "Legendary Capelet of Cuisine", "Legendary Cooking By the Book", "Bool", 1),
        (3892, "Legendary Cook's Coat", "Legendary Cooking By the Book", "Bool", 1),
        (4213, "Legendary Feast of the Four Fighters Commemorative Cookbook", "Legendary Cooking By the Book", "Bool", 1),
        (4268, "Legendary First Course Finder", "Legendary Cooking By the Book", "Bool", 1),
        (4269, "Legendary First Course Finder", "Legendary Cooking By the Book", "Bool", 1),
        (4333, "Legendary Fried Sword Fish", "Legendary Cooking By the Book", "Bool", 1),
        (4345, "Legendary Frozen Sword Fish", "Legendary Cooking By the Book", "Bool", 1),
        (4515, "Legendary Hat of the Head Chef", "Legendary Cooking By the Book", "Bool", 1),
        (5229, "Legendary Sword Fish", "Legendary Cooking By the Book", "Bool", 1),
        (1711, "Echoes of Night", "Rune Arm Charge Rate", "Enhancement", "5"),
        (4171, "Legendary Echoes of Night", "Rune Arm Charge Rate", "Enhancement", "30"),
        (4976, "Legendary Rune Arm of Nature's Wrath", "Rune Arm Charge Rate", "Enhancement", "30"),
        (4977, "Legendary Rune Arm of the Great Decay", "Rune Arm Charge Rate", "Enhancement", "30"),
        (6682, "Rune Arm of Nature's Wrath", "Rune Arm Charge Rate", "Enhancement", "20"),
        (6683, "Rune Arm of the Great Decay", "Rune Arm Charge Rate", "Enhancement", "20"),
        (1270, "Death's Locket (level 23)", "Resistance", "Resistance", "7"),
        (1271, "Death's Locket (level 24)", "Resistance", "Resistance", "7"),
        (1272, "Death's Locket (level 25)", "Resistance", "Resistance", "7"),
        (1592, "Drow Outrunner Armor", "Proof Against Poison", "Quality", "1"),
        (4089, "Legendary Drow Outrunner Armor", "Proof Against Poison", "Quality", "2"),
        (1260, "Dawnbringer (level 28)", "Ranged Power", "Enhancement", "6"),
    )
    raw = json.loads(Path(planner_items.RAW_PATH).read_text())
    recipes = json.loads(c.SHARD.read_text())["records"]
    rows = c.item_occurrence_hosts()
    touched = set()
    for index, name, stat, bonus, value in expected:
        assert index not in touched
        touched.add(index)
        item = raw[index]
        row = rows[name]
        recipe = recipes[name]
        assert item["name"] == name and row["revision"] == recipe["revid"]

        def bind(item, row):
            return dict(item, occurrence_source=hashlib.sha256(json.dumps(
                [row, c.signature(name, recipe), item["affixes"], item["affix_carrier_source"]],
                sort_keys=True, separators=(",", ":")).encode()).hexdigest())

        grant = dict(name=stat, type=bonus, value=value)
        output = c.restore_item_occurrences(item, recipe, row)
        assert grant not in item["affixes"] and output.count(grant) == 1
        if "Cooking" in stat:
            proof, field, bad = "cooking_membership", "revision", -1
            assert output == [grant]
        elif stat == "Rune Arm Charge Rate":
            proof, field, bad = "charge_rate_receipt", "affected_rune_arm", "every rune arm"
        elif stat == "Resistance":
            proof, field, bad = "resistance_receipt", "stats", ["Fortitude"]
            assert dict(name="Negative Energy Absorption clicky", type="Bool", value=1) in output
        elif stat == "Proof Against Poison":
            proof, field, bad = "poison_proof_receipt", "recipient", "party"
        else:
            proof, field, bad = "ranged_power_receipt", "value", 60
        changed = deepcopy(row)
        changed[proof][field] = bad
        with TestCase().assertRaises(ValueError):
            c.restore_item_occurrences(bind(item, changed), recipe, changed)
        with TestCase().assertRaises(ValueError):
            c.restore_item_occurrences(bind(dict(item, affixes=[*item["affixes"], grant]), row), recipe, row)
    assert len(touched) == 30



def test_followon_conditioning_and_warblade_scopes_stay_exact():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_affix_carriers as c

    facts = (
        (984, "Cloak of the Crownblade", 685088, 4, 15),
        (3862, "Legendary Cloak of the Crownblade", 685292, 4, 15),
        (1623, "Duergarcraft Buckler", 719252, 2, 5),
        (1646, "Duergarcraft Large Shield", 719253, 2, 15),
        (4125, "Legendary Duergarcraft Large Shield", 719247, 2, 15),
        (1670, "Duergarcraft Small Shield", 719254, 2, 10),
        (4149, "Legendary Duergarcraft Small Shield", 719249, 2, 10),
        (1674, "Duergarcraft Tower Shield", 719251, 2, 20),
        (4153, "Legendary Duergarcraft Tower Shield", 719250, 2, 20),
        (691, "Buckler of the Fallen Age", 628824, 4, 5),
        (3709, "Legendary Buckler of the Fallen Age", 631900, 4, 5),
        (3492, "Large Shield of the Fallen Age", 631716, 4, 15),
        (4642, "Legendary Large Shield of the Fallen Age", 700338, 4, 15),
        (2561, "Fiendish Requisition", 699485, 2, 20),
        (4259, "Legendary Fiendish Requisition", 700227, 2, 20),
        (692, "Buckler of the Golden Age", 678597, 2, 5),
        (3710, "Legendary Buckler of the Golden Age", 678632, 2, 5),
        (3493, "Large Shield of the Golden Age", 678599, 2, 15),
        (4643, "Legendary Large Shield of the Golden Age", 678633, 2, 15),
        (5152, "Legendary Small Shield of the Golden Age", 678634, 2, 10),
        (5332, "Legendary Tower Shield of the Golden Age", 678622, 1, 20),
        (314, "Baphomet's Reign", 700300, 0, 15),
        (4516, "Legendary Heartshard", 685361, 0, 15),
        (855, "Chains of Yeenoghu", 699244, 3, 10),
        (3831, "Legendary Chains of Yeenoghu", 700046, 3, 10),
        (6636, "Robe of the Warblade's Reflection", 685527, 3, None),
        (1496, "Docent of the Warblade's Reflection", 685123, 3, None),
        (3168, "Heavy Armor of the Warblade's Reflection", 685226, 3, None),
        (5478, "Light Armor of the Warblade's Reflection", 685449, 3, None),
        (5732, "Medium Armor of the Warblade's Reflection", 685466, 3, None),
        (6131, "Outfit of the Warblade's Reflection", 685488, 3, None),
    )
    from src.wiki_literal_grants import resolve_raw
    raw = [resolve_raw(item) for item in json.loads(Path(planner_items.RAW_PATH).read_text())]
    recipes = json.loads(c.SHARD.read_text())["records"]
    rows = c.item_occurrence_hosts()
    for index, name, revision, position, percent in facts:
        item, row, recipe = raw[index], rows[name], recipes[name]
        assert item["name"] == name and row["revision"] == recipe["revid"] == revision
        if percent == 5 and "Fallen Age" in name:
            assert position == 4 and row["positions"] == [[3, 2, 0], [4, 3, 1]]
        else:
            assert len(row["positions"]) == 1 and row["positions"][0][0] == position

        def bind(item, row):
            return dict(item, occurrence_source=hashlib.sha256(json.dumps(
                [row, c.signature(name, recipe), item["affixes"], item["affix_carrier_source"]],
                sort_keys=True, separators=(",", ":")).encode()).hexdigest())

        if percent is None:
            field = "shadow_striker_receipt"
            grant = dict(name="Shadow Striker", type="Bool", value=1)
            assert row[field]["activation"] == "Passive"
            drifts = (("position", position + 1), ("activation", "On Hit"), ("components", []))
        else:
            field = "conditioning_receipt"
            grant = dict(name="False Life (%)", type="Legendary", value=str(percent))
            assert row[field]["target"] == "Maximum Hit Points" and row[field]["value_percent"] == percent
            drifts = (("position", position + 1), ("target", "Temporary Hit Points"),
                      ("value_percent", percent + 1), ("bonus_type", "Artifact"))
        out = c.restore_item_occurrences(item, recipe, row)
        assert grant not in item["affixes"] and out.count(grant) == 1
        if percent == 5 and "Fallen Age" in name:
            assert not item["affixes"]
            assert sum(g["name"] == "Armor Class" and g["type"] == "Primal Natural" for g in out) == 1
        for k, v in drifts:
            drift = deepcopy(row)
            drift[field][k] = v
            with TestCase().assertRaises(ValueError):
                c.restore_item_occurrences(bind(item, drift), recipe, drift)
        with TestCase().assertRaises(ValueError):
            c.restore_item_occurrences(bind(dict(item, affixes=[*item["affixes"], grant]), row), recipe, row)
    assert len(facts) == 31



def test_followon_rough_hide_undying_clickies_and_coins_keep_distinct_scope():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_affix_carriers as c

    expected = (
        (1111, "Corruption of Nature (level 16)", "Armor Class", "Primal Natural", "3"),
        (1112, "Corruption of Nature (level 17)", "Armor Class", "Primal Natural", "4"),
        (1113, "Corruption of Nature (level 22)", "Armor Class", "Primal Natural", "4"),
        (1114, "Corruption of Nature (level 23)", "Armor Class", "Primal Natural", "5"),
        (1115, "Corruption of Nature (level 24)", "Armor Class", "Primal Natural", "6"),
        (5666, "Manacles of Ceaseless Toil (level 12)", "Remove Exhaustion clicky", "Bool", 1),
        (5305, "Legendary Thorn Boots", "Armor Class", "Primal Natural", "5"),
        (1110, "Corruption of Nature (level 15)", "Armor Class", "Primal Natural", "3"),
        (5667, "Manacles of Ceaseless Toil (level 13)", "Remove Exhaustion clicky", "Bool", 1),
        (5668, "Manacles of Ceaseless Toil (level 14)", "Remove Exhaustion clicky", "Bool", 1),
        (5669, "Manacles of Ceaseless Toil (level 23)", "Remove Exhaustion clicky", "Bool", 1),
        (5670, "Manacles of Ceaseless Toil (level 24)", "Remove Exhaustion clicky", "Bool", 1),
        (5671, "Manacles of Ceaseless Toil (level 25)", "Remove Exhaustion clicky", "Bool", 1),
        (1839, "Epic Blooming Gauntlets", "Undying", "Enhancement", "195"),
        (528, "Bodysnatcher's Bracers", "Undying", "Enhancement", "65"),
        (3651, "Legendary Bodysnatcher's Bracers", "Undying", "Enhancement", "285"),
        (1264, "Death's Deferral", "Undying", "Enhancement", "285"),
        (1594, "Drow Priestess' Mantle", "Undying", "Enhancement", "80"),
        (4090, "Legendary Drow Priestess' Mantle", "Undying", "Enhancement", "300"),
        (3189, "Helm of Eternal Day", "Undying", "Enhancement", "90"),
        (4537, "Legendary Helm of Eternal Day", "Undying", "Enhancement", "270"),
        (517, "Blooming Gauntlets", "Undying", "Enhancement", "50"),
        (2938, "Golden Souvenir Coin", "Seeker", "Exceptional", "3"),
        (4396, "Legendary Golden Souvenir Coin", "Seeker", "Exceptional", "5"),
        (1453, "Direbear Belt", "Armor Class", "Primal Natural", "3"),
        (4044, "Legendary Direbear Belt", "Armor Class", "Primal Natural", "5"),
        (691, "Buckler of the Fallen Age", "Armor Class", "Primal Natural", "7"),
        (3709, "Legendary Buckler of the Fallen Age", "Armor Class", "Primal Natural", "14"),
        (7185, "Souvenir Coin", "Seeker", "Exceptional", "3"),
        (5167, "Legendary Souvenir Coin", "Seeker", "Exceptional", "5"),
    )
    from src.wiki_literal_grants import resolve_raw
    raw = [resolve_raw(item) for item in json.loads(Path(planner_items.RAW_PATH).read_text())]
    recipes = json.loads(c.SHARD.read_text())["records"]
    rows = c.item_occurrence_hosts()
    variant_groups = {
        "Armor Class": ("rough_hide_receipt", "target", "maximum hit points"),
        "Undying": ("undying_receipt", "target", "negative energy absorption"),
        "Remove Exhaustion clicky": ("clicky_receipt", "charges", 99),
        "Seeker": ("seeker_tooltip_receipt", "stated_bonus_type", "Exceptional"),
    }
    for index, name, stat, bonus, value in expected:
        item, row, recipe = raw[index], rows[name], recipes[name]
        assert item["name"] == name and row["revision"] == recipe["revid"]
        field, key, wrong = variant_groups[stat]

        def bind(item, row):
            return dict(item, occurrence_source=hashlib.sha256(json.dumps(
                [row, c.signature(name, recipe), item["affixes"], item["affix_carrier_source"]],
                sort_keys=True, separators=(",", ":")).encode()).hexdigest())

        grant = dict(name=stat, type=bonus, value=value)
        rebuilt = c.restore_item_occurrences(item, recipe, row)
        assert grant not in item["affixes"] and rebuilt.count(grant) == 1
        if "Fallen Age" in name:
            assert rebuilt.count(dict(name="False Life (%)", type="Legendary", value="5")) == 1
        if stat == "Seeker":
            # The Wiki overlay applies Insight, preserving the established raw storage alias.
            assert row[field]["stated_bonus_type"] == "Insight" and bonus == "Exceptional"
        tuned = deepcopy(row)
        tuned[field][key] = wrong
        with TestCase().assertRaises(ValueError):
            c.restore_item_occurrences(bind(item, tuned), recipe, tuned)
        with TestCase().assertRaises(ValueError):
            c.restore_item_occurrences(bind(dict(item, affixes=[*item["affixes"], grant]), row), recipe, row)
    assert len(expected) == 30


def test_literal_wiki_grants_preserve_explicit_labels_types_values_and_order():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    records = json.loads(source.RECEIPTS.read_bytes())["records"]
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    selected = {item["name"]: item for item in raw if "literal_wiki_source" in item}
    assert selected.keys() == records.keys()
    prior = {name: proof for name, proof in records.items()
             if all(o["table"] not in {source.DIRECT_DR, source.DIRECT_PASSIVE, source.DIRECT_ACTIVATION, source.DIRECT_FLAGS}
                    or o["kind"] in {"direct_exact_holy_starter_good","direct_exact_crown_dagger_activation"} for o in proof["occurrences"])}
    # Exact retained Wizardry suffixes have their own rank/typed-receipt test.
    prior = {name: dict(proof, occurrences=[o for o in proof["occurrences"] if o["kind"] not in {"exact_existing_wizardry_rank", "direct_exact_holy_starter_good", "direct_exact_crown_dagger_activation"}])
             for name, proof in prior.items()}
    prior = {name: proof for name, proof in prior.items() if proof["occurrences"]}
    # These nine clickies have identity/tooltip-specific guards in their own tests;
    # literal_grant() deliberately does not infer a generic activation mapping.
    from collections import Counter
    specific = Counter(o["kind"] for proof in prior.values() for o in proof["occurrences"]
                       if o["kind"] in {"pinned_roman_lore", "direct_exact_activation_clicky", "dusk_ironweave_clicky", "lesser_heighten_clicky",
                                        "marshreed_camouflage_clicky", "ruby_meteor_swarm_clicky",
                                        "tragedy_crushing_despair_clicky"})
    assert specific == {"pinned_roman_lore": 4, "direct_exact_activation_clicky": 22, "dusk_ironweave_clicky": 2, "lesser_heighten_clicky": 1,
                        "marshreed_camouflage_clicky": 2, "ruby_meteor_swarm_clicky": 1,
                        "tragedy_crushing_despair_clicky": 2}
    classic = {name: [o for o in proof["occurrences"] if o["kind"] not in specific]
               for name, proof in prior.items()}
    classic = {name: occurrences for name, occurrences in classic.items() if occurrences}
    # Heroic Resplendant Fury now has an exact direct Coalesced Flame receipt
    # alongside its earlier numeric Radiance occurrence; the mixed owner has its own test.
    # Epic Deific Diadem likewise owns the prior Heighten clicky and direct Focus.
    assert (len(prior), sum(len(r["occurrences"]) for r in prior.values())) == (155, 163)
    assert len(classic) == 124
    assert sum(len(occurrences) for occurrences in classic.values()) == 129
    for name, rev, position, raw_position, label, table in (
        ("Epic Dusk Heart", 630010, 1, 1, "Dusk", "activated_prefix_rows"),
        ("Terror", 705514, 1, 0, "Fearsome", "armor_effect_prefixes"),
        ("Twilight, Element of Magic", 635634, 8, 1, "Attuned to Heroism", "ordered_numeric_category_rows"),
    ):
        item, meta, proof = selected[name], metadata[name], prior[name]
        assert proof["revision"] == meta["revid"] == rev
        assert classic[name] == [dict(
            table=table, position=position, raw=raw_position, printed=label, kind="presence")]
        expected = dict(name=label, type="Bool", value=1)
        restored = source.restore(item, meta)
        assert restored["affixes"][raw_position] == expected
        indexes = {o["raw"] for o in proof["occurrences"]}
        assert [grant for i, grant in enumerate(restored["affixes"]) if i not in indexes] == item["affixes"]
        changed = deepcopy(proof)
        next(o for o in changed["occurrences"] if o["raw"] == raw_position)["printed"] = label + " changed"
        with TestCase().assertRaisesRegex(ValueError, "source field"):
            source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)
    types = {}
    for name, proof in prior.items():
        item = selected[name]
        restored = source.restore(item, metadata[name])
        assert "literal_wiki_source" not in restored
        indices = {o["raw"] for o in records[name]["occurrences"]}
        tail = item["affixes"]
        if name in {f"Nether Grasps (level {level})" for level in (17, 18, 23, 24, 25)}:
            assert tail == []
            tail = [dict(name="Arcane Casting Dexterity", type="Untyped", value="5" if proof["ml"] < 24 else "10")]
        if name == "Death's Touch":
            # #1471 restores the printed rank before the original Spike owner.
            assert tail == [] and indices == {0}
            tail = [dict(name="Negative Lore", type="Equipment", value="4")]
            assert source.digest(tail) == proof["residual"]
        assert [a for i, a in enumerate(restored["affixes"]) if i not in indices] == tail
        for o in classic.get(name, []):
            grant = restored["affixes"][o["raw"]]
            assert grant == source.literal_grant(o["printed"], o["kind"])
            assert restored["affixes"].count(grant) == 1
            types[grant["type"]] = types.get(grant["type"], 0) + 1
    assert types == {"Bool": 94, "Insight": 4, "Quality": 8, "Exceptional": 1,
                     "-": 2, "Piercing": 6, "Chaotic": 1, "Evil": 5,
                     "Adamantine": 1, "Bludgeoning": 1, "Lawful": 6}

    n = "Legendary Corroded Iron Figurine"
    item, meta, proof = selected[n], metadata[n], records[n]
    negative = deepcopy(proof)
    negative["occurrences"][0]["printed"] = "Insightful Stunning +60"
    with TestCase().assertRaisesRegex(ValueError, "source field"):
        source.restore(dict(item, literal_wiki_source=source.digest(negative)), meta, negative)
    with TestCase().assertRaisesRegex(ValueError, "mismatched literal source identity"):
        source.restore(item, dict(meta, revid=meta["revid"] + 1))
    with TestCase().assertRaisesRegex(ValueError, "explicitly state"):
        source.literal_grant("Stunning +6", "numeric")
    with TestCase().assertRaisesRegex(ValueError, "explicitly state"):
        source.literal_grant("Insightful Stunning -6", "numeric")
    duplicate = source.literal_grant(proof["occurrences"][0]["printed"], "numeric")
    tail = [*item["affixes"], duplicate]
    bad_proof = dict(proof, residual=source.digest(tail))
    with TestCase().assertRaisesRegex(ValueError, "duplicate literal source"):
        source.restore(dict(item, affixes=tail, literal_wiki_source=source.digest(bad_proof)), meta, bad_proof)

    with TestCase().assertRaisesRegex(ValueError, "one reviewed qualifier"):
        source.literal_grant("DR 5/Good or Lawful", "damage_reduction")
    with TestCase().assertRaisesRegex(ValueError, "one reviewed qualifier"):
        source.literal_grant("Deathblock", "damage_reduction")


def test_direct_damage_reduction_preserves_exact_variant_and_tooltip():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    expected = {
        "Adamantine Bracers": (705984, 29, "DR 30/Adamantine"),
        "Garzad's Helm": (631032, 1, "DR 1/-"),
        "Protector's Gloves": (741886, 1, "DR 1/-"),
        "Golden Greaves": (631196, 11, "DR 15/-"),
        "Epic Golden Greaves": (630145, 20, "DR 15/-"),
        "Legendary Golden Greaves": (632353, 30, "DR 15/-"),
        "Legendary Tourney Armor": (633096, 30, "DR 30/Adamantine"),
        "Light and Darkness": (633251, 18, "DR 3/-"),
        "Perfected Bracers of the Demon's Consort": (633915, 30, "DR 50/Evil"),
        **{f"Cloak of the Mimic (level {level})": (revision, level, f"DR {value}/Lawful")
           for level, revision, value in ((4, 648994, 5), (8, 648981, 5), (12, 648988, 5),
                                          (16, 648978, 10), (20, 648996, 10),
                                          (24, 648977, 15), (28, 648982, 15))},
    }
    records = source._rows(source.RECEIPTS)
    lines = source._rows(source.SHARD / (source.DIRECT_DR + ".json"))
    raw = {r["name"]: r for r in json.loads(Path(planner_items.RAW_PATH).read_bytes())}
    metadata = HM.load()["records"]
    assert lines["Garzad's Helm"]["wiki_minimum_level_literal"] == "None"
    assert lines.keys() == expected.keys()
    assert {n for n, p in records.items()
            if any(o["table"] == source.DIRECT_DR for o in p["occurrences"])} == expected.keys()
    for name, (rev, ml, printed) in expected.items():
        item, meta, proof = raw[name], metadata[name], records[name]
        (occurrence,) = proof["occurrences"]
        assert (proof["revision"], proof["ml"], occurrence["printed"]) == (rev, ml, printed)
        restored = source.restore(item, meta)
        position = occurrence["raw"]
        grant = source.literal_grant(printed, "damage_reduction")
        assert restored["affixes"][position] == grant
        assert restored["affixes"].count(grant) == 1
        assert restored["affixes"][:position] + restored["affixes"][position+1:] == item["affixes"]
        wrong = deepcopy(proof)
        wrong["occurrences"][0]["tooltip"] = "Unverified tooltip"
        with TestCase().assertRaisesRegex(ValueError, "exact damage reduction tooltip"):
            source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta, wrong)
        with TestCase().assertRaisesRegex(ValueError, "mismatched literal source identity"):
            source.restore(item, dict(meta, revid=rev+1))


def test_jerky_manual_clickies_bind_exact_item_tooltips_and_keep_other_hosts():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    proof_rows = json.loads(source.RECEIPTS.read_bytes())["records"]
    grant = dict(name="Jerky clicky", type="Bool", value=1)
    for i, name, rev, cl, charges in (
            (2169, "Epic Pouch of Jerky", 630278, 30, 5),
            (6304, "Pouch of Jerky", 634005, 10, 3)):
        item, mp, proof = raw[i], metadata[name], proof_rows[name]
        assert item["name"] == name and item["affixes"] == []
        assert mp["revid"] == rev
        binding = proof["occurrences"][0]["clicky_receipt"]
        assert binding == dict(category="/page/Category:Jerky_clicky_items", charges=charges,
                               uses_per_day=charges, caster_level=cl)
        assert source.restore(item, mp, proof)["affixes"] == [grant]
        for key, value in (("caster_level", 99), ("uses_per_day", 0),
                           ("charges", 0), ("category", "/page/Jerky")):
            bad = deepcopy(proof)
            bad["occurrences"][0]["clicky_receipt"][key] = value
            with TestCase().assertRaisesRegex(ValueError, "changed manual Jerky"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), mp, bad)
    # Epic Cleaver has its own current revision-bound direct proof; its
    # Jerky grant remains separate from the two pouch activations.
    epic = raw[2385]
    name = "Epic Unkor's Cleaver"
    assert epic["name"] == name and grant not in epic["affixes"]
    assert metadata[name]["revid"] == proof_rows[name]["revision"] == 741929
    assert source.restore(epic, metadata[name], proof_rows[name])["affixes"].count(grant) == 1


def test_legendary_jerky_tooltips_keep_tier_recharges_and_retention_distinct():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    proofs = json.loads(source.RECEIPTS.read_bytes())["records"]
    for i, name, rev, count, cl, has_suffix in (
            (4872, "Legendary Pouch of Jerky", 632707, 5, 30, True),
            (5373, "Legendary Unkor's Cleaver", 645952, 3, 10, False)):
        row = raw[i]
        assert row["name"] == name and metadata[name]["revid"] == rev
        p = proofs[name]
        [o] = p["occurrences"]
        charge_line = f"Jerky — {count} Charges"
        full = f"{charge_line} (Recharged/Day:{count})"
        assert o["printed"] == (full if has_suffix else charge_line)
        assert o["clicky_receipt"] == dict(category="/page/Category:Jerky_clicky_items",
            charges=count, uses_per_day=count, caster_level=cl, recharge_per_day=count, displayed=full)
        assert source.restore(row, metadata[name], p)["affixes"] == [
            dict(name="Jerky clicky", type="Bool", value=1)]
        for key, value in (("displayed", charge_line), ("recharge_per_day", 99), ("caster_level", 99)):
            q = deepcopy(p)
            q["occurrences"][0]["clicky_receipt"][key] = value
            with TestCase().assertRaisesRegex(ValueError, "changed manual Jerky"):
                source.restore(dict(row, literal_wiki_source=source.digest(q)), metadata[name], q)


def test_epic_noxious_embers_manual_lesser_maximize_keeps_its_separate_enlarge():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())[2148]
    name = "Epic Noxious Embers"
    meta = HM.load()["records"][name]
    proof = json.loads(source.RECEIPTS.read_bytes())["records"][name]
    assert raw["name"] == name and not raw["affixes"] and meta["revid"] == 684823
    assert source.restore(raw, meta, proof)["affixes"] == [
        dict(name="Lesser Maximize clicky", type="Bool", value=1)]
    for field, wrong in (("uses_per_day", 3), ("caster_level", 30), ("charges", 0)):
        bad = deepcopy(proof)
        bad["occurrences"][0]["clicky_receipt"][field] = wrong
        with TestCase().assertRaisesRegex(ValueError, "changed Lesser Maximize activation"):
            source.restore(dict(raw, literal_wiki_source=source.digest(bad)), meta, bad)
    with TestCase().assertRaises(ValueError):
        source.literal_grant("Efficient Metamagic - Enlarge II", "lesser_maximize_clicky")


def test_both_legendary_ornamented_daggers_keep_three_use_lesser_maximize():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    receipts = json.loads(source.RECEIPTS.read_bytes())["records"]
    for ordinal, ml, revision in ((4800, 32, 718274), (4801, 36, 716978)):
        name = f"Legendary Ornamented Dagger (level {ml})"
        item, meta, proof = items[ordinal], metadata[name], receipts[name]
        assert item["name"] == name and meta["revid"] == revision and not item["affixes"]
        [o] = proof["occurrences"]
        assert o["position"] == 5 and o["raw"] == 0 and o["printed"] == source.DAGGER_MAXIMIZE_TEXT
        assert o["clicky_receipt"] == dict(category=source.LESSER_MAXIMIZE_CATEGORY,
                                            charges=3, uses_per_day=3, caster_level=12)
        assert source.restore(item, meta, proof)["affixes"] == [
            dict(name="Lesser Maximize clicky", type="Bool", value=1)]
        for field, wrong in (("charges", 5), ("caster_level", 30), ("uses_per_day", 2)):
            changed = deepcopy(proof)
            changed["occurrences"][0]["clicky_receipt"][field] = wrong
            with TestCase().assertRaisesRegex(ValueError, "changed Lesser Maximize activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)
    # Both legacy variants now have distinct exact item-page captures.
    for ordinal in (2151, 2152):
        assert items[ordinal]["name"] in receipts and not items[ordinal]["affixes"]
        assert source.restore(items[ordinal], metadata[items[ordinal]["name"]])["affixes"] == [dict(name="Lesser Maximize clicky", type="Bool", value=1)]

def test_exact_direct_passives_keep_neighbor_and_context_effects():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    original = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    m = HM.load()["records"]
    for i, idx, name, effect, kind, amount in (
        (174, 0, 'Arcane Goggles', 'Concentration', 'Competence', '3'),
        (5958, 1, "Necromantic Robe", "Power", "Enhancement", "2"),
        (2929, 1, "Goggles of the Inquisition", "Intimidate", "Competence", "5"),
        (2887, 1, "Gloves of Titan's Grip", 'Strength', 'Enhancement', '6'),
        (3820, 1, 'Legendary Cavernous Chill', 'Wizardry', 'Enhancement', '319'),
        (2493, 0, "Fanged Gloves", "Arcane Casting Dexterity", "Untyped", "5"),
        (2493, 1, "Fanged Gloves", "Strength", "Enhancement", "6"),
        (2481, 1, "Faedark Faerielights", "Wizardry", "Quality", "67"),
        (3376, 0, "Jeweled Cloak (level 12)", "Elemental Resistance", "Competence", "5"),
        (1227, 1, "Daggertooth's Belt (level 12)", "Constitution", "Enhancement", "4"),
    ):
        item, meta = original[i], m[name]
        assert item["name"] == name
        proof = source._rows(source.RECEIPTS)[name]
        (o,) = (entry for entry in proof["occurrences"] if entry["table"] == source.DIRECT_PASSIVE and entry["raw"] == idx)
        assert o["raw"] == idx and o["table"] == source.DIRECT_PASSIVE
        result = source.restore(item, meta)["affixes"]
        assert result[idx] == dict(name=effect, type=kind, value=amount)
        positions = {entry["raw"] for entry in proof["occurrences"]}
        residual = item["affixes"]
        if i == 3376:
            assert residual == []
            residual = [dict(name="Spell Absorption clicky", type="Bool", value=1)]
        assert [affix for i, affix in enumerate(result) if i not in positions] == residual
        wrong = deepcopy(proof)
        target = next(entry for entry in wrong["occurrences"]
                      if entry["table"] == source.DIRECT_PASSIVE and entry["raw"] == idx)
        target["tooltip"] += " Sonic"
        with TestCase().assertRaisesRegex(ValueError, "direct passive|separate fixed Strength receipt"):
            source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta, wrong)


def test_direct_greater_spark_is_manual_presence_on_exact_sash_only():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    item = raw[760]
    name = "Calitomes' Sash"
    assert item["name"] == name
    residual = [dict(name="Wizardry", type="Enhancement", value="6")]
    assert item["affixes"] == []
    meta = HM.load()["records"][name]
    exact = source._rows(source.RECEIPTS)[name]
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Greater Spark clicky", type="Bool", value=1), *residual,
    ]
    for key, value in (("tooltip", "Passive Alchemical bonus"), ("raw", 1), ("printed", "Greater Spark")):
        drift = deepcopy(exact)
        drift["occurrences"][0][key] = value
        with TestCase().assertRaisesRegex(ValueError, "direct activation|literal source field"):
            source.restore(dict(item, literal_wiki_source=source.digest(drift)), meta, drift)


def test_dusk_marker_and_death_ward_have_independent_exact_occurrences():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    name = "Epic Dusk Heart"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[1968]
    meta = HM.load()["records"][name]
    proof = deepcopy(source._rows(source.RECEIPTS)[name])
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Death Ward, Mass clicky", type="Bool", value=1),
        dict(name="Dusk", type="Bool", value=1),
    ]
    proof["occurrences"].pop(0)
    proof["occurrences"][0].update(position=0, raw=0, printed="Death Ward, Mass — 3 Charges")
    with TestCase().assertRaisesRegex(ValueError, "explicit manual-use proof"):
        source.restore(dict(item, literal_wiki_source=source.digest(proof)), meta, proof)
    with TestCase().assertRaisesRegex(ValueError, "explicit manual-use proof"):
        source.restore(dict(item, affix_carrier_source="partial:item:activated:wrong"), meta)


def test_followon_direct_arkat_and_axe_flags_are_exact_and_preserve_scope():
    import copy
    import json
    from pathlib import Path
    from src import wiki_literal_grants as wlg

    root = Path(__file__).resolve().parents[1]
    d = root / "data/seed/compendium"
    rows = json.loads((d / "raw/gearplanner_items.json").read_bytes())
    meta = json.loads((d / "wiki_item_meta.json").read_bytes())["records"]
    receipts = json.loads((d / "literal_item_grants.json").read_bytes())["records"]
    for index, name, revision, wiki_positions, names in (
        (189, "Arkat's Cord (level 12)", 648818, (0, 1),
         ("Reinforced Fists", "Vitality +20 (only from chain end reward)")),
        (283, "Axe of the Unseen Blow", 671289, (1, 2), ("Finesse", "True Chaos")),
    ):
        raw = rows[index]
        proof = receipts[name]
        assert raw["name"] == name and raw["affixes"] == []
        assert meta[name]["revid"] == proof["revision"] == revision
        assert [o["position"] for o in proof["occurrences"]] == list(wiki_positions)
        expected = [dict(name=label, type="Bool", value=1) for label in names]
        assert wlg.restore(raw, meta[name], proof)["affixes"] == expected
        # A matching digest is not enough if someone changes a qualifier.
        wrong = copy.deepcopy(proof)
        wrong["occurrences"][1]["tooltip"] += " "
        changed = dict(raw, literal_wiki_source=wlg.digest(wrong))
        try:
            wlg.restore(changed, meta[name], wrong)
        except ValueError as e:
            assert "qualifier" in str(e)
        else:
            raise AssertionError(f"{name}: accepted changed tooltip")
    assert rows[283]["affix_carrier_source"].startswith("partial:item:first:")


def test_jeweled_cloak_magnetism_remains_chest_only_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    name = "Jeweled Cloak (level 23)"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[3379]
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    label = "Magnetism +108 (only from chest)"
    assert item["name"] == name and meta["revid"] == proof["revision"] == 650027
    assert item["affixes"] == []
    assert source.restore(item, meta, proof)["affixes"] == [
        dict(name="Elemental Resistance", type="Competence", value="10"),
        dict(name=label, type="Bool", value=1), dict(name="Spell Absorption clicky", type="Bool", value=1),
    ]
    wrong = deepcopy(proof)
    wrong["occurrences"][0]["tooltip"] += " "
    with TestCase().assertRaisesRegex(ValueError, "qualifier"):
        source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta, wrong)


def test_followon_jeweled_cloak_12_chest_marker_keeps_neighboring_owners():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[3376]
    name = "Jeweled Cloak (level 12)"
    assert item["name"] == name and item["socket_source"] == "wiki_origin_union"
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert meta["revid"] == proof["revision"] == 650013
    assert [(o["table"], o["raw"]) for o in proof["occurrences"]] == [
        (source.DIRECT_PASSIVE, 0), (source.DIRECT_FLAGS, 1),
    ]
    assert item["affixes"] == []
    original = dict(name="Spell Absorption clicky", type="Bool", value=1)
    assert proof["residual"] == source.digest([original])
    assert source.restore(item, meta, proof)["affixes"] == [
        dict(name="Elemental Resistance", type="Competence", value="5"),
        dict(name="Magnetism +66 (only from chest)", type="Bool", value=1),
        original,
    ]
    with TestCase().assertRaises(ValueError):
        source.restore(dict(item, affixes=[original]), meta, proof)
    bad = deepcopy(proof)
    bad["occurrences"][1]["printed"] = "Magnetism +66"
    with TestCase().assertRaisesRegex(ValueError, "source field"):
        source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_talisman_and_skybreaker_flags_leave_clicky_and_upgrades_unchanged():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, revision, positions, residual, expected in (
        (1778, 629778, [(0, 0), (3, 1)], [],
         ["Symbol of Fear clicky", "Fearsome"]),
        (7140, 634856, [(2, 0), (3, 1)], [],
         ["The Reaver's Resolve", "Attuned to Heroism"]),
    ):
        item = items[index]
        meta = metadata[item["name"]]
        proof = source._rows(source.RECEIPTS)[item["name"]]
        assert proof["revision"] == meta["revid"] == revision
        assert [(o["position"], o["raw"]) for o in proof["occurrences"]] == positions
        assert [a["name"] for a in item["affixes"]] == residual
        assert source.restore(item, meta, proof)["affixes"] == [
            dict(name=label, type="Bool", value=1) for label in expected
        ]
        wrong = deepcopy(proof)
        wrong["occurrences"][-1]["tooltip"] += " Tier 2"
        with TestCase().assertRaisesRegex(ValueError, "qualifier"):
            source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta, wrong)


def test_vestments_and_slice_restore_order_without_inferring_ki_seeker_or_set_rules():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, revision, placement, remaining, full in (
        (8067, 708529, [(1, 0), (4, 2)], ["Ki"],
         ["Resistance", "Ki", "Way of the Sun Soul"]),
        (7154, 671155, [(4, 1), (5, 2)], [],
         ["Seeker", "Enhancement Bonus (Weapon)", "Slice 'n Dice Set"]),
    ):
        item = items[index]
        meta = metadata[item["name"]]
        proof = source._rows(source.RECEIPTS)[item["name"]]
        assert proof["revision"] == meta["revid"] == revision
        assert [(o["position"], o["raw"]) for o in proof["occurrences"]] == placement
        assert [a["name"] for a in item["affixes"]] == remaining
        assert [a["name"] for a in source.restore(item, meta, proof)["affixes"]] == full
        for occurrence in range(2):
            wrong = deepcopy(proof)
            wrong["occurrences"][occurrence]["tooltip"] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta, wrong)


def test_dice_and_purifying_quiver_preserve_existing_marker_scope():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, rev, coords, residual, expected in (
        (1390, 677125, [(5, 1)], [dict(name="Deception", type="Insight", value="2")],
         [dict(name="Deception", type="Insight", value="2"), dict(name="Slice 'n Dice Set", type="Bool", value=1)]),
        (2172, 630281, [(0, 0), (1, 1)], [],
         [dict(name="Burning Ammunition - 1d8", type="Bool", value=1), dict(name="Blunted Ammunition", type="Bool", value=1)]),
    ):
        item = raw[index]
        meta = metadata[item["name"]]
        p = source._rows(source.RECEIPTS)[item["name"]]
        assert p["revision"] == meta["revid"] == rev
        assert [(o["position"], o["raw"]) for o in p["occurrences"]] == coords
        assert item["affixes"] == residual
        assert source.restore(item, meta, p)["affixes"] == expected
        bad = deepcopy(p)
        bad["occurrences"][-1]["tooltip"] += " affects the off hand"
        with TestCase().assertRaisesRegex(ValueError, "qualifier"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_duality_restores_exact_markers_without_extra_behavior():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    m = HM.load()["records"]
    for index, rev, positions, typed in (
        (1607, 672341, [1, 2], [("The Moral Compass", "Bool", 1), ("Impact", "Bool", 1)]),
    ):
        item = raw[index]
        meta = m[item["name"]]
        p = source._rows(source.RECEIPTS)[item["name"]]
        assert p["revision"] == meta["revid"] == rev
        assert [o["position"] for o in p["occurrences"]] == positions
        assert not item["affixes"]
        assert source.restore(item, meta, p)["affixes"] == [
            dict(name=name, type=kind, value=value) for name, kind, value in typed
        ]
        for i in range(2):
            bad = deepcopy(p)
            bad["occurrences"][i]["tooltip"] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_envenomed_blade_and_black_pearl_ring_restore_exact_owned_fields():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    cases = (
        (1986, "Epic Envenomed Blade", 640352, [(4, 0), (5, 1)], [], [
            dict(name="Deadly Spider Venom", type="Bool", value=1),
            dict(name="Enervation", type="Bool", value=1),
        ]),
        (462, "Black Pearl Ring", 628574, [(1, 0)], [
            dict(name="Negative Energy Absorption clicky", type="Bool", value=1),
        ], [
            dict(name="Frozen Depths Lore", type="Equipment", value="22"),
            dict(name="Negative Energy Absorption clicky", type="Bool", value=1),
        ]),
    )
    for index, name, revision, positions, residual, expected in cases:
        item = items[index]
        assert item["name"] == name and item["affixes"] == residual
        meta = metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert meta["revid"] == proof["revision"] == revision
        assert [(o["position"], o["raw"]) for o in proof["occurrences"]] == positions
        assert source.resolve_raw(item, metadata)["affixes"] == expected
        for i in range(len(positions)):
            bad = deepcopy(proof)
            bad["occurrences"][i]["tooltip"] += " "
            with TestCase().assertRaisesRegex(ValueError, "tooltip|qualifier"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_dawn_charms_restore_sacred_without_conflating_insightful_faith():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, ml, revision in (
        (1257, "Dawn's Herald-Charm", 10, 629324),
        (3956, "Legendary Dawn's Herald-Charm", 29, 632037),
    ):
        item = items[index]
        faith = dict(name="Faith", type="Bool", value=1)
        assert item["name"] == name and item["affixes"] == []
        assert (metadata[name]["ml"], metadata[name]["revid"]) == (ml, revision)
        proof = source._rows(source.RECEIPTS)[name]
        entry = next(o for o in proof["occurrences"] if o["printed"] == "Sacred")
        entry_index = proof["occurrences"].index(entry)
        assert [(o["position"], o["raw"]) for o in proof["occurrences"]] == [(1, 0), (2, 1)]
        assert (entry["position"], entry["raw"], entry["printed"]) == (2, 1, "Sacred")
        assert source.resolve_raw(item, metadata)["affixes"] == [
            faith, dict(name="Sacred", type="Bool", value=1),
        ]
        for text in ("Sacred ", "Insightful Faith"):
            bad = deepcopy(proof)
            bad["occurrences"][entry_index]["printed"] = text
            with TestCase().assertRaisesRegex(ValueError, "source field"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), metadata[name], bad)
        bad = deepcopy(proof)
        bad["occurrences"][entry_index]["tooltip"] = entry["tooltip"].replace("assists only wearers", "assists all wearers")
        with TestCase().assertRaisesRegex(ValueError, "qualifier"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), metadata[name], bad)


def test_heartcleaver_restores_exact_owned_flags_without_adding_mechanics():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item = items[1700]
    name = "Echo of Heartcleaver"
    assert item["name"] == name and item["affixes"] == []
    assert (metadata[name]["ml"], metadata[name]["revid"]) == (35, 714112)
    proof = source._rows(source.RECEIPTS)[name]
    assert [(o["position"], o["raw"]) for o in proof["occurrences"]] == [(1, 0), (4, 1)]
    assert source.resolve_raw(item, metadata)["affixes"] == [
        dict(name="Legendary Dust", type="Bool", value=1),
        dict(name="Baphomet's Tactics", type="Bool", value=1),
    ]
    for i, (old, new) in enumerate((("a chance", "always"), ("Bosses and creatures who have been knocked down", "all creatures"))):
        altered = deepcopy(proof)
        entry = altered["occurrences"][i]
        assert old in entry["tooltip"]
        entry["tooltip"] = entry["tooltip"].replace(old, new)
        with TestCase().assertRaisesRegex(ValueError, "qualifier"):
            source.restore(dict(item, literal_wiki_source=source.digest(altered)), metadata[name], altered)


def test_shadowscale_flags_preserve_each_exact_activation_and_forge_qualifier():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, pos, construct in (
        (6875, "Shadowscale Docent", 687524, 7, True),
        (6876, "Shadowscale Outfit", 708532, 8, False),
        (6877, "Shadowscale Robe", 708683, 8, False),
    ):
        item = items[index]
        assert item["name"] == name and item["affixes"] == []
        meta = metadata[name]
        assert (meta["ml"], meta["revid"]) == (26, revision)
        proof = source._rows(source.RECEIPTS)[name]
        a, f = proof["occurrences"]
        assert (a["position"], a["raw"], f["position"], f["raw"]) == (0, 0, pos, 1)
        assert ("Shadow Construct" in f["tooltip"]) is construct
        assert source.resolve_raw(item, metadata)["affixes"] == [
            dict(name="Shadow Phase clicky", type="Bool", value=1),
            dict(name="Flawed Shadowscale Armor", type="Bool", value=1),
        ]
        for key, val in (("charges", 4), ("recharge_per_day", 4),
                         ("caster_level", 29), ("category", "/page/Shadow_Phase")):
            altered = deepcopy(proof)
            altered["occurrences"][0]["clicky_receipt"][key] = val
            with TestCase().assertRaisesRegex(ValueError, "activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(altered)), meta, altered)
        altered = deepcopy(proof)
        altered["occurrences"][1]["tooltip"] += "\nNext effect"
        with TestCase().assertRaisesRegex(ValueError, "qualifier"):
            source.restore(dict(item, literal_wiki_source=source.digest(altered)), meta, altered)


def test_epic_dice_restores_only_exact_epic_item_marker():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    item = items[1950]
    metadata = HM.load()["records"]
    name = "Epic Dice"
    fallback = dict(name="Deception", type="Insight", value="6")
    marker = "Epic Slice 'n Dice Set"
    assert item["name"] == name and item["affixes"] == [fallback]
    assert (metadata[name]["ml"], metadata[name]["revid"]) == (28, 677116)
    proof = source._rows(source.RECEIPTS)[name]
    (o,) = proof["occurrences"]
    assert (o["position"], o["raw"], o["printed"]) == (6, 1, marker)
    assert source.resolve_raw(item, metadata)["affixes"] == [
        fallback, dict(name=marker, type="Bool", value=1),
    ]
    altered = deepcopy(proof)
    altered["occurrences"][0]["tooltip"] = o["tooltip"].replace("both items", "one item")
    with TestCase().assertRaisesRegex(ValueError, "qualifier"):
        source.restore(dict(item, literal_wiki_source=source.digest(altered)), metadata[name], altered)


def test_diadem_clickies_preserve_each_base_charge_and_residual():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, ml, charges, residual in (
        (1350, "Deific Diadem", 690596, 13, 3, []),
        (1940, "Epic Deific Diadem", 690645, 26, 5,
         [dict(name="Deific Focus", type="Sacred", value="2")]),
    ):
        item = roster[index]
        assert item["name"] == name and item["affixes"] == []
        meta = metadata[name]
        assert (meta["revid"], meta["ml"]) == (revision, ml)
        proof = source._rows(source.RECEIPTS)[name]
        o = proof["occurrences"][0]
        assert len(proof["occurrences"]) == (2 if index == 1940 else 1)
        assert (o["position"], o["raw"], o["printed"]) == (0, 0, f"Lesser Heighten — {charges} Charges")
        assert source.resolve_raw(item, metadata)["affixes"] == [
            dict(name="Lesser Heighten clicky", type="Bool", value=1), *residual,
        ]
        for key, value in (("charges", 8 - charges), ("uses_per_day", 8 - charges), ("caster_level", 13)):
            altered = deepcopy(proof)
            altered["occurrences"][0]["clicky_receipt"][key] = value
            with TestCase().assertRaisesRegex(ValueError, "activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(altered)), meta, altered)


def test_marshreed_camo_uses_each_variants_exact_caster_level():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, ml, caster_level in (
        (5696, "Marshreed Cloak", 633433, 3, 10),
        (4731, "Legendary Marshreed Cloak", 632597, 30, 30),
    ):
        item = roster[index]
        assert item["name"] == name and item["affixes"] == []
        meta = metadata[name]
        assert (meta["revid"], meta["ml"]) == (revision, ml)
        proof = source._rows(source.RECEIPTS)[name]
        (o,) = proof["occurrences"]
        assert (o["position"], o["raw"], o["printed"]) == (0, 0, "Camouflage — 3 Charges (Recharged/Day:3)")
        assert source.resolve_raw(item, metadata)["affixes"] == [dict(name="Camouflage clicky", type="Bool", value=1)]
        for key, value in (("caster_level", 40 - caster_level), ("charges", 5), ("recharge_per_day", 2)):
            altered = deepcopy(proof)
            altered["occurrences"][0]["clicky_receipt"][key] = value
            with TestCase().assertRaisesRegex(ValueError, "activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(altered)), meta, altered)


def test_legendary_ruby_gauntlets_restore_exact_meteor_swarm_and_epic_current():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    name = "Legendary Ruby Encrusted Gauntlets"
    item, epic = roster[4972], roster[2218]
    grant = dict(name="Meteor Swarm clicky", type="Bool", value=1)
    assert item["name"] == name and item["affixes"] == []
    assert (metadata[name]["revid"], metadata[name]["ml"]) == (632799, 30)
    assert epic["name"] == "Epic Ruby Encrusted Gauntlets"
    assert metadata[epic["name"]]["revid"] == 739970
    assert epic["affixes"] == [] and source.restore(epic, metadata[epic["name"]])["affixes"] == [grant]
    proof = source._rows(source.RECEIPTS)[name]
    (o,) = proof["occurrences"]
    assert (o["position"], o["raw"], o["printed"]) == (0, 0, "Meteor Swarm — 5 Charges (Recharged/Day:5)")
    assert source.resolve_raw(item, metadata)["affixes"] == [grant]
    for key, value in (("charges", 4), ("recharge_per_day", 3), ("caster_level", 19)):
        altered = deepcopy(proof)
        altered["occurrences"][0]["clicky_receipt"][key] = value
        with TestCase().assertRaisesRegex(ValueError, "activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(altered)), metadata[name], altered)


def test_tragedy_masks_restore_exact_crushing_despair_without_inheriting_fields():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, rev, ml, charges, cl, day in (
        (5700, "Mask of Tragedy", 633437, 4, 3, 7, None),
        (4733, "Legendary Mask of Tragedy", 632599, 30, 5, 30, 5),
    ):
        item = roster[index]
        assert item["name"] == name and item["affixes"] == []
        meta = metadata[name]
        assert (meta["revid"], meta["ml"]) == (rev, ml)
        proof = source._rows(source.RECEIPTS)[name]
        (o,) = proof["occurrences"]
        assert (o["position"], o["raw"]) == (0, 0)
        assert o["clicky_receipt"].get("printed_recharge_per_day") == day
        assert source.resolve_raw(item, metadata)["affixes"] == [
            dict(name="Crushing Despair clicky", type="Bool", value=1),
        ]
        for key, value in (("caster_level", 37 - cl), ("uses_per_day", 8 - charges),
                           ("charges", 8 - charges), ("printed_recharge_per_day", 3)):
            changed = deepcopy(proof)
            changed["occurrences"][0]["clicky_receipt"][key] = value
            with TestCase().assertRaisesRegex(ValueError, "activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)

def test_dusk_ironweave_clickies_reject_any_receipt_drift():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, spell in ((1968, "Epic Dusk Heart", "Death Ward, Mass"),
                                (4588, "Legendary Ironweave Robe", "Greater Spark")):
        item = roster[index]
        assert item["name"] == name and item["affixes"] == []
        meta = metadata[name]
        exact = source._rows(source.RECEIPTS)[name]
        assert source.restore(item, meta)["affixes"][0] == dict(name=spell+" clicky", type="Bool", value=1)
        for key in ("category", "tooltip_exact_dom_text"):
            changed = deepcopy(exact)
            changed["occurrences"][0]["clicky_receipt"][key] += " "
            with TestCase().assertRaisesRegex(ValueError, "activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)


def test_direct_exact_activation_clickies_preserve_exact_field_and_owner():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, grant_name in (
        (1777, "Emerald Claw Pendant", "Symbol of Fear clicky"),
        (1938, "Epic Darkstorm Helm", "Call Lightning Storm clicky"),
        (6204, "Perfected Darkstorm Helm", "Call Lightning Storm clicky"),
        (6788, "Scorched Bracers", "Fireball clicky"),
        (5012, "Legendary Scorched Bracers", "Fire Storm clicky"),
        (1960, "Epic Dragon's Eye", "Greater Efficacy clicky"),
        (6205, "Perfected Dragon's Eye", "Superior Efficacy clicky"),
        (5041, "Legendary Shimmering Pendant", "Charm Person clicky"),
        (1831, "Epic Big Top", "Otto's Irresistible Dance clicky"),
        (5766, "Mindfury Symbiont", "Greater Efficacy clicky"),
        (6661, "Rose Quartz Sigil Stone", "Death Ward clicky"),
        (6689, "Rust-Laden Pendant", "Longstrider clicky"),
        (6737, "Sapphire Studded Buckles", "Shield clicky"),
        (6751, "Scales of the Ancestors", "Scare clicky"),
        (1388, "Diabolist's Robe", "Summon Monster III clicky"),
        (1702, "Echo of The Tome of Strahd", "Dark Discorporation clicky"),
        (4735, "Legendary Master Transmuter's Staff", "Disintegrate clicky"),
        (5156, "Legendary Smuggler's Gear", "Displacement clicky"),
        (5433, "Legendary Wolf Whistle", "Summon Legendary Werewolf clicky"),
        (5443, "Lenses of Doom", "Boneshatter clicky"),
        (6222, "Perfected Torc of Prince Raiyum-de II", "Control Undead clicky"),
        (5005, "Legendary Scepter of the Fleshweaver", "Stone to Flesh clicky"),
        (5006, "Legendary Scepter of the Ogre Magi", "Cone of Cold clicky"),
    ):
        item = roster[index]
        assert item["name"] == name
        meta = metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        residual = [dict(name="Summon Legendary Werewolf", type="Bool", value=1)] if index == 5433 else []
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [
            dict(name=grant_name, type="Bool", value=1), *residual,
        ]
        for key in ("category", "tooltip_exact_dom_text"):
            changed = deepcopy(proof)
            changed["occurrences"][0]["clicky_receipt"][key] += " "
            with TestCase().assertRaisesRegex(ValueError, "activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)
        changed = deepcopy(proof)
        changed["occurrences"][0]["printed"] += " "
        with TestCase().assertRaisesRegex(ValueError, "literal source field"):
            source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)


def test_direct_exact_named_presence_markers_preserve_qualifiers_and_duplicate_owner():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (408, "Belashyrra's Cleansed Scepter", 690948, 2, 0, "Single-Mindedness",
         [], "You can remove the Single-Mindedness penalty with a Sustaining Symbiont."),
        (515, "Bloody War Bow", 628632, 4, 2, "Life Shield (Weapon)",
         [], None),
        (516, "Bloody War Bow", 628632, 4, 2, "Life Shield (Weapon)",
         [], None),
        (6896, "Shamanic Staff", 679486, 2, 0, "True Chaos", [], "Required Trait\tChaotic"),
        (1237, "Dampened Shatterbow", 629307, 0, 0, "Dampened", [], "Upgradeable?\tDampened to Shatterbow"),
        (1238, "Dampened Shatterbow", 629307, 0, 0, "Dampened", [], "Upgradeable?\tDampened to Shatterbow"),
    )
    assert roster[515] == roster[516]
    assert roster[1237] == roster[1238]
    for index, name, revision, pos, raw_pos, label, residual, qualifier in cases:
        item = roster[index]
        meta = metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        occurrence = next(o for o in proof["occurrences"] if o["raw"] == raw_pos)
        assert item["name"] == name and item["affixes"] == residual
        assert meta["revid"] == proof["revision"] == direct[name]["revision"] == revision
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (pos, raw_pos, label)
        if qualifier is not None:
            assert occurrence["source_note"] == qualifier
            assert direct[name]["source_notes"] == [qualifier]
        expected = list(residual)
        for o in proof["occurrences"]:
            expected.insert(o["raw"], dict(name="Monstrous Humanoid Bane" if o["kind"] == "direct_ranked_bane_presence" else o["printed"], type="Bool", value=1))
        assert source.restore(item, meta)["affixes"] == expected
        for key in ("printed", "tooltip"):
            bad = deepcopy(proof)
            next(o for o in bad["occurrences"] if o["raw"] == raw_pos)[key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_named_markers_keep_target_proc_and_rune_arm_qualifiers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (7656, "The Faceless Lord's Reach", 718141, 1, "Legendary Slime", None),
        (7657, "The Faceless Lord's Reach", 718141, 1, "Legendary Slime", None),
        (7760, "The Reaper of Lives", 700887, 1, "Murderous Edge", None),
        (4885, "Legendary Quarantine", 690535, 5, "Occasional Overcooling",
         "Required Trait\tArtificer Rune Arm Use"),
    )
    assert roster[7656] == roster[7657]
    for index, name, revision, position, marker, qualifier in cases:
        item = roster[index]
        meta = metadata[name]
        receipt = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name and item["affixes"] == []
        assert meta["revid"] == receipt["revision"] == direct[name]["revision"] == revision
        occurrence = receipt["occurrences"][0]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (position, 0, marker)
        if qualifier is not None:
            assert occurrence["source_note"] == qualifier and direct[name]["source_notes"] == [qualifier]
        assert source.restore(item, meta)["affixes"] == [dict(name=marker, type="Bool", value=1)]
        for key in ("printed", "tooltip"):
            bad = deepcopy(receipt)
            bad["occurrences"][0][key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_quiver_poison_variants_retain_printed_dice_and_tooltips():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (6381, 12, 722401, "Venomed Ammunition - 1d2",
         "Venomed Ammunition - 1d2Venomed Ammunition - 1d2: On Ranged Attack: 1d21 to 2 Poison Damage"),
        (6382, 13, 722403, "Venomed Ammunition - 1d3",
         "Venomed Ammunition - 1d3Venomed Ammunition - 1d3: On Ranged Attack: 1d31 to 3 Poison Damage"),
        (6383, 14, 722404, "Venomed Ammunition - 1d4",
         "Venomed Ammunition - 1d4Venomed Ammunition - 1d4: On Ranged Attack: 1d41 to 4 Poison Damage"),
        (6384, 23, 722405, "Venomed Ammunition - 1d6",
         "Venomed Ammunition - 1d6Venomed Ammunition - 1d6: On Ranged Attack: 1d61 to 6 Poison Damage"),
        (6385, 24, 722406, "Venomed Ammunition - 1d8",
         "Venomed Ammunition - 1d8Venomed Ammunition - 1d8: On Ranged Attack: 1d81 to 8 Poison Damage"),
        (6386, 25, 722407, "Venomed Ammunition - 1d10",
         "Venomed Ammunition - 1d10Venomed Ammunition - 1d10: On Ranged Attack: 1d101 to 10 Poison Damage"),
    )
    for index, ml, revision, marker, tooltip in cases:
        name = f"Quiver of Poison (level {ml})"
        item = roster[index]
        meta = metadata[name]
        receipt = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name and item["affixes"] == []
        assert sum(x["name"] == name for x in roster) == 1
        assert meta["revid"] == receipt["revision"] == direct[name]["revision"] == revision
        assert (meta["ml"], meta["slot"], meta["type"]) == (ml, "Quiver", "Quiver items")
        occurrence = receipt["occurrences"][0]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"], occurrence["tooltip"]) == (0, 0, marker, tooltip)
        assert direct[name]["lines"] == [marker] and direct[name]["tooltips"]["0"] == tooltip
        assert "for as long as this quiver is equipped." in occurrence["source_note"]
        assert "Bug: The Quiver of Poison's poison damage does not appear in the combat log." in direct[name]["source_notes"]
        assert source.restore(item, meta)["affixes"] == [dict(name=marker, type="Bool", value=1)]
        for key in ("printed", "tooltip"):
            bad = deepcopy(receipt)
            bad["occurrences"][0][key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_misc_named_flags_retain_printed_fields_and_qualifiers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (3319, "Infused Chaosrobe", 708654, 3, 1,
         "Power Drain", "Power DrainPower Drain: This item reserves some of your power in order to function. You lose 30 maximum spell points (or up to 60 if you are a Sorcerer or Favored Soul).", "You can remove the Power Drain penalty with a Sustaining Symbiont."),
        (4499, "Legendary Grip of the Marilith", 707235, 2, 0,
         "Improved Metamagic: Heighten", "Improved Metamagic: HeightenImproved Metamagic: Heighten: Your Heighten Metamagic costs 1 less Spell Point to use per spellcast.", None),
        (2194, 'Epic Ring of Spell Storing', 630325, 0, 0,
         'Major Mnemonic Aid (CL:15, 3/day)', 'Major  Mnemonic AidRestores 105-600 spell points.Caster level: 15 ~ - ~ ~ - ~ ~ - ~ ~ - ~  Charges: 3 (3/day) (CL:15, 3/day)', "This ring is capable of storing the magical energy necessary to cast spells. When the ring is activated the wearer's store of power is replenished enough to cast a Level 4 Spell."),
        (4929, "Legendary Ring of Spell Storing", 704131, 0, 0,
         "Major Mnemonic Aid (CL:15, 5/day)", "Major  Mnemonic AidRestores 105-600 spell points.Caster level: 15 ~ - ~ ~ - ~ ~ - ~ ~ - ~  Charges: 5 (5/day)", "When the ring is activated the wearer's store of power is replenished enough to cast a Level 4 Spell."),
        (3007, "Greatclub of the Scrag", 713466, 3, 0,
         "Regeneration", " Regeneration Regeneration: Causes the wearer to regenerate 1 hit point a minute using positive energy.", "Cleansed version of Dampened Greatclub of the Scrag"),
        (565, "Bottled Fear", 720460, 0, 0,
         "AoE Phantasmal Killer", "Phantasmal KillerPhantasmal KillerCaster level: 10", "A glass flask filled with writhing vapor. When it breaks on impact, nearby enemies are subjected to a Phantasmal Killer effect. (Creates a phantasmal image of the most fearsome creature imaginable by forming the fears of the enemy's subconscious mind into something that its conscious mind can visualize. Enemies must make a Will save to disbelieve the spell and then a Fortitude save or die from fear. A successful Fortitude save still results in 3d6 damage."),
    )
    for index, name, revision, position, raw_position, marker, tooltip, qualifier in cases:
        item, meta = roster[index], metadata[name]
        receipt = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name
        assert meta["revid"] == receipt["revision"] == direct[name]["revision"] == revision
        i = 1 if name == "Infused Chaosrobe" else 0
        occurrence = receipt["occurrences"][i]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"], occurrence["tooltip"]) == (position, raw_position, marker, tooltip)
        assert direct[name]["lines"][position] == marker and direct[name]["tooltips"][str(position)] == tooltip
        if qualifier is not None:
            assert occurrence["source_note"] == qualifier and qualifier in direct[name]["source_notes"]
        restored = source.restore(item, meta)["affixes"]
        assert restored[raw_position] == dict(name=marker, type="Bool", value=1)
        if name == "Infused Chaosrobe":
            assert restored == [dict(name="Lesser Evocation Augmentation", value="9"), dict(name="Power Drain", type="Bool", value=1)] and item["affixes"] == []
        else:
            assert restored[:raw_position] + restored[raw_position+1:] == item["affixes"]
        for key in ("printed", "tooltip"):
            bad = deepcopy(receipt)
            bad["occurrences"][i][key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_war_wizard_flags_preserve_elemental_and_set_presence_exactly():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (8105, "War Wizard's Amulet", 690579, (
            (2, 0, "Greater Elemental Spell Power", "Greater Elemental Spell PowerGreater Elemental Spell Power: Harnessing a small amount of the power and potential of the raw elements, this item gives you a +100 bonus to your maximum spell points. This stacks with all other bonuses except Greater Elemental Spell Power."),
            (3, 1, "Battle Arcanist", "Battle ArcanistBattle Arcanist: When all three items from the set are equipped, you will gain a 10% Enhancement discount to the Spell Point cost of all your spells."),
        )),
        (8106, "War Wizard's Bracers", 635768, (
            (2, 0, "Elemental Spell Power", "Elemental Spell PowerElemental Spell Power: Harnessing a small amount of the power and potential of the raw elements, this item gives you a +50 bonus to your maximum spell points. This stacks with all other bonuses except  Elemental Spell Power."),
            (4, 1, "Battle Arcanist", "Battle ArcanistBattle Arcanist: When all three items from the set are equipped, you will gain a 10% Enhancement discount to the Spell Point cost of all your spells."),
        )),
    )
    for index, name, revision, fields in cases:
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name and item["affixes"] == []
        assert meta["revid"] == proof["revision"] == direct[name]["revision"] == revision
        assert len(proof["occurrences"]) == len(fields)
        assert source.restore(item, meta)["affixes"] == [dict(name=f[2], type="Bool", value=1) for f in fields]
        for j, (position, raw, printed, tooltip) in enumerate(fields):
            o = proof["occurrences"][j]
            assert (o["position"], o["raw"], o["printed"], o["tooltip"]) == (position, raw, printed, tooltip)
            assert direct[name]["lines"][position] == printed and direct[name]["tooltips"][str(position)] == tooltip
            for key in ("printed", "tooltip"):
                bad = deepcopy(proof)
                bad["occurrences"][j][key] += " "
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_heighten_variants_preserve_independently_observed_fields():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    printed = "Improved Metamagic: Heighten"
    tooltip = "Improved Metamagic: HeightenImproved Metamagic: Heighten: Your Heighten Metamagic costs 1 less Spell Point to use per spellcast."
    for index, name, revision, position in (
        (3083, "Grip of the Marilith", 707249, 2),
        (6566, "Ring of the Green Abishai", 690558, 3),
        (2203, "Epic Ring of the Green Abishai", 690517, 3),
        (4943, "Legendary Ring of the Green Abishai", 690539, 3),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name and not item["affixes"]
        assert meta["revid"] == proof["revision"] == direct[name]["revision"] == revision
        (o,) = proof["occurrences"]
        assert (o["position"], o["raw"], o["printed"], o["tooltip"]) == (position, 0, printed, tooltip)
        assert direct[name]["lines"][position] == printed and direct[name]["tooltips"][str(position)] == tooltip
        assert source.restore(item, meta)["affixes"] == [dict(name=printed, type="Bool", value=1)]
        for key in ("printed", "tooltip"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_gaze_marro_staff_dagger_exact_flags_preserve_residual_order():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (268, "Attunement's Gaze", 691213, 3, 1,
         "Improved Metamagic: Heighten", "Improved Metamagic: HeightenImproved Metamagic: Heighten: Your Heighten Metamagic costs 1 less Spell Point to use per spellcast."),
        (5695, "Marro, the Bone of Demons", 633431, 5, 0,
         "Greater Elemental Spell Power", "Greater Elemental Spell PowerGreater Elemental Spell Power: Harnessing a small amount of the power and potential of the raw elements, this item gives you a +100 bonus to your maximum spell points. This stacks with all other bonuses except Greater Elemental Spell Power."),
        (73, "Alarphon's Staff", 741975, 2, 0,
         "Elemental Manipulation", "Elemental ManipulationElemental Manipulation: This item provides a +90 Equipment bonus to your Acid, Cold, Electric, and Fire Spell Power."),
        (3944, "Legendary Dagger of the Liturgist", 687362, 3, 1,
         "Blood Rage", "Blood RageBlood Rage: Anytime you are hit there is a chance that you will fall into a Blood Rage. Blood Rage gives up to a +8 bonus to Strength and Constitution but will also cause short periods of lethargy when your lust for blood becomes sated."),
    )
    for index, name, revision, position, raw_position, printed, tooltip in cases:
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == direct[name]["revision"] == revision
        o = next(o for o in proof["occurrences"] if o["table"] == source.DIRECT_FLAGS and o["position"] == position)
        assert (o["position"], o["raw"], o["printed"], o["tooltip"]) == (position, raw_position, printed, tooltip)
        assert direct[name]["lines"][position] == printed and direct[name]["tooltips"][str(position)] == tooltip
        restored = source.restore(item, meta)["affixes"]
        assert restored[raw_position] == dict(name=printed, type="Bool", value=1)
        owned = {o["raw"] for o in proof["occurrences"]}
        if index == 268:
            assert item["affixes"] == []
            assert restored[0] == dict(name="Efficient Metamagic - Embolden", type="Enhancement", value="2")
            owned.add(proof["metamagic"]["raw"])
        assert [a for i,a in enumerate(restored) if i not in owned] == item["affixes"]
        for key in ("printed", "tooltip"):
            bad = deepcopy(proof)
            target = next(o for o in bad["occurrences"] if o["table"] == source.DIRECT_FLAGS and o["position"] == position)
            target[key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_robe_docent_fleshshapers_and_blood_rage_exact_fields():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (8107, "War Wizard's Robes", 708669, 4, 0, "Battle Arcanist", "Battle ArcanistBattle Arcanist: When all three items from the set are equipped, you will gain a 10% Enhancement discount to the Spell Point cost of all your spells.", None),
        (3318, "Infused Chaos Docent", 687196, 3, 1, "Power Drain", "Power DrainPower Drain: This item reserves some of your power in order to function. You lose 30 maximum spell points (or up to 60 if you are a Sorcerer or Favored Soul).", None),
        (2688, "Fleshshaper's Brigandine", 708282, 5, 1, "Power Drain", "Power DrainPower Drain: This item reserves some of your power in order to function. You lose 30 maximum spell points (or up to 60 if you are a Sorcerer or Favored Soul).", "You can remove the Power Drain penalty with a Sustaining Symbiont."),
        (2689, "Fleshshaper's Docent", 630955, 5, 1, "Power Drain", "Power DrainPower Drain: This item reserves some of your power in order to function. You lose 30 maximum spell points (or up to 60 if you are a Sorcerer or Favored Soul).", "You can remove the Power Drain penalty with a Sustaining Symbiont."),
        (502, "Blood-Stained Doctor's Gloves", 685039, 3, 0, "Blood Rage", "Blood RageBlood Rage: Anytime you are hit there is a chance that you will fall into a Blood Rage. Blood Rage gives up to a +8 bonus to Strength and Constitution but will also cause short periods of lethargy when your lust for blood becomes sated.", None),
        (6803, "Scourge Choker", 634531, 1, 0, "Blood Rage", "Blood RageBlood Rage: Anytime you are hit there is a chance that you will fall into a Blood Rage. Blood Rage gives up to a +8 bonus to Strength and Constitution but will also cause short periods of lethargy when your lust for blood becomes sated.", None),
    )
    for index, name, revision, position, raw, printed, tooltip, note in cases:
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == direct[name]["revision"] == revision
        i = 1 if name == "Infused Chaos Docent" else 0
        assert len(proof["occurrences"]) == i + 1
        o = proof["occurrences"][i]
        assert (o["position"], o["raw"], o["printed"], o["tooltip"]) == (position, raw, printed, tooltip)
        assert direct[name]["lines"][position] == printed and direct[name]["tooltips"][str(position)] == tooltip
        if note is not None:
            assert o["source_note"] == note and note in direct[name]["source_notes"]
        restored = source.restore(item, meta)["affixes"]
        assert restored[raw] == dict(name=printed, type="Bool", value=1)
        if name == "Infused Chaos Docent":
            assert restored == [dict(name="Lesser Evocation Augmentation", value="9"), dict(name="Power Drain", type="Bool", value=1)] and item["affixes"] == []
        else:
            assert restored[:raw] + restored[raw+1:] == item["affixes"]
        for key in ("printed", "tooltip"):
            bad = deepcopy(proof)
            bad["occurrences"][i][key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_cloven_and_sun_soul_exact_flags_preserve_per_host_conditions():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    assert roster[1006] == roster[1007]
    cases = (
        (1006, "Cloven-jaw Longbow", 629073, 1, "Force", "ForceForce: This weapon is humming with magical force. It deals an additional 1d61 to 6 force damage on a successful hit."),
        (1007, "Cloven-jaw Longbow", 629073, 1, "Force", "ForceForce: This weapon is humming with magical force. It deals an additional 1d61 to 6 force damage on a successful hit."),
        (441, "Belt of the Sun Soul", 628550, 3, "Way of the Sun Soul", "Way of the Sun SoulWay of the Sun Soul: When all three item from the set are equipped and you are in a centered state, you will gain +2 artifact bonus to To-Hit and Damage rolls. In addition, when you roll a natural 20 on an attack roll that is confirmed as a critical hit, you will gain temporary benefit based on the elemental stance you are in, if any."),
        (613, "Bracers of the Sun Soul", 628741, 3, "Way of the Sun Soul", "Way of the Sun SoulWay of the Sun Soul: When all three item from the set are equipped and you are in a centered state, you will gain +2 artifact bonus to To-Hit and Damage rolls. In addition, when you roll a natural 20 on an attack roll that is confirmed as a critical hit, you will gain temporary benefit based on the elemental stance you are in, if any."),
    )
    for index, name, revision, position, printed, tooltip in cases:
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == direct[name]["revision"] == revision
        (o,) = proof["occurrences"]
        assert (o["position"], o["raw"], o["printed"], o["tooltip"]) == (position, 0, printed, tooltip)
        assert direct[name]["lines"][position] == printed and direct[name]["tooltips"][str(position)] == tooltip
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=printed, type="Bool", value=1)]
        for key in ("printed", "tooltip"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_melody_and_sunken_markers_preserve_exact_source_position():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))
    cases = (
        (2866, 'Glittering Waistwrap', 631119, 3, 0, 'Melody: Bulwark', 'Melody: BulwarkMelody: Bulwark: Your Inspire Greatness grants you and your allies an additional +3 PRR.', 'https://ddowiki.com/index.php?title=Item:Glittering_Waistwrap&oldid=631119'),
        (4375, 'Legendary Glittering Waistwrap', 632337, 3, 0, 'Melody: Bulwark', 'Melody: BulwarkMelody: Bulwark: Your Inspire Greatness grants you and your allies an additional +3 PRR.', 'https://ddowiki.com/index.php?title=Item:Legendary_Glittering_Waistwrap&oldid=632337'),
        (5165, 'Legendary Song-Chime Locket', 632962, 3, 0, 'Melody: Bulwark', 'Melody: BulwarkMelody: Bulwark: Your Inspire Greatness grants you and your allies an additional +3 PRR.', 'https://ddowiki.com/index.php?title=Item:Legendary_Song-Chime_Locket&oldid=632962'),
        (7401, 'Sunken Obscurity', 672483, 6, 1, 'Inevitable Balance', 'Inevitable BalanceInevitable Balance: Your represent balance beneath the depths... +5 Melee Power, 5% Doublestrike, Your Sneak Attacks do additional Bane damage', 'https://ddowiki.com/index.php?title=Item:Sunken_Obscurity&oldid=672483'),
        (5218, 'Legendary Sunken Obscurity', 672470, 6, 1, 'Legendary Inevitable Balance', 'Legendary Inevitable BalanceLegendary Inevitable Balance: You represent balance beneath the depths... +10 Melee Power, 10% Doublestrike, Your Sneak Attacks do additional Bane damage', 'https://ddowiki.com/index.php?title=Item:Legendary_Sunken_Obscurity&oldid=672470'),
        (5216, 'Legendary Sunken Blasphemy', 672469, 6, 0, 'Legendary Inevitable Balance', 'Legendary Inevitable BalanceLegendary Inevitable Balance: You represent balance beneath the depths... +10 Melee Power, 10% Doublestrike, Your Sneak Attacks do additional Bane damage', 'https://ddowiki.com/index.php?title=Item:Legendary_Sunken_Blasphemy&oldid=672469'),
        (515, 'Bloody War Bow', 628632, 1, 0, 'Crippling', 'CripplingCrippling: A crippling weapon is infused with binding power so that when a target is critically hit their movement is slowed by half.Note: Real slowdown is only 25%', 'https://ddowiki.com/index.php?title=Item:Bloody_War_Bow&oldid=628632'),
        (516, 'Bloody War Bow', 628632, 1, 0, 'Crippling', 'CripplingCrippling: A crippling weapon is infused with binding power so that when a target is critically hit their movement is slowed by half.Note: Real slowdown is only 25%', 'https://ddowiki.com/index.php?title=Item:Bloody_War_Bow&oldid=628632'),
        (515, 'Bloody War Bow', 628632, 4, 2, 'Life Shield (Weapon)', 'Life Shield (Weapon)Life Shield (Weapon): Every time you are hit while wielding a Life Shield weapon there is a 10% chance you gain 15 temporary hitpoints that last for up to 1 minute.', 'https://ddowiki.com/index.php?title=Item:Bloody_War_Bow&oldid=628632'),
        (516, 'Bloody War Bow', 628632, 4, 2, 'Life Shield (Weapon)', 'Life Shield (Weapon)Life Shield (Weapon): Every time you are hit while wielding a Life Shield weapon there is a 10% chance you gain 15 temporary hitpoints that last for up to 1 minute.', 'https://ddowiki.com/index.php?title=Item:Bloody_War_Bow&oldid=628632'),
        (7399, 'Sunken Blasphemy', 672482, 6, 0, 'Inevitable Balance', 'Inevitable BalanceInevitable Balance: Your represent balance beneath the depths... +5 Melee Power, 5% Doublestrike, Your Sneak Attacks do additional Bane damage', 'https://ddowiki.com/index.php?title=Item:Sunken_Blasphemy&oldid=672482'),
        (7402, 'Sunken Radiance', 672484, 6, 0, 'Inevitable Balance', 'Inevitable BalanceInevitable Balance: Your represent balance beneath the depths... +5 Melee Power, 5% Doublestrike, Your Sneak Attacks do additional Bane damage', 'https://ddowiki.com/index.php?title=Item:Sunken_Radiance&oldid=672484'),
        (7404, 'Sunken Virtue', 672485, 6, 0, 'Inevitable Balance', 'Inevitable BalanceInevitable Balance: Your represent balance beneath the depths... +5 Melee Power, 5% Doublestrike, Your Sneak Attacks do additional Bane damage', 'https://ddowiki.com/index.php?title=Item:Sunken_Virtue&oldid=672485'),
        (5221, 'Legendary Sunken Virtue', 672472, 6, 0, 'Legendary Inevitable Balance', 'Legendary Inevitable BalanceLegendary Inevitable Balance: You represent balance beneath the depths... +10 Melee Power, 10% Doublestrike, Your Sneak Attacks do additional Bane damage', 'https://ddowiki.com/index.php?title=Item:Legendary_Sunken_Virtue&oldid=672472'),
    )
    for index, name, revision, position, raw, printed, tooltip, url in cases:
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == direct[name]["revision"] == revision
        assert direct[name]["source_revision_url"] == url
        o = next(o for o in proof["occurrences"] if o["raw"] == raw)
        assert (o["position"], o["raw"], o["printed"], o["tooltip"]) == (position, raw, printed, tooltip)
        assert direct[name]["lines"][position] == printed and direct[name]["tooltips"][str(position)] == tooltip
        restored = source.restore(item, meta)["affixes"]
        assert restored[raw] == dict(name=printed, type="Bool", value=1)
        positions = {o["raw"] for o in proof["occurrences"]}
        assert [grant for i, grant in enumerate(restored) if i not in positions] == item["affixes"]
        if name == "Bloody War Bow":
            assert item["affixes"] == []
        for key in ("printed", "tooltip"):
            bad = deepcopy(proof)
            next(o for o in bad["occurrences"] if o["raw"] == raw)[key] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_sunken_improved_deception_explicit_bluff_not_proc_damage():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    passive = source._rows(source.SHARD / (source.DIRECT_PASSIVE + ".json"))
    tip = "Improved DeceptionImproved Deception: This item makes your weapons hard to focus upon and thus provides a +5 enhancement bonus to Bluff checks. In addition, while using this item your weapons have a chance to envelop the target in darkness, making them vulnerable to sneak attacks for a short time."
    for index, name, revision, marker in (
        (7401, "Sunken Obscurity", 672483, "Inevitable Balance"),
        (5218, "Legendary Sunken Obscurity", 672470, "Legendary Inevitable Balance"),
    ):
        item = roster[index]
        meta = metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert meta["revid"] == proof["revision"] == passive[name]["revision"] == revision
        assert passive[name]["source_revision_url"].endswith(f"&oldid={revision}")
        assert proof["occurrences"][0] == dict(table=source.DIRECT_PASSIVE, position=3, raw=0, kind="direct_passive", printed="Improved Deception", tooltip=tip)
        assert passive[name]["tooltips"]["3"] == tip and passive[name]["lines"][3] == "Improved Deception"
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Improved Deception", type="Enhancement", value="5"),
            dict(name=marker, type="Bool", value=1),
        ]
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = tip.replace("Bluff checks", "damage")
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_bloody_war_bow_preserves_exact_ranked_bane_source_and_legacy_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    name = "Bloody War Bow"
    meta = metadata[name]
    proof = source._rows(source.RECEIPTS)[name]
    assert roster[515] == roster[516]
    assert roster[515]["affixes"] == []
    assert meta["revid"] == proof["revision"] == 628632
    o = proof["occurrences"][1]
    tip = 'Monstrous Humanoid Bane 3Monstrous Humanoid Bane 3: This weapon is attuned specifically to hunt those who are descended from monsters dealing an additional 3d10 bane damage vs. Monstrous Humanoids.'
    assert o == dict(table=source.DIRECT_FLAGS, position=3, raw=1, kind="direct_ranked_bane_presence", printed="Monstrous Humanoid Bane 3", tooltip=tip)
    direct = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
    assert direct["lines"][3] == "Monstrous Humanoid Bane 3" and direct["tooltips"]["3"] == tip
    result = source.restore(roster[515], meta)["affixes"]
    assert result == [dict(name=n, type="Bool", value=1) for n in ("Crippling", "Monstrous Humanoid Bane", "Life Shield (Weapon)")]
    for key in ("printed", "tooltip"):
        bad = deepcopy(proof)
        bad["occurrences"][1][key] += " "
        with TestCase().assertRaises(ValueError):
            source.restore(dict(roster[515], literal_wiki_source=source.digest(bad)), meta, bad)

def test_void_conjure_ice_arrow_requires_exact_clicky_identity_and_charges():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]["Void, the Endless Cold"]
    proof = source._rows(source.RECEIPTS)["Void, the Endless Cold"]
    evidence = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))["Void, the Endless Cold"]
    assert proof["revision"] == meta["revid"] == evidence["revision"] == 635734
    assert evidence["lines"][4] == "Conjure Ice Arrow — 1 Charges (Recharged/Day:1)"
    assert evidence["tooltips"]["4"] == "Conjure Ice ArrowConjure Ice ArrowCharges: 1 (1/day)"
    for index in (8086, 8087):
        item = roster[index]
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Conjure Ice Arrow clicky", type="Bool", value=1)]
        for key, altered in (("charges", 2), ("recharge_per_day", 2), ("category", "/page/Category:Conjure_Ice_Arrow_items"), ("tooltip", "Conjure Ice Arrow")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = altered
            with TestCase().assertRaisesRegex(ValueError, "activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_brine_pinned_roman_lore_reads_exact_order_and_type_from_original_revision():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    item = roster[661]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert item["name"] == "Brine Shaman's Staff"
    assert proof["revision"] == meta["revid"] == 628794
    assert item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Cold Lore", type="Equipment", value="1"),
        dict(name="Lightning Lore", type="Equipment", value="1"),
    ]
    for i in (0, 1):
        bad = deepcopy(proof)
        bad["occurrences"][i]["member"]["numeral"] = "II"
        with TestCase().assertRaisesRegex(ValueError, "Roman Lore"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        bad = deepcopy(proof)
        bad["occurrences"][i]["lore_receipt"] += "x"
        with TestCase().assertRaisesRegex(ValueError, "Roman Lore"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_signet_and_shroud_roman_lore_preserve_original_order_and_scope():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, expected in (
        (7056, "Signet of the Shining Sun", 634762, [dict(name="Healing Lore", type="Equipment", value="6"), dict(name="Amaunator's Blessing", type="Bool", value=1)]),
        (7025, "Shroud of the Abbot", 708661, [dict(name="Negative Lore", type="Equipment", value="5"), dict(name="Lightning Lore", type="Equipment", value="5")]),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert source.restore(item, meta)["affixes"] == expected
        for o in proof["occurrences"]:
            bad = deepcopy(proof)
            selected = next(x for x in bad["occurrences"] if x["raw"] == o["raw"])
            if o["kind"] == "pinned_roman_lore":
                selected["member"]["category"] += " "
                with TestCase().assertRaisesRegex(ValueError, "Roman Lore"):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
            else:
                assert name == "Signet of the Shining Sun" and o["kind"] == "direct_passive"
                for field in ("tooltip", "rank_categories", "position", "raw"):
                    altered = deepcopy(proof)
                    altered["occurrences"][1][field] = "changed"
                    with TestCase().assertRaises(ValueError):
                        source.restore(dict(item, literal_wiki_source=source.digest(altered)), meta, altered)


def test_tattered_gloves_and_lindal_direct_fields_keep_literal_type_and_rank():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, expected in (
        (7546, "Tattered Gloves", 635252, [dict(name="Power", type="Enhancement", value="2"), dict(name="Fire Lore", type="Equipment", value="2")]),
        (5504, "Lindal's Mighty Belt", 633258, [dict(name="Extra Lay on Hands", value="3"), dict(name="Smite Evil Charges", type="Untyped", value="3")]),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert source.restore(item, meta)["affixes"] == expected
        # Missing bonus type is kept missing; the neighboring smite isn't migrated.
        assert len(item["affixes"]) == (1 if index == 5504 else 0)
        for o in proof["occurrences"]:
            bad = deepcopy(proof)
            next(x for x in bad["occurrences"] if x["raw"] == o["raw"])["tooltip"] += " "
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_intricate_and_heirloom_exact_fields_leave_untyped_extend_and_proc_numbers_uninferred():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, expected in (
        (3333, "Intricate Lenses", 631572, [dict(name="Intelligence", type="Enhancement", value="6"), dict(name="Efficient Metamagic - Extend", type="Enhancement", value="2")]),
        (22, "+5 Heirloom Spelltouched Dart", 668202, [dict(name="Steam", type="Bool", value=1), dict(name="Strength Sapping", type="Bool", value=1)]),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert source.restore(item, meta)["affixes"] == expected
        assert item["affixes"] == []
        for o in proof["occurrences"]:
            bad = deepcopy(proof)
            next(x for x in bad["occurrences"] if x["raw"] == o["raw"])["tooltip"] += " "
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_power_pair_preserves_exact_rank_and_existing_no_minimum_level_receipt():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, rank in (
        (1197, "Crystallized Widow's Eye", 629265, "10"),
        (8178, "Witchdoctor's Mantle", 635841, "2"),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["name"] == name and proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Power", type="Enhancement", value=rank)]
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] += " "
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        if index == 8178:
            for field, value in (("wiki_minimum_level_literal", "1"), ("level_identity_receipt", "changed")):
                bad = deepcopy(proof)
                bad["occurrences"][0][field] = value
                with TestCase().assertRaisesRegex(ValueError, "minimum-level"):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_arcane_goggles_power_preserves_original_order_and_literal_no_minimum_level():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    item = roster[174]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert item["name"] == "Arcane Goggles"
    assert proof["revision"] == meta["revid"] == 628287
    assert item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Concentration", type="Competence", value="3"),
        dict(name="Power", type="Enhancement", value="1"),
    ]
    for field, value in (("wiki_minimum_level_literal", "1"), ("level_category_row", "changed"), ("tooltip", "Power I")):
        bad = deepcopy(proof)
        bad["occurrences"][1][field] = value
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_legacy_cavalry_resistance_keeps_untyped_false_life_and_upgrades_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, value in (
        (818, "Cavalry Plate (legacy) (level 16)", 708410, "4"),
        (1886, "Epic Cavalry Plate (legacy) (level 20)", 708416, "5"),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == [dict(name="False Life", type="Enhancement", value="30")]
        assert source.restore(item, meta)["affixes"] == [
            dict(name="False Life", type="Enhancement", value="30"),
            dict(name="Resistance", type="Resistance", value=value),
        ]
        assert proof["occurrences"][0]["position"] == 5
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] += " "
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_draconic_and_molb_wiki_passives_preserve_exact_type_and_lore_rank():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, expected in (
        (1522, "Draconic Necklace", 629595, [dict(name="Constitution", type="Enhancement", value="6")]),
        (5797, "Molb's Fist", 633513, [dict(name="Wizardry", type="Enhancement", value="2"), dict(name="Cold Lore", type="Equipment", value="3")]),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert source.restore(item, meta)["affixes"] == expected
        bad = deepcopy(proof)
        next(o for o in bad["occurrences"] if o["kind"] == "direct_passive")["tooltip"] += " "
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        if index == 5797:
            assert item["affixes"] == []
            bad = deepcopy(proof)
            next(o for o in bad["occurrences"] if o["kind"] == "direct_passive")["lore_member"]["numeral"] = "II"
            with TestCase().assertRaisesRegex(ValueError, "Roman Lore"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_bold_trinket_variant_damage_bonus_is_exact_competence_one():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision in (
        (3010, "Greater Bold Trinket", 631232),
        (5452, "Lesser Bold Trinket", 633209),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Deadly", type="Competence", value="1")]
        assert proof["occurrences"][0]["position"] == 1
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = "Damage Bonus +1"
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_enhanced_phiarlan_exact_infobox_and_passive_absorption_receipts():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_armor_effects as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    rows = source.armor_effect_hosts()
    for index, name, rev in (
        (1795, "Enhanced Phiarlan Veil Shield (angular)", 675788),
        (1796, "Enhanced Phiarlan Veil Shield (round)", 675793),
    ):
        item, meta, row = roster[index], metadata[name], rows[name]
        assert item["name"] == name and row["revision"] == meta["revid"] == rev
        assert item["affixes"] == []
        expected = [dict(name="Armor Class", type="Shield", value="6"),
                    dict(name="Absorb Enchantment Spells clicky", type="Bool", value=1)]
        assert source.restore(item, row, meta) == expected
        for key, value in (
            ("shield_bonus_cells", ["Shield Bonus", "+7"]),
            ("absorb_receipt", dict(row["absorb_receipt"], charges=6)),
            ("absorb_receipt", dict(row["absorb_receipt"], recharge_per_day=4)),
            ("absorb_receipt", dict(row["absorb_receipt"], category="Absorb Enchantment Spells clicky items")),
        ):
            bad = dict(row, **{key: value})
            with TestCase().assertRaisesRegex(ValueError, "Enhanced Phiarlan shield"):
                source.restore(dict(item, armor_effect_source=source.signature(bad, [], item["affix_carrier_source"])), bad, meta)


def test_duskbone_ring_variants_keep_exact_profane_hardened_exterior():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision in (
        (1682, "Duskbone Ring", 629682),
        (4157, "Legendary Duskbone Ring", 632143),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Hardened Exterior", type="Profane", value="2")]
        assert proof["occurrences"][0]["position"] == 3
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = "Hardened Exterior 2"
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_karissa_goggles_keep_exact_bluff_and_hold_conflicting_diversion():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, bluff, diversion in (
        (3407, "Karissa's Goggles", 685240, "7", "2"),
        (4600, "Legendary Karissa's Goggles", 685377, "21", "11"),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == [dict(name="Diversion", type="Insight", value=diversion)]
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Improved Deception", type="Enhancement", value=bluff),
            dict(name="Diversion", type="Insight", value=diversion),
        ]
        assert proof["occurrences"][0]["position"] == 2
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = "Improved Deception"
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_increased_potential_exact_orb_shield_infobox():
    from unittest import TestCase
    from src import wiki_armor_effects as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, rev, amount in (
        (3299, "Increased Potential", 690650, "3"),
        (2089, "Epic Increased Potential", 690652, "6"),
        (1266, "Death's Handiwork", 690654, "3"),
        (3960, "Legendary Death's Handiwork", 690658, "6"),
    ):
        item, meta, row = roster[index], metadata[name], source.armor_effect_hosts()[name]
        assert item["name"] == name and row["revision"] == meta["revid"] == rev
        assert item["affixes"] == []
        assert source.restore(item, row, meta) == [dict(name="Armor Class", type="Shield", value=amount)]
        resolved = dict(item, url=row["url"])
        resolved.pop("url_source")
        assert source.restore(resolved, row, meta) == [dict(name="Armor Class", type="Shield", value=amount)]
        with TestCase().assertRaisesRegex(ValueError, "changed armor effect receipt"):
            source.restore(dict(resolved, url="/page/Item:Wrong"), row, meta)
        with TestCase().assertRaisesRegex(ValueError, "exact orb shield"):
            source.restore(dict(item, url_source="wrong"), row, meta)
        for key, value in (("shield_bonus_cells", ["Orb Bonus", "+" + amount]),
                           ("infobox_shield_bonus", 7), ("wiki_type", "Large Shield"),
                           ("positions", [[0, 0]])):
            bad = dict(row, **{key: value})
            with TestCase().assertRaisesRegex(ValueError, "exact orb shield"):
                source.restore(dict(item, armor_effect_source=source.signature(bad, [], item["affix_carrier_source"])), bad, meta)


def test_robe_insight_and_giantcraft_docent_exact_distinct_armor():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, category, amount, key, pos in (
        (2212, "Epic Robe of Insight", 630345, "Quality", "4", "quality_correction_note", 4),
        (6608, "Robe of Insight", 708651, "Quality", "2", "quality_correction_note", 4),
        (2813, "Giantcraft Docent", 668404, "Armor", "5", "body_armor_cells", 0),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Armor Class", type=category, value=amount)]
        assert proof["occurrences"][0]["position"] == pos
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_artblade_exact_named_presence_keeps_curse_absorption_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    name = "Reflection of the Artblade"
    item, meta = raw[6450], HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert item["name"] == name and proof["revision"] == meta["revid"] == 634177
    assert item["affixes"] == [dict(name="Curse Absorption clicky", type="Bool", value=1)]
    assert source.restore(item, meta)["affixes"] == [
        dict(name="The Artblade's Gift", type="Bool", value=1),
        *item["affixes"],
    ]
    assert proof["occurrences"][0]["position"] == 3
    bad = deepcopy(proof)
    bad["occurrences"][0]["tooltip"] = "Unconditional spell points"
    with TestCase().assertRaisesRegex(ValueError, "direct literal flag"):
        source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_phinorae_exact_ranked_critical_effects():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, rev, cor, rank, bypass in (
        (928, "Claws of Phinorae", 683319, "7", "3", "9"),
        (3845, "Legendary Claws of Phinorae", 683321, "16", "7", "23"),
    ):
        item, meta = raw[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["affixes"] == [] and proof["revision"] == meta["revid"] == rev
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Corroding", value=cor),
            dict(name="Dragon's Edge", type="Enhancement", value=rank),
        ]
        for k in (0, 1):
            assert proof["occurrences"][k]["position"] == (2, 4)[k]
            wrong = deepcopy(proof)
            wrong["occurrences"][k]["tooltip"] += " on every hit"
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta, wrong)
            wrong = deepcopy(proof)
            wrong["occurrences"][k]["rank_categories"][-1] = "Armor-Piercing - 99% items"
            with TestCase().assertRaisesRegex(ValueError, "changed exact rank"):
                source.restore(dict(item, literal_wiki_source=source.digest(wrong)), meta, wrong)

def test_demonic_resurrector_exact_blighted_lore_keeps_caster_level_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, rev, value, augmentation in (
        (7301, "Staff of the Demonic Resurrector", 699660, "13", "Lesser Arcane Augmentation"),
        (5185, "Legendary Staff of the Demonic Resurrector", 700285, "25", "Arcane Augmentation"),
    ):
        item, meta = raw[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["affixes"] == [dict(name=augmentation, type="Untyped", value="9")]
        assert proof["revision"] == meta["revid"] == rev
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Blighted Lore", type="Equipment", value=value), *item["affixes"],
        ]
        assert proof["occurrences"][0]["position"] == 3
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = "Applies to all schools"
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_creeping_dust_conduits_keep_exact_dual_element_spell_power():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, rev, value in (
        (1141, "Creeping Dust Conduit", 689887, "94"),
        (3909, "Legendary Creeping Dust Conduit", 688276, "142"),
    ):
        item, meta = raw[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["affixes"] == [dict(name="Arcane Augmentation", type="Untyped", value="9")]
        assert proof["revision"] == meta["revid"] == rev
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Power of Creeping Dust", type="Equipment", value=value), *item["affixes"],
        ]
        assert proof["occurrences"][0]["position"] == 3
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = "Universal Spell Power"
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_artblade_helms_exact_dual_element_spell_power():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, rev, value in (
        (3194, "Helm of the Artblade", 685230, "87"),
        (4541, "Legendary Helm of the Artblade", 685368, "156"),
    ):
        item, meta = raw[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["affixes"] == [] and item.get("rare") is True
        assert proof["revision"] == meta["revid"] == rev
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Power of Creeping Dust", type="Equipment", value=value),
        ]
        assert proof["occurrences"][0]["position"] == 0
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] += " and Fire"
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_sign_of_xoriat_exact_separate_trait_and_shout():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[7042]
    meta = HM.load()["records"]["Sign of Xoriat"]
    proof = source._rows(source.RECEIPTS)["Sign of Xoriat"]
    assert item["affixes"] == []
    assert proof["revision"] == meta["revid"] == 634749
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Required Trait: Chaotic (UMD", value="20"),
        dict(name="Shout clicky", type="Bool", value=1),
    ]
    for i in (0, 1):
        bad = deepcopy(proof)
        bad["occurrences"][i]["tooltip"] += " changed"
        with TestCase().assertRaisesRegex(ValueError, "exact trait or activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_adherent_pendants_exact_class_requirement_keeps_action_boost_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, umd in (
        (50, "Adherent's Pendant", 628161, "0"),
        (1810, "Epic Adherent's Pendant", 629817, "16"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == [dict(name="Action Boost Charges", type="Enhancement", value="3")]
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Required Class: Paladin (UMD", value=umd), *item["affixes"],
        ]
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] += " changed"
        with TestCase().assertRaisesRegex(ValueError, "changed direct class requirement"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_entropic_heartstones_exact_chaotic_trait():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev in (
        (1803, "Entropic Heartstone", 629812),
        (4184, "Legendary Entropic Heartstone", 632167),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Required Trait: Chaotic (UMD", value="0"),
        ]
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = "Required Trait: Lawful (UMD: 0)"
        with TestCase().assertRaisesRegex(ValueError, "changed exact docent trait"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_chaosgarde_and_remlins_step_exact_lawful_trait():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev in ((863, "Chaosgarde", 628940), (6457, "Remlin's Step", 634183)):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [
            dict(name="Required Trait: Lawful (UMD", value="20"),
        ]
        bad = deepcopy(proof)
        bad["occurrences"][0]["tooltip"] = "Required Trait: Chaotic (UMD: 20)"
        with TestCase().assertRaisesRegex(ValueError, "changed exact lawful trait"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_magi_class_and_starter_mace_fields():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, expected in (
        (6634, "Robe of the Magi", 708657, [dict(name="Class Required: Wizard, Sorcerer, Bard (UMD", value="0")]),
        (7, "+1 Starter Heavy Mace", 627668, [
            dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+1"),
            dict(name="Starter", type="Bool", value=1),
        ]),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == expected
        for i in range(len(proof["occurrences"])):
            bad = deepcopy(proof)
            bad["occurrences"][i]["tooltip"] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_divine_artillery_exact_eldritch_rank_keeps_deception_held():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, deception, eldritch in (
        (1464, "Divine Artillery", 666220, "3", "3"),
        (1951, "Epic Divine Artillery", 666232, "9", "6"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == [dict(name="Deception", value=deception)]
        assert source.restore(item, meta)["affixes"] == [
            *item["affixes"], dict(name="Eldritch", value=eldritch),
        ]
        for field in ("tooltip", "rank_category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_legendary_blood_of_demons_exact_presence_keeps_raging_strength_held():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item = raw[5291]
    meta = metadata[item["name"]]
    assert meta["revid"] == 699724 and item["rare"] is True
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert item["affixes"] == [dict(name="Raging Strength", type="Untyped", value="3")]
    assert source.restore(item, meta)["affixes"] == [dict(name="Bloodrage", type="Bool", value=1), *item["affixes"]]
    assert raw[7599]["affixes"] == [dict(name="Raging Strength", type="Untyped", value="1")]
    for key in ("tooltip", "category"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] += " changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact enhanced bloodrage"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_emerald_claw_amulet_and_headmans_hood_exact_separate_fear_clickies():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell in (
        (1776, "Emerald Claw Amulet", 629776, "Cause Fear"),
        (3156, "Headman's Hood", 631378, "Fear"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for key in ("tooltip", "category", "charges", "caster_level", "uses_per_day", "printed_recharge_per_day"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact fear activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_hooves_of_orcus_exact_shadow_walk_remains_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item = raw[3241]
    meta = metadata[item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert proof["revision"] == meta["revid"] == 699691
    assert item["affixes"] == [] and item["rare"] is True
    assert source.restore(item, meta)["affixes"] == [dict(name="Shadow Walk clicky", type="Bool", value=1)]
    for key in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Shadow Walk"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_epic_crocodile_maw_and_epic_cloak_of_ice_exact_proc_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in (
        (1924, "Epic Crocodile Maw", 672344, "Lifedrinker"),
        (1900, "Epic Cloak of Ice", 684809, "Freezing Ice"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact proc presence"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_epic_linen_and_stinkpelt_exact_separate_curse_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in (
        (2109, "Epic Linen Wraps", 630207, "Curse of Clumsiness"),
        (2308, "Epic Stinkpelt's Hide", 630478, "Curse of Repulsiveness"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact curse presence"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    assert raw[2308]["armor_effect_source"] == "a4e9cdd6e7f1fd9581c2b25d012bd8de8889dabbf63536584444dbfb2d6696f4"


def test_epic_weathered_targe_and_fernian_wraps_exact_material_stance_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in (
        (2394, "Epic Weathered Targe", 630590, "Densewood"),
        (2512, "Fernian Wraps", 672353, "Path of the Fire Dragon"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed material or stance flag"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_epic_scraps_exact_reinforced_fists_keeps_historical_kukri_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item = raw[2245]
    meta = metadata[item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert proof["revision"] == meta["revid"] == 672348 and item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [dict(name="Greater Reinforced Fists", type="Bool", value=1)]
    kukri = raw[2562]
    kukri_proof = source._rows(source.RECEIPTS)[kukri["name"]]
    assert kukri["affixes"] == [] and kukri_proof["revision"] == metadata[kukri["name"]]["revid"] == 672505
    assert source.restore(kukri, metadata[kukri["name"]])["affixes"] == [dict(name="Unraveling Enchantments", type="Bool", value=1)]
    assert kukri_proof["occurrences"][0]["historical_notice"] == "This page is about an item that no longer drops in-game."
    for key in ("tooltip", "category"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] += " changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact reinforced fists"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_ivy_wraps_and_epic_jidz_exact_poison_and_stance_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in (
        (3362, "Ivy Wraps (level 15)", 672364, "Constitution Poison, Lesser"),
        (2097, "Epic Jidz-Tet'ka", 696587, "Tet-zik, The Enlightened Change"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact poison or stance flag"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_girdle_of_giants_and_philter_exact_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect, error in (
        (2836, "Girdle of Giants' Brawn (level 14)", 649423, "Curse of Dullness", "changed exact curse presence"),
        (2867, "Gloaming Philter", 668211, "Special: Deals 10 to 60 Negative Energy Damage to nearby enemies, and possibly inflicting a negative level.", "changed exact philter presence"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category") + (("description",) if idx == 2867 else ()):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, error):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_linen_wraps_and_legendary_targe_exact_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect, error in (
        (5505, "Linen Wraps", 633260, "Curse of Clumsiness", "changed exact curse presence"),
        (5416, "Legendary Weathered Targe", 633177, "Densewood", "changed material or stance flag"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, error):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_ivy_wraps_level16_and_legendary_jidz_exact_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in (
        (3363, "Ivy Wraps (level 16)", 672365, "Constitution Poison, Lesser"),
        (4595, "Legendary Jidz-Tet'ka", 632500, "Legendary Tet-zik, The Enlightened Change"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact poison or stance flag"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_ivy_wraps_level17_and_perfected_jidz_exact_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in (
        (3364, "Ivy Wraps (level 17)", 672366, "Constitution Poison, Greater"),
        (6211, "Perfected Jidz-Tet'ka", 633923, "Legendary Tet-zik, The Enlightened Change"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] += " changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact poison or stance flag"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_quarterstaff_curse_and_legendary_hooves_shadow_walk():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect, error, fields in (
        (23, "-1 Quarterstaff of Lesser Halfling Bane", 682638, "Curse of Weakness", "changed exact curse presence", ("tooltip", "category", "printed_ml", "ml_category")),
        (4552, "Legendary Hooves of Orcus", 699693, "Shadow Walk clicky", "changed exact Shadow Walk activation", ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day")),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in fields:
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, error):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_insightful_faith_preserves_turning_qualifiers_and_sacred_order():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, tail in (
        (1257, "Dawn's Herald-Charm", 629324, [dict(name="Sacred", type="Bool", value=1)]),
        (1604, "Drowned Priest's Torch", 629663, []),
        (3956, "Legendary Dawn's Herald-Charm", 632037, [dict(name="Sacred", type="Bool", value=1)]),
        (5208, "Legendary Storna's Pendant", 685433, []),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Faith", type="Bool", value=1)] + tail
        for field in ("tooltip", "category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Insightful Faith source"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_warblade_exact_blade_barrier_distinct_caster_levels():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, cl in (
        (1710, "Echo of the Warblade", 678603, 13),
        (4170, "Legendary Echo of the Warblade", 678637, 15),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["caster_level"] == cl
        assert source.restore(item, meta)["affixes"] == [dict(name="Blade Barrier clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Blade Barrier activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_crownblade_exact_distinct_healing_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, cl in (
        (1706, "Echo of the Crownblade", 678602, "Cure Moderate Wounds", 13),
        (4169, "Legendary Echo of the Crownblade", 678636, "Heal", 15),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["caster_level"] == cl
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Crownblade healing activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_hammer_of_life_exact_mass_heal_charge_capacity_and_recharge():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, pos in (
        (2067, "Epic Hammer of Life", 640358, 5),
        (4503, "Legendary Hammer of Life", 632426, 0),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["position"] == pos
        assert proof["occurrences"][0]["charges"] == 3
        assert proof["occurrences"][0]["printed_recharge_per_day"] == 1
        assert source.restore(item, meta)["affixes"] == [dict(name="Heal, Mass clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Mass Heal activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_dread_seas_exact_solid_fog_distinct_caster_levels():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, cl in (
        (6565, "Ring of the Dread Seas", 634294, 5),
        (4942, "Legendary Ring of the Dread Seas", 632771, 30),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["caster_level"] == cl
        assert source.restore(item, meta)["affixes"] == [dict(name="Solid Fog clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Solid Fog activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_brooch_waterbreathing_exact_no_minimum_and_ring_revision_reconciled():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item, meta = raw[681], metadata["Brooch of Waterbreathing"]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert proof["revision"] == meta["revid"] == 628814 and item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [dict(name="Water Breathing clicky", type="Bool", value=1)]
    for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Water Breathing activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    ring = raw[6548]
    assert ring["name"] == "Ring of Waterbreathing" and metadata[ring["name"]]["revid"] == 741890
    assert ring["affixes"] == []
    assert source.restore(ring, metadata[ring["name"]])["affixes"] == [dict(name="Water Breathing clicky", type="Bool", value=1), dict(name="Starter", type="Bool", value=1)]


def test_giyar_expeditious_retreat_exact_and_angers_step_reconciled():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item, meta = raw[2841], metadata["Giyar's Boots of Dashing"]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert proof["revision"] == meta["revid"] == 631095 and item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [dict(name="Expeditious Retreat clicky", type="Bool", value=1)]
    for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Giyar Expeditious Retreat activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    angers = raw[152]
    assert angers["name"] == "Anger's Step" and metadata[angers["name"]]["revid"] == 741880
    assert angers["affixes"] == []
    assert source.restore(angers, metadata[angers["name"]])["affixes"] == [dict(name="Expeditious Retreat clicky", type="Bool", value=1)]


def test_expeditious_boots_and_onyx_exact_independent_activation():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, uses in (
        (2459, "Expeditious Boots", 713827, "Expeditious Retreat", 1),
        (6096, "Onyx of the Twelve", 633815, "Raise Dead", None),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["uses_per_day"] == uses
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact boot or Onyx activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_scepter_cone_of_cold_exact_and_mask_revision_reconciled():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item, meta = raw[6771], metadata["Scepter of the Ogre Magi"]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert proof["revision"] == meta["revid"] == 634493 and item["affixes"] == []
    assert proof["occurrences"][0]["position"] == 6
    assert source.restore(item, meta)["affixes"] == [dict(name="Cone of Cold clicky", type="Bool", value=1)]
    for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Scepter Cone of Cold activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    mask = raw[6667]
    assert mask["name"] == "Royal Guard Mask" and metadata[mask["name"]]["revid"] == 730996
    assert mask["affixes"] == []
    assert source.restore(mask, metadata[mask["name"]])["affixes"] == [dict(name="Teleport clicky", type="Bool", value=1)]


def test_jade_and_sapphire_twelve_exact_distinct_healing_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, cl, charges in (
        (1389, "Diamond of the Twelve", 629471, "Cure Serious Wounds, Mass", 14, 5),
        (3369, "Jade of the Twelve", 631611, "Panacea", 9, 2),
        (6738, "Sapphire of the Twelve", 634464, "Cure Critical Wounds, Mass", 16, 5),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["caster_level"] == cl
        assert proof["occurrences"][0]["charges"] == charges
        assert proof["occurrences"][0]["uses_per_day"] is None
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Twelve healing activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_barbarian_spirit_exact_rage_and_ring_revision_reconciled():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item, meta = raw[315], metadata["Barbarian's Spirit"]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert proof["revision"] == meta["revid"] == 628426 and item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [dict(name="Rage clicky", type="Bool", value=1)]
    for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Barbarian's Spirit Rage activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    ring = raw[6530]
    assert ring["name"] == "Ring of Rage" and metadata[ring["name"]]["revid"] == 731223
    assert ring["affixes"] == []
    assert source.restore(ring, metadata[ring["name"]])["affixes"] == [dict(name="Rage clicky", type="Bool", value=1)]


def test_mystic_belt_exact_shield_and_protective_gloves_revision_reconciled():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item, meta = raw[5934], metadata["Mystic Belt"]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert proof["revision"] == meta["revid"] == 633650 and item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [dict(name="Shield clicky", type="Bool", value=1)]
    for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Mystic Belt Shield activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    gloves = raw[6351]
    assert gloves["name"] == "Protective Gloves" and metadata[gloves["name"]]["revid"] == 741868
    assert gloves["affixes"] == []
    assert source.restore(gloves, metadata[gloves["name"]])["affixes"] == [dict(name="Shield clicky", type="Bool", value=1)]


def test_exact_searing_light_activation_variants():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, pos, recharge in (
        (5769, "Minor Circlet of Blasting", 633497, 0, None),
        (6264, "Pillar of Light", 633965, 6, 1),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["position"] == pos
        assert proof["occurrences"][0]["printed_recharge_per_day"] == recharge
        assert source.restore(item, meta)["affixes"] == [dict(name="Searing Light clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Searing Light activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_shard_trinket_activation_variants():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, charges in (
        (6901, "Shard Trinket of Greater Restoration", 634618, "Greater Restoration", 20),
        (6902, "Shard Trinket of Mass Hold Person", 634619, "Hold Person, Mass", 10),
        (6903, "Shard Trinket of Mass Protection Elements", 634620, "Protection from Elements, Mass", 20),
        (6905, "Shard Trinket of Summon Monster VII", 634622, "Summon Monster VII", 20),
        (6906, "Shard Trinket of Sunburst", 714703, "Sunburst", 20),
        (5733, "Medium Shard Trinket", 714702, "Cure Critical Wounds, Mass", 20),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["charges"] == charges
        assert proof["occurrences"][0]["uses_per_day"] is None
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact shard trinket activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_dream_visor_exact_variants_preserve_compound_grant():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, ml, revision, value in ((1571, 12, 649061, "1"), (1572, 13, 649052, "1"),
                                       (1573, 14, 649045, "2"), (1574, 23, 649066, "3"),
                                       (1575, 24, 649050, "4"), (1576, 25, 649069, "5")):
        name = f"Dream Visor (level {ml})"
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Dream Vision", type="Competence", value=value)]
        assert proof["occurrences"][0]["position"] == 0
        for key, value in (("tooltip", "Dream Vision +1"), ("rank_category", "Dream Vision 99 items")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = value
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_jellysight_exact_acid_intensity_both_variants():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, value in ((3372,"Jellysight",707455,"12"), (4591,"Legendary Jellysight",707452,"24")):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Acid Intensity", type="Enhancement", value=value)]
        assert proof["occurrences"][0]["position"] == 0
        for key, changed in (("tooltip", "Acid Intensity"), ("rank_category", "Acid Intensity +99% items")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = changed
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_muck_ascension_exact_acid_intensity_both_variants():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, value in ((5910,"Muck's Ascension",701975,"13"), (4772,"Legendary Muck's Ascension",701999,"25")):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Acid Intensity", type="Enhancement", value=value)]
        assert proof["occurrences"][0]["position"] == 3
        for key, changed in (("tooltip", "Acid Intensity"), ("rank_category", "Acid Intensity +99% items")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = changed
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_sceptre_oozing_hunger_exact_enhancement_intensity_keeps_insight():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, pos, value in (
        (6782,"Sceptre of the Oozing Hunger",703490,5,"12"),
        (5007,"Legendary Sceptre of the Oozing Hunger",703495,6,"25"),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name="Acid Intensity", type="Enhancement", value=value)]
        assert proof["occurrences"][0]["position"] == pos
        for key, changed in (("tooltip", "Acid Intensity"), ("rank_category", "Acid Intensity +99% items"), ("insight_tooltip", "Acid Intensity")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = changed
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_legendary_symbol_cube_intensity_printed_channels():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, effect in (
        (3906,"Legendary Cracked Symbol of Lolth",707449,"Void Intensity"),
        (4599,"Legendary Karazikar's Cube",711509,"Repair Intensity"),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Enhancement", value="24")]
        assert proof["occurrences"][0]["position"] == 0
        for key, changed in (("tooltip", effect), ("rank_category", "Intensity +99% items")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = changed
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_lightning_soles_manacles_intensity_printed_channels():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for index, name, revision, effect in (
        (5502,"Lightning Soles",707450,"Lightning Intensity"),
        (5610,"Mad Angels' Manacles",707448,"Radiance Intensity"),
    ):
        item, meta = roster[index], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == revision
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Enhancement", value="12")]
        assert proof["occurrences"][0]["position"] == 0
        for key, changed in (("tooltip", effect), ("rank_category", "Intensity +99% items")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = changed
            with TestCase().assertRaisesRegex(ValueError, "direct passive"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_minotaur_horn_and_ruler_intensity():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item, meta = roster[5780], metadata["Minotaur Calling Horn"]
    proof = source._rows(source.RECEIPTS)["Minotaur Calling Horn"]
    assert proof["revision"] == meta["revid"] == 707453
    assert item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [dict(name="Sonic Intensity", type="Enhancement", value="12")]
    assert proof["occurrences"][0]["position"] == 0
    for key, changed in (("tooltip", "Sonic Intensity"), ("rank_category", "Intensity +99% items")):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = changed
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    # The former raw hold is now backed by the exact heroic hover (#911, 8136000381).
    ring = roster[6680]
    name = "Ruler of Ruin"
    assert ring["name"] == name and ring["affixes"] == []
    proof = source._rows(source.RECEIPTS)[name]
    assert proof["revision"] == metadata[name]["revid"] == 707445
    assert proof["occurrences"][0]["position"] == proof["occurrences"][0]["raw"] == 0
    grant = dict(name="Kinetic Intensity", type="Enhancement", value="12")
    historic = dict(ring, affixes=[grant])
    del historic["literal_wiki_source"]
    assert source.restore(ring, metadata[name]) == historic
    tooltip = proof["occurrences"][0]["tooltip"]
    assert tooltip == (" Kinetic Intensity +12% Kinetic Intensity +12%: "
                       "+12% Enhancement bonus to critical damage with Force and Physical spells.")
    for key, value in (("tooltip", tooltip.lstrip()), ("tooltip", tooltip.replace("12%", "24%")),
                       ("tooltip", tooltip.replace("Enhancement", "Quality")),
                       ("tooltip", tooltip.replace("Physical", "Untyped")),
                       ("printed", "Kinetic Intensity +24%"), ("position", 1), ("raw", 1),
                       ("rank_category", "Kinetic Intensity +24% items")):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = value
        with TestCase().assertRaises(ValueError):
            source.restore(dict(ring, literal_wiki_source=source.digest(bad)), metadata[name], bad)
    for bad in (dict(proof, revision=707447), dict(proof, ml=35),
                dict(proof, url="/page/Item:Legendary_Ruler_of_Ruin")):
        with TestCase().assertRaises(ValueError):
            source.restore(dict(ring, literal_wiki_source=source.digest(bad)), metadata[name], bad)
    with TestCase().assertRaises(ValueError):
        source.restore(dict(ring, affixes=[grant]), metadata[name])


def test_exact_legendary_cavernous_chill_intensity_and_wizardry_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    item, meta = roster[3820], metadata["Legendary Cavernous Chill"]
    proof = source._rows(source.RECEIPTS)["Legendary Cavernous Chill"]
    assert proof["revision"] == meta["revid"] == 707457
    assert item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Ice Intensity", type="Enhancement", value="24"),
        dict(name="Wizardry", type="Enhancement", value="319"),
    ]
    assert [o["position"] for o in proof["occurrences"]] == [0, 2]
    for key, changed in (("tooltip", "Ice Intensity"), ("rank_category", "Intensity +99% items")):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = changed
        with TestCase().assertRaisesRegex(ValueError, "direct passive"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    assert roster[2856]["affixes"] == [dict(name="Ki", type="Untyped", value="1")]


def test_exact_lost_seekers_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, pos, charges, recharge in (
        (2919, "Goggles of Grabbing", 631179, "Hold Person", 0, 1, None),
        (5735, "Melt Wood Staff", 633476, "Melf's Acid Arrow", 1, 3, 1),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"]) == (pos, charges, 1, recharge)
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Lost Seekers activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_web_jump_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, charges, level in (
        (5786, "Misery's Web", 633504, "Web", 1, 3),
        (5815, "Morah's Belt", 633529, "Jump", 3, 15),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, charges, charges, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Web or Jump activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_doom_fireball_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, pos, charges, daily, level in (
        (5866, "Morningstar of the Heretic", 633584, "Doom", 2, 3, 3, 1),
        (5946, "Necklace of Fireballs", 633666, "Fireball", 0, 5, None, 5),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (pos, charges, daily, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Doom or Fireball activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_slumber_protection_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, spell, charges, level in (
        (5995, "Night Hag's Heartstone", 633716, "Deep Slumber", 5, 5),
        (6001, "Nightforge Darkhelm", 633722, "Protection from Evil", 3, 1),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, charges, charges, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=spell+" clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Slumber or Protection activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_penny_whistle_activation():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    name = "Penny Whistle"
    item, meta = raw[6196], metadata[name]
    proof = source._rows(source.RECEIPTS)[name]
    assert proof["revision"] == meta["revid"] == 633912 and item["affixes"] == []
    o = proof["occurrences"][0]
    assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, 5, 5, None, 5)
    assert source.restore(item, meta)["affixes"] == [dict(name="Summon Monster III clicky", type="Bool", value=1)]
    for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Penny Whistle activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    ring = raw[6551]
    assert ring["name"] == "Ring of the Ancestors" and metadata[ring["name"]]["revid"] == 731231
    assert ring["affixes"] == []
    assert source.restore(ring, metadata[ring["name"]])["affixes"] == [{"name": "Required Trait: Good (UMD", "value": "0"}, dict(name="Raise Dead clicky", type="Bool", value=1)]


def test_exact_scorpion_mnemonic_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, grant, pos, charges, daily, level in (
        (6790, "Scorpion Staff", 634517, "Summon Monster II clicky", 1, 1, 1, 3),
        (6904, "Shard Trinket of Mnemonic Enhancement", 634621, "Major Mnemonic Enhancer , No Recharges clicky", 0, 20, None, 15),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (pos, charges, daily, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        fields = ["tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"]
        if idx == 6904:
            assert o["printed_no_recharges"] == "No Recharges"
            fields.append("printed_no_recharges")
        for field in fields:
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact scorpion or mnemonic activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_mielikki_protection_variants():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, value in (
        (3270, "Icon of Mielikki", 685236, "1"),
        (2085, "Epic Icon of Mielikki", 685172, "5"),
        (6685, 'Rune-Sigiled Belt', 634406, '2'),
        (4978, 'Legendary Rune-Sigiled Belt', 632804, '6'),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["raw"]) == (3, 0) and "Resistance bonus to Saves vs Evil Monsters." in o["tooltip"]
        assert source.restore(item, meta)["affixes"] == [dict(name="Protection from Evil", type="Deflection", value=value)]
        for field in ("tooltip", "rank_category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "direct passive source or tooltip changed|changed direct Protection from Evil receipt"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_transmuter_hellfire_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, grant, pos, level in (
        (5704, "Master Transmuter's Staff", 691215, "Disintegrate clicky", 8, 11),
        (4535, "Legendary Hellfire Crossbow", 668710, "Scorching Ray clicky", 5, 30),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (pos, 3, 3, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact transmuter or hellfire activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_blood_bellows_activation():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]["Blood's Bellows"]
    item = raw[500]
    proof = source._rows(source.RECEIPTS)["Blood's Bellows"]
    assert proof["revision"] == meta["revid"] == 628620 and item["affixes"] == []
    o = proof["occurrences"][0]
    assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, 3, 3, None, 14)
    assert source.restore(item, meta)["affixes"] == [dict(name="Greater Shout clicky", type="Bool", value=1)]
    for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaisesRegex(ValueError, "changed exact Blood's Bellows activation"):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_teleport_rod_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, grant, level, daily in (
        (6650, "Rod of Greater Teleport", 659192, "Greater Teleport clicky", 15, None),
        (6657, "Rod of Teleport", 714591, "Teleport clicky", 9, "None/day"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_daily"], o["printed_recharge_per_day"], o["caster_level"]) == (1, 50, None, daily, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_daily", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact teleport rod activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_healing_rod_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, grant, level in (
        (6652, "Rod of Heal Light Wounds", 634372, "Heal Light Wounds clicky", 3),
        (6653, "Rod of Heal Moderate Wounds", 642882, "Heal Moderate Wounds clicky", 5),
        (6654, 'Rod of Heal Serious Wounds', 642884, 'Heal Serious Wounds clicky', 7),
        (6651, 'Rod of Heal Critical Wounds', 642549, 'Heal Critical Wounds clicky', 9),
        (6656, 'Rod of Superior Healing', 642548, 'Superior Healing clicky', 9),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (1, 50, None, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact healing rod activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_broom_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, grant, charges, level in (
        (5528, 'Long Broom of Mystery', 720737, 'Flaming Sphere clicky', 5, 5),
        (7014, 'Short Broom of Mystery', 720798, 'Purple Faerie Fire clicky', 3, 3),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, charges, 1, 1, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact broom activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_helm_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, grant, charges, daily, extra in (
        (6764, "Scary Festival Mask", 722275, "Scare clicky", 8, None, "historical_charge_note"),
        (3239, "Hood of Unrest", 720821, "Move like the Night clicky", 1, 1, "cooldown_note"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, charges, daily, None, 3)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description", extra):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact helm activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_night_horrors():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, typ, extra in (
        (1353, "Delighter's Docent", 720822, "Docents", "race_requirement"),
        (6495, "Reveler's Regalia", 720800, "Cloth armor", "race_exclusion"),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["type"] == typ
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, 1, 1, None, 3)
        assert source.restore(item, meta)["affixes"] == [dict(name="Night Horrors clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description", "binding", extra):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Night Horrors activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_death_lomizir_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, typ, grant, cl, charges, extra in (
        (1273, "Death's Smile", 720805, "Head items", "Shadow Weapons clicky", 1, 1, ("duration_note", "sentient_note")),
        (5527, "Lomizir's To-Do List", 633280, "Trinket items", "Order's Wrath clicky", 10, 3, ("name_note", "introduction_note")),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["type"] == typ
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (0, charges, charges, None, cl)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description", "binding", *extra):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Death's Smile / Lomizir activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_swirl_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, pos, cl, charges in (
        (1703, "Echo of Wave", 722304, 8, "N/A", 1),
        (4166, "Legendary Echo of Wave", 722378, 9, None, 1),
        (6448, "Reflection of Wave", 654939, 7, None, 3),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level_printed"]) == (pos, charges, charges, None, cl)
        assert source.restore(item, meta)["affixes"] == [dict(name="Swirling Icy Shield clicky", type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level_printed", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "unequip_note", "mechanic"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Swirling Icy Shield activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        for field in o["mechanic"]:
            bad = deepcopy(proof)
            bad["occurrences"][0]["mechanic"][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Swirling Icy Shield activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_bewildering_smoke():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, grants in (
        (7715, "The Legendary Willbreaker", 713490, [dict(name="Critical Bewildering", value="3"), dict(name="Bewildering", type="Bool", value=1)]),
        (2941, "Goristro-Hide Bracers", 707422, [dict(name="Smoke Screen", type="Enhancement", value="21")]),
        (5174, 'Legendary Spectre Deflector (level 36)', 722691, [{'name': 'Protection from Evil', 'type': 'Deflection', 'value': '7'}]),
        (4883, 'Legendary Purple Chiton Pouch', 707321, [{'name': 'Power in Pact', 'type': 'Enhancement', 'value': '3'}]),
        (319, "Baron Aubrecker's Family Amulet", 691087, [{'name': 'Power in Pact', 'type': 'Enhancement', 'value': '1'}]),
        (3591, "Legendary Baron Aubrecker's Family Amulet", 689834, [{'name': 'Power in Pact', 'type': 'Enhancement', 'value': '3'}]),
        (6086, 'Official Kobold Union Buckle', 685479, [{'name': 'Speed', 'type': 'Enhancement', 'value': '15'}]),
        (5679, 'Mantle of the Deep', 690655, [{'name': 'Feather Falling', 'type': 'Bool', 'value': 1}]),
        (707, 'Burning Blade of Estelar', 682900, [{'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '2'}]),
        (3717, 'Legendary Burning Blade of Estelar', 683341, [{'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}]),
        (1606, "Drysvayla's Razor", 683734, [{'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '2'}]),
        (4095, "Legendary Drysvayla's Razor", 683735, [{'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}]),
        (7537, "Tailara's Wraps", 683275, [{'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '3'}]),
        (5295, 'Legendary The Dragon Dagger', 718182, [{'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}]),
        (3127, 'Hallowsphere', 631350, [{'name': 'Illusory Death', 'value': '1'}]),
        (4502, 'Legendary Hallowsphere', 632425, [{'name': 'Illusory Death', 'value': '3'}]),
        (29, 'Abyssal Arbalest', 700102, [{'name': 'Vampirism', 'type': 'Bool', 'value': 1}]),
        (1245, 'Dark Star of the Deep', 707037, [{'name': 'Vampirism', 'type': 'Bool', 'value': 1}]),
        (653, 'Brightgaze', 691049, [{'name': 'Radiant Glory', 'value': '2'}]),
        (3490, 'Lantern Ring', 693982, [{'name': 'Radiant Glory', 'value': '2'}]),
        (160, 'Antithesis', 708653, [{'name': 'Ice Guard', 'value': '2'}]),
        (2754, 'Frozen Plate', 708371, [{'name': 'Ice Guard', 'value': '2'}]),
        (6140, "Page Regalia: Divinity's Hand", 691073, [{'name': 'Purifying Flame Lore', 'type': 'Equipment', 'value': '23'}]),
        (7298, 'Staff of Irian', 690675, [{'name': 'Purifying Flame Lore', 'type': 'Equipment', 'value': '21'}]),
        (5149, "Legendary Slave Master's Staff", 690661, [{'name': 'Elemental Resonance', 'type': 'Equipment', 'value': '142'}]),
        (3318, 'Infused Chaos Docent', 687196, [{'name': 'Lesser Evocation Augmentation', 'value': '9'}, {'name': 'Power Drain', 'type': 'Bool', 'value': 1}]),
        (3319, 'Infused Chaosrobe', 708654, [{'name': 'Lesser Evocation Augmentation', 'value': '9'}, {'name': 'Power Drain', 'type': 'Bool', 'value': 1}]),
        (6219, 'Perfected Salt-Pearl Ring', 691050, [{'name': 'Anthem Melody: La Victoria!', 'type': 'Bool', 'value': 1}]),
        (7491, 'Syne, the Way of the Melody', 691393, [{'name': 'Anthem Melody: La Victoria!', 'type': 'Bool', 'value': 1}]),
        (6367, 'Purple Dragon Gauntlets', 634071, [{'name': "Knight's Loyalty", 'type': 'Bool', 'value': 1}]),
        (6368, 'Purple Dragon Helm', 634072, [{'name': "Knight's Loyalty", 'type': 'Bool', 'value': 1}]),
        (6298, 'Poison-Tipped Crossbow', 666311, [{'name': 'Poison', 'type': 'Bool', 'value': 1}]),
        (6791, 'Scorpion Tail Shortbow', 634518, [{'name': 'Poison', 'type': 'Bool', 'value': 1}]),
        (6660, 'Rose Colored Goggles', 722359, [{'name': 'Echoes of 2006: Take a trip into the past!', 'type': 'Bool', 'value': 1}]),
        (196, "Arlyn's Staff", 628309, [{'name': 'Force', 'type': 'Bool', 'value': 1}]),
        (5715, 'Maul of Might', 633452, [{'name': 'Force', 'type': 'Bool', 'value': 1}]),
        (2255, 'Epic Shard of Vollun', 742569, [{'name': 'Radiance Guard', 'type': 'Bool', 'value': 1}]),
        (2663, 'Flametouched Fiddle', 742800, [{'name': 'Inspiration of the Inferno', 'type': 'Bool', 'value': 1}]),
        (5033, 'Legendary Shard of Vollun', 632846, [{'name': 'Radiance Guard', 'type': 'Bool', 'value': 1}]),
        (3265, "Hyrsam's Fiddle", 631504, [{'name': 'Inspiration of the Inferno', 'type': 'Bool', 'value': 1}]),
        (7487, 'Symbol of the Shining Sun', 635197, [{'name': "Amaunator's Blessing", 'type': 'Bool', 'value': 1}]),
        (6364, 'Purifying Quiver', 634069, [{'name': 'Burning Ammunition - 1d2', 'type': 'Bool', 'value': 1}]),
        (6387, 'Quivering Quiver', 634101, [{'name': 'Arrow Spitting', 'type': 'Bool', 'value': 1}]),
        (3918, 'Legendary Crocodile Maw', 672375, [{'name': 'Lifedrinker', 'type': 'Bool', 'value': 1}]),
        (560, 'Boots of the Woodsman', 628684, [{'name': "Woodsman's Guile", 'type': 'Bool', 'value': 1}]),
        (394, 'Battleworn Shield of Cyre', 628499, [{'name': 'Darkwood', 'type': 'Bool', 'value': 1}]),
        (1468, 'Docent of Blood', 684569, [{'name': 'Blood', 'type': 'Bool', 'value': 1}]),
        (1501, "Doctor Lifestone's Hunting Horn", 720046, [{'name': 'Spell: Summon Raptor', 'type': 'Bool', 'value': 1}]),
        (1595, 'Drow Quarterstaff of the Weapon Master', 693656, [{'name': 'Maiming', 'type': 'Bool', 'value': 1}]),
        (1763, 'Elyd Charm', 629763, [{'name': 'Melody: Imperial Resonance', 'type': 'Bool', 'value': 1}]),
        (5201, 'Legendary Stonework Beam', 679865, [{'name': 'Percussive Maintenance', 'type': 'Bool', 'value': 1}]),
        (5212, 'Legendary Stygian Wrath', 632998, [{'name': 'Sinister Chill', 'type': 'Bool', 'value': 1}]),
        (5651, "Malchor's Undersun Goggles", 633394, [{'name': 'Undersun', 'type': 'Bool', 'value': 1}]),
        (6095, 'Omniscience', 633814, [{'name': 'Resistance +2 (Reflex)', 'type': 'Bool', 'value': 1}]),
        (7612, 'The Cleaving Claw', 678377, [{'name': 'Murderous Edge', 'type': 'Bool', 'value': 1}]),
        (7396, 'Sun Blade', 695256, [{'name': '+2 vs Evil', 'type': 'Bool', 'value': 1}]),
        (7538, 'Tainted Helm of Mystery', 635245, [{'name': 'A Mysterious Effect', 'type': 'Bool', 'value': 1}]),
        (7975, 'Treason', 677097, [{'name': 'Treason', 'type': 'Bool', 'value': 1}]),
        (7945, "Toven's Hammer", 695815, [{'name': 'Missing Parts', 'type': 'Bool', 'value': 1}]),
        (7195, 'Spear of the Mournlands', 690183, [{'name': "If your character's deity is the Lord of Blades", 'type': 'Bool', 'value': 1}]),
        (1676, 'Dull Dagger', 713099, [{'name': 'If equipped on a character with Follower of the Blood of Vol', 'type': 'Bool', 'value': 1}]),
        (6515, 'Ring of Lies', 722364, [{'name': 'Increases spellcasting, melee, and ranged threat by 15%✔', 'type': 'Bool', 'value': 1}]),
        (1131, 'Cranium Cracker', 723978, [{'name': 'Lesser Elemental Bane', 'type': 'Bool', 'value': 1}, {'name': 'Hardened Spikes', 'type': 'Bool', 'value': 1}]),
        (1914, 'Epic Cranium Cracker', 723977, [{'name': 'Greater Elemental Bane', 'type': 'Bool', 'value': 1}, {'name': 'Hardened Spikes', 'type': 'Bool', 'value': 1}]),
        (892, "Chieftain's Spear", 742155, [{'name': 'Bleed', 'type': 'Bool', 'value': 1}, {'name': 'Puncturing', 'type': 'Bool', 'value': 1}]),
        (179, "Archivist's Goggles", 741882, [{'name': 'Concentration', 'type': 'Competence', 'value': '3'}, {'name': 'Power', 'type': 'Enhancement', 'value': '1'}]),
        (3386, 'Jolly Roger Bomb', 743117, [{'name': 'Special: Casts Slay Living at caster level 10.', 'type': 'Bool', 'value': 1}]),
        (3020, 'Greater Vial of Seafog', 742911, [{'name': 'Special: Casts Solid Fog at caster level 10.', 'type': 'Bool', 'value': 1}]),
        (6686, 'Runed Ogre Femur', 744139, [{'name': 'Anti-Magic Runes', 'type': 'Bool', 'value': 1}]),
        (6739, 'Savage Sword', 744150, [{'name': 'Enfeebling', 'type': 'Bool', 'value': 1}]),
        (2481, 'Faedark Faerielights', 686467, [{'name': 'Illusory Death', 'value': '3'}, {'name': 'Wizardry', 'type': 'Quality', 'value': '67'}]),
        (5276, "Legendary Tailara's Wraps", 683276, [{'name': "Dragon's Edge", 'type': 'Enhancement', 'value': '7'}]),
        (5173, 'Legendary Spectre Deflector (level 32)', 722690, [{'name': 'Protection from Evil', 'type': 'Deflection', 'value': '6'}]),
        (6748, 'Scales of Demogorgon', 699161, [{'name': 'Smoke Screen', 'type': 'Enhancement', 'value': '21'}]),
        (4997, 'Legendary Scales of Demogorgon', 699722, [dict(name="Smoke Screen", type="Enhancement", value="39")]),
        (4399, 'Legendary Goristro-Hide Bracers', 707400, [dict(name="Smoke Screen", type="Enhancement", value="39")]),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == grants
        for i, o in enumerate(proof["occurrences"]):
            for field in ("tooltip", "position", "raw") + (("rank_category",) if "rank_category" in o else ()) + (("rank_categories",) if "rank_categories" in o else ()) + (("description", "qualifier", "host_categories") if name == "Rose Colored Goggles" else ()) + (tuple(k for k in ("printed_ml", "item_type", "description", "note") if k in o) if name in ("Purifying Quiver", "Quivering Quiver") else ()) + (("printed_ml", "material", "shield_type") if name == "Battleworn Shield of Cyre" else ()) + (tuple(k for k in ("race_requirement", "activation_tooltip", "note") if k in o) if name in ("Docent of Blood", "Doctor Lifestone's Hunting Horn") else ()) + (("separate_roll",) if name == "Drow Quarterstaff of the Weapon Master" else ()) + (tuple(k for k in ("printed_ml", "printed_item_type", "printed_location", "printed_binding", "printed_adjacent_tooltips", "printed_slot", "printed_sockets", "printed_set", "printed_note", "ml_category") if k in o) if name in ("Epic Shard of Vollun", "Flametouched Fiddle") else ()):
                bad = deepcopy(proof)
                bad["occurrences"][i][field] = "changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)

def test_exact_tainted_helm_and_treason_markers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, fields in [
        (7538, "Tainted Helm of Mystery", ("printed_choice_heading", "printed_choices")),
        (7975, "Treason", ("printed_upgrade_choices",)),
    ]:
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [
            dict(name=("A Mysterious Effect" if idx == 7538 else name), type="Bool", value=1)]
        for field in fields:
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_toven_and_spear_conditional_markers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, label, fields in [
        (7945, "Toven's Hammer", "Missing Parts",
         ("printed_required_trait", "printed_upgrade", "printed_imbue", "printed_crafting")),
        (7195, "Spear of the Mournlands", "If your character's deity is the Lord of Blades",
         ("printed_condition", "printed_nested_grant")),
        (1676, "Dull Dagger", "If equipped on a character with Follower of the Blood of Vol",
         ("printed_condition", "printed_nested_grant", "printed_upgrade")),
    ]:
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=label, type="Bool", value=1)]
        for field in fields:
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_starter_bow_family_current_revision():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for indices, name, rev, prior in (
        ((11, 12), "+1 Starter Longbow", 741913, 627674),
        ((1767, 1768), "Ember Longbow", 742407, 679657),
    ):
        meta = HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert [i for i,item in enumerate(raw) if item["name"] == name] == list(indices)
        assert raw[indices[0]] == raw[indices[1]]
        for idx in indices:
            item=raw[idx]
            assert item["affixes"] == []
            assert source.restore(item,meta)["affixes"] == [dict(name="Starter",type="Bool",value=1)]
            for field in ("tooltip","printed_adjacent_tooltips","printed_location","printed_tips","duplicate_raw_positions","prior_passive_receipt","current_affix_carrier"):
                bad=deepcopy(proof)
                bad["occurrences"][0][field]="changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)
            with TestCase().assertRaises(ValueError):
                source.restore(item,dict(meta,revid=prior))


def test_exact_femur_and_savage_current_revision():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, label in (
        (6686, "Runed Ogre Femur", 744139, 634407, "Anti-Magic Runes"),
        (6739, "Savage Sword", 744150, 634465, "Enfeebling"),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert source.restore(item,meta)["affixes"] == [dict(name=label,type="Bool",value=1)]
        for field in ("tooltip","printed_location","printed_damage","prior_metadata_revision","prior_typed_affix_receipt","prior_category_enhancement_receipt","current_affix_carrier"):
            bad=deepcopy(proof)
            bad["occurrences"][0][field]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item,dict(meta,revid=prior))


def test_exact_throwable_current_revision_markers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, label in (
        (3386, "Jolly Roger Bomb", 743117, 716588, "Special: Casts Slay Living at caster level 10."),
        (3020, "Greater Vial of Seafog", 742911, 716582, "Special: Casts Solid Fog at caster level 10."),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert source.restore(item,meta)["affixes"] == [dict(name=label,type="Bool",value=1)]
        for field in ("printed_description","printed_location","printed_umd","printed_damage","prior_metadata_revision","tooltip"):
            bad=deepcopy(proof)
            bad["occurrences"][0][field]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item,dict(meta,revid=prior))


def test_exact_moldy_longbow_duplicate_source_positions():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    name = "Moldy Longbow"
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert proof["revision"] == meta["revid"] == 743880
    assert [i for i, item in enumerate(raw) if item["name"] == name] == [5799, 5800]
    assert raw[5799] == raw[5800]
    for idx in (5799,5800):
        item = raw[idx]
        assert item["affixes"] == []
        assert source.restore(item,meta)["affixes"] == [dict(name="Starter",type="Bool",value=1)]
        for field in ("prior_metadata_revision", "duplicate_raw_positions", "printed_ml", "printed_location", "printed_tips", "tooltip"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item,dict(meta,revid=640773))


def test_exact_spear_and_archivist_current_revision():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, fields in (
        (892, "Chieftain's Spear", 742155, 628963, ("printed_damage", "printed_maiming", "printed_weapon_type", "current_affix_carrier")),
        (179, "Archivist's Goggles", 741882, 628292, ("printed_ml", "printed_set", "printed_slot", "level_category_row")),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        for i in range(2):
            for field in fields + ("prior_metadata_revision", "prior_typed_affix_receipt", "printed_location"):
                bad = deepcopy(proof)
                bad["occurrences"][i][field] = "changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta,revid=prior))


def test_exact_cranium_family_current_revision():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, oldrev, bane in (
        (1131, "Cranium Cracker", 723978, 722365, "Lesser Elemental Bane"),
        (1914, "Epic Cranium Cracker", 723977, 722371, "Greater Elemental Bane"),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert source.restore(item, meta)["affixes"] == [dict(name=bane,type="Bool",value=1),dict(name="Hardened Spikes",type="Bool",value=1)]
        resolved = list(HM.resolve_quest_sources(HM.resolve_structure([item])))[0]
        assert resolved["quests"] == ["ToEE: Fire Node"] and resolved["crafting"] == ["Purple Augment Slot"]
        for i in range(2):
            for field in ("prior_metadata_revision", "printed_weapon_type", "printed_damage", "printed_location", "printed_destruction", "prior_category_enhancement_receipt", "prior_typed_affix_receipt", "current_affix_carrier"):
                bad = deepcopy(proof)
                bad["occurrences"][i][field] = "changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta, revid=oldrev))


def test_exact_chocolate_choices_current_revision():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    name = 'Enchanted Chocolates by Fabiano & Zelda'
    item, meta = raw[1785], HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert meta["revid"] == proof["revision"] == 742413
    assert item["affixes"] == [{'name': 'Glacial Mint Bon Bon (Cone of Cold, CL', 'value': '10'}]
    assert source.restore(item, meta)["affixes"] == [{'name': "Dark Chocolate 'Magma' Truffle (Lasting Haste, 3 minutes)", 'type': 'Bool', 'value': 1}, {'name': 'Nut-hull Toffee Surprise (Lasting Stoneskin, CL 10, 10 minutes)', 'type': 'Bool', 'value': 1}, {'name': "Choco-Bacon-Berry Dream Bar (Lasting Bear's Endurance and Lasting Bear's Stamina, 1 hour)", 'type': 'Bool', 'value': 1}, {'name': 'Glacial Mint Bon Bon (Cone of Cold, CL', 'value': '10'}]
    resolved = list(HM.resolve_quest_sources(HM.resolve_structure([item])))
    assert resolved == [dict(name=name, ml=1, slot="Trinket", type="Trinket items",
                            url="/page/Item:Enchanted_Chocolates_by_Fabiano_%26_Zelda",
                            quests=["DDO Store"], affixes=source.restore(item, meta)["affixes"])]
    for i in range(3):
        for field in ("printed_charge_context", "printed_tips", "prior_metadata_revision", "printed_ml", "level_category_row", "printed_location", "position", "raw", "tooltip"):
            bad = deepcopy(proof)
            bad["occurrences"][i][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    with TestCase().assertRaises(ValueError):
        source.restore(item, dict(meta, revid=629788))


def test_exact_ring_of_lies_hidden_marker():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    name = "Ring of Lies"
    item, meta = raw[6515], HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [dict(name="Increases spellcasting, melee, and ranged threat by 15%✔", type="Bool", value=1)]
    for field in ("printed_verification", "printed_upgrade_choices"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_enhanced_bloodrage_chains_goggles():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, pos in (
        (5289, "Legendary The Baron's Bandolier", 685437, 0),
        (3641, "Legendary Blood-Stained Doctor's Gloves", 685273, 3),
        (4893, 'Legendary Raptor Teeth Necklace', 632725, 0),
        (7692, 'The Labrythine Edge', 722370, 7),
        (3831, "Legendary Chains of Yeenoghu", 700046, 1),
        (4390, "Legendary Goggles of the Berserker", 685337, 0),
    ):
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["position"] == pos
        assert source.restore(item, meta)["affixes"] == [dict(name="Bloodrage", type="Bool", value=1)]
        for key in ("tooltip", "category", "position", "raw"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)



def test_exact_breastplate_flute_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, pos, grant, charges, level in [(6278, 'Planar Gird', 693921, 0, 'Greater Heroism clicky', 1, 11), (1533, 'Dragoncrafted Breastplate', 708269, 1, 'Cure Serious Wounds clicky', 1, 7), (1842, 'Epic Boneshard Flute', 708893, 5, 'Control Undead clicky', 3, 14)]:
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (pos, charges, charges, None, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description") + (("history_notice", "history_category") if "history_notice" in o else ()):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact breastplate/flute activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)



def test_exact_seafog_specials():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in [(5459, 'Lesser Vial of Seafog', 716580, 'Special: Casts Obscuring Mist at caster level 10.'), (8068, 'Vial of Seafog', 716581, 'Special: Casts Fog Cloud at caster level 10.')]:
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category", "description", "page_heading", "item_table_heading", "damage"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact Seafog special"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)



def test_exact_travel_page_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, pos, grant, charges, day, recharge, level in [(5457, 'Lesser Pendant of Travel', 682639, 0, 'Warp Time clicky', 20, None, None, 10), (6142, 'Page Regalia: Unsanctioned Arcana', 689074, 0, 'Turn the Page clicky', 5, 5, 5, 12)]:
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        o = proof["occurrences"][0]
        assert (o["position"], o["charges"], o["uses_per_day"], o["printed_recharge_per_day"], o["caster_level"]) == (pos, charges, day, recharge, level)
        assert source.restore(item, meta)["affixes"] == [dict(name=grant, type="Bool", value=1)]
        for field in ("tooltip", "category", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml", "ml_category", "description") + (("scope_note",) if "scope_note" in o else ()):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact travel/page activation"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)



def test_exact_breeze_quarantine():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for idx, name, rev, effect in [(1098, 'Coronach', 682849, 'Coronach'), (644, 'Breeze', 691302, 'Slicing Winds'), (6373, 'Quarantine', 690554, 'Occasional Overcooling')]:
        item, meta = raw[idx], metadata[name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for field in ("tooltip", "category", "required_trait"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaisesRegex(ValueError, "changed exact proc presence"):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_shadow_lord_arcana_preserves_negation_and_trap_soul_order():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    name = "The Shadow Lord's Arcana"
    item = raw[7767]
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert item["name"] == name and item["affixes"] == []
    assert proof["revision"] == meta["revid"] == 714344
    assert proof["occurrences"][0] == dict(raw=0, table="passive_item_prefix_rows", position=2, printed="Legendary Negation", kind="presence")
    assert (proof["occurrences"][1]["position"], proof["occurrences"][1]["raw"]) == (5, 1)
    assert source.restore(item, meta)["affixes"] == [dict(name="Legendary Negation", type="Bool", value=1), dict(name="Graz'zt's Magic: Trap the Soul", type="Bool", value=1)]
    for field in ("printed", "tooltip", "printed_choices"):
        bad = deepcopy(proof)
        value = bad["occurrences"][1][field]
        bad["occurrences"][1][field] = value + (["changed"] if isinstance(value, list) else " changed")
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_echo_orcus_nightmares_preserves_independent_negation_order():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[1709]
    name = "Echo of the Wand of Orcus"
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert item["name"] == name and item["affixes"] == []
    assert proof["revision"] == meta["revid"] == 714124
    assert proof["occurrences"][0] == dict(raw=0, table="passive_item_prefix_rows", position=2,
                                           printed="Legendary Negation", kind="presence")
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Legendary Negation", type="Bool", value=1),
        dict(name="Orcus' Magic: Nightmares", type="Bool", value=1),
    ]
    for idx, field in ((0, "printed"), (1, "tooltip"), (1, "rank_categories"), (1, "position"), (1, "raw")):
        bad = deepcopy(proof)
        bad["occurrences"][idx][field] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_ring_family_current_revision():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, grants in (
        (6548, "Ring of Waterbreathing", 741890, 634273, [
            dict(name="Water Breathing clicky", type="Bool", value=1),
            dict(name="Starter", type="Bool", value=1)]),
        (6551, "Ring of the Ancestors", 731231, 634276, [
            dict(name="Required Trait: Good (UMD", value="0"),
            dict(name="Raise Dead clicky", type="Bool", value=1)]),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == grants
        for i, o in enumerate(proof["occurrences"]):
            for field in ("printed", "tooltip", "position", "raw", "prior_metadata_revision",
                          "printed_location", "printed_tips", "rank_categories",
                          "caster_level", "charges", "printed_recharge_per_day", "category",
                          "printed_conditional_reaper"):
                if field not in o:
                    continue
                bad = deepcopy(proof)
                bad["occurrences"][i][field] = "changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta, revid=prior))


def test_exact_flame_blade_current_revisions():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, effect, embers in (
        (2607, "Flame Blade (level 15)", 742748, 707104, "Incineration", "Blinding Embers"),
        (2608, "Flame Blade (level 20)", 742749, 707105, "Overwhelming Incineration", "Blinding Embers"),
        (2609, "Flame Blade (level 25)", 742750, 707106, "Overwhelming Incineration", "Blinding Embers"),
        (2610, "Flame Blade (level 30)", 742751, 707107, "Overwhelming Incineration", "Legendary Blinding Embers"),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [
            dict(name=effect, type="Bool", value=1),
            dict(name=embers, type="Bool", value=1)]
        for i, occurrence in enumerate(proof["occurrences"]):
            for field in ("tooltip", "position", "raw", "printed_binding", "printed_location",
                          "printed_adjacent_tooltips", "rank_categories", "prior_typed_affix_receipt",
                          "prior_passive_receipt", "current_affix_carrier"):
                bad = deepcopy(proof)
                bad["occurrences"][i][field] = "changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta, revid=prior))


def test_exact_apprentice_robe_and_starter_shortbow_current_revisions():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    held = dict(name="Lesser Arcane Augmentation", type="Untyped", value="1")
    for idx, name, rev, prior, residual, grants in (
        (162, "Apprentice's Robe", 741897, 708620, [held], [
            dict(name="Concentration", type="Competence", value="1"), held,
            dict(name="Starter", type="Bool", value=1)]),
        (17, "+1 Starter Shortbow", 741918, 627679, [], [
            dict(name="Starter", type="Bool", value=1)]),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev
        assert item["affixes"] == residual
        assert source.restore(item, meta)["affixes"] == grants
        for i, occurrence in enumerate(proof["occurrences"]):
            for field in ("tooltip", "position", "raw", "printed_binding", "printed_location",
                          "rank_categories", "held_augmentation_tooltip", "prior_typed_affix_receipt",
                          "current_url_source", "current_affix_carrier", "printed_first_enhancement"):
                if field not in occurrence:
                    continue
                bad = deepcopy(proof)
                bad["occurrences"][i][field] = "changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta, revid=prior))


def test_exact_battleworn_shield_and_angers_step_current_revisions():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, label in (
        (393, "Battleworn Shield", 741895, 628498, "Starter"),
        (152, "Anger's Step", 741880, 628265, "Expeditious Retreat clicky"),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert source.restore(item, meta)["affixes"] == [dict(name=label, type="Bool", value=1)]
        for field in ("tooltip", "position", "raw", "printed_location", "printed_tips",
                      "printed_adjacent_tooltips", "rank_categories", "prior_typed_affix_receipt",
                      "current_affix_carrier", "caster_level", "charges", "uses_per_day",
                      "printed_recharge_per_day", "printed_shield_bonus"):
            if field not in proof["occurrences"][0]:
                continue
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta, revid=prior))


def test_royal_guard_mask_and_lorikk_current_exact_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, label, pos, charges in (
        (6667, "Royal Guard Mask", 730996, 693826, "Teleport clicky", 0, 1),
        (5543, "Lorikk's Champion", 740884, 633290, "Panacea clicky", 1, 2),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["position"] == pos
        assert proof["occurrences"][0]["charges"] == charges
        assert source.restore(item, meta)["affixes"] == [dict(name=label, type="Bool", value=1)]
        for field in ("tooltip", "position", "raw", "printed_location", "printed_tips", "printed_adjacent_tooltips",
                      "rank_categories", "printed_conditional_reaper", "prior_typed_affix_receipt",
                      "current_affix_carrier", "caster_level", "charges", "uses_per_day", "printed_recharge_per_day"):
            if field not in proof["occurrences"][0]:
                continue
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta, revid=prior))


def test_ring_of_rage_and_protective_gloves_current_exact_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, label, cl in (
        (6530, "Ring of Rage", 731223, 634254, "Rage clicky", 5),
        (6351, "Protective Gloves", 741868, 634055, "Shield clicky", 1),
        (6510, "Ring of Dragon's Breath", 731221, 634234, "Burning Hands clicky", 1),
        (6544, "Ring of Time", 731226, 634269, "Slow clicky", 5),
        (2500, "Feather Cloak", 741872, 630745, "Feather Fall clicky", 1),
        (868, "Charming Festival Mask", 628945, 628945, "Charm Person clicky", 8),
        (6538, "Ring of Spell Storing", 731229, 634263, "Spell Store clicky", 4),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["caster_level"] == cl
        assert proof["occurrences"][0]["printed_ml"] == ("5" if idx == 6544 else "11" if idx == 6538 else "None")
        assert source.restore(item, meta)["affixes"] == [dict(name=label, type="Bool", value=1)]
        for field in ("tooltip", "position", "raw", "printed_location", "printed_tips", "rank_categories",
                      "printed_conditional_reaper", "prior_typed_affix_receipt", "caster_level", "charges",
                      "uses_per_day", "printed_recharge_per_day", "printed_ml"):
            if field not in proof["occurrences"][0]:
                continue
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        if prior != rev:
            with TestCase().assertRaises(ValueError):
                source.restore(item, dict(meta, revid=prior))
        if idx == 868:
            occurrence = proof["occurrences"][0]
            assert occurrence["charges"] == 8 and occurrence["uses_per_day"] is None
            assert occurrence["printed_recharge_per_day"] is None and occurrence["printed_rest_recharge"] is False


def test_alchemical_apprentice_robe_and_bracers_current_exact_activations():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, prior, label, cl, pos in (
        (74, "Alchemical Apprentice's Robe", 741887, 708618, "Mage Armor clicky", 1, 1),
        (585, "Bracers of Assistance", 741877, 628715, "Aid clicky", 3, 0),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert proof["revision"] == meta["revid"] == rev and item["affixes"] == []
        assert proof["occurrences"][0]["caster_level"] == cl
        assert proof["occurrences"][0]["position"] == pos
        assert proof["occurrences"][0]["printed_recharge_per_day"] is None
        assert source.restore(item, meta)["affixes"] == [dict(name=label, type="Bool", value=1)]
        for field in ("tooltip", "position", "raw", "printed_location", "printed_tips", "rank_categories",
                      "printed_adjacent_tooltips", "current_armor_source", "prior_typed_affix_receipt",
                      "caster_level", "charges", "uses_per_day", "printed_recharge_per_day", "printed_ml"):
            if field not in proof["occurrences"][0]:
                continue
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        with TestCase().assertRaises(ValueError):
            source.restore(item, dict(meta, revid=prior))


def test_talisman_and_epic_ruby_preserve_exact_charges_and_carrier():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, label, level, count in (
        (1778, "Emerald Claw Talisman", 629778, "Symbol of Fear clicky", 11, 3),
        (2218, "Epic Ruby Encrusted Gauntlets", 739970, "Meteor Swarm clicky", 17, 5),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        assert item["affixes"] == [] and proof["revision"] == meta["revid"] == rev
        restored = source.restore(item, meta)["affixes"]
        assert restored[0] == dict(name=label, type="Bool", value=1)
        assert len(restored) == (2 if idx == 1778 else 1)
        occurrence = proof["occurrences"][0]
        assert (occurrence["caster_level"], occurrence["charges"]) == (level, count)
        assert occurrence["printed_recharge_per_day"] == (None if idx == 1778 else 5)
        for field in ("printed", "tooltip", "printed_location", "printed_adjacent_tooltips",
                      "printed_conditional_reaper", "current_activated_row", "current_carrier",
                      "caster_level", "charges", "printed_recharge_per_day"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_retained_explicit_wizardry_suffixes_preserve_rank_and_item_position():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, rev, rank, pos, exported in (
        (5924, 633640, 6, 1, 0), (5797, 633513, 2, 0, 0),
        (6869, 708483, 7, 3, 1), (6872, 708492, 9, 3, 1),
        (6873, 708494, 9, 3, 1), (7272, 713833, 9, 3, 0),
    ):
        item = raw[idx]
        meta = HM.load()["records"][item["name"]]
        proof = source._rows(source.RECEIPTS)[item["name"]]
        assert meta["revid"] == proof["revision"] == rev
        grant = dict(name="Wizardry", type="Enhancement", value=str(rank))
        assert grant not in item["affixes"]
        assert source.restore(item, meta)["affixes"][exported] == grant
        i, occurrence = next((i, o) for i, o in enumerate(proof["occurrences"]) if o["kind"] == "exact_existing_wizardry_rank")
        assert occurrence["position"] == pos and occurrence["raw"] == exported
        for field in ("rank", "wizardry_rule_revision", "typed_item_receipt", "source_prefix", "rule_type"):
            changed = deepcopy(proof)
            changed["occurrences"][i][field] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)

def test_calitomes_explicit_wizardry_rank_stays_separate_from_spark_and_set():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[760]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert item["affixes"] == [] and proof["revision"] == 628848
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Greater Spark clicky", type="Bool", value=1),
        dict(name="Wizardry", type="Enhancement", value="6"),
    ]
    for field in ("rank", "tooltip", "typed_item_receipt", "printed_location", "wizardry_rule_revision"):
        changed = deepcopy(proof)
        changed["occurrences"][1][field] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(changed)), meta, changed)

def test_starter_holy_club_greater_good_preserves_exact_target_and_requirement():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[1011]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert meta["revid"] == proof["revision"] == 742180 and item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Starter", type="Bool", value=1), dict(name="Greater Good", type="Bool", value=1)]
    occurrence = proof["occurrences"][1]
    assert occurrence["position"] == 2 and occurrence["printed_required_trait"] == "Good"
    assert "non-good targets" in occurrence["tooltip"]
    for field in ("tooltip", "printed_required_trait", "printed_umd", "current_passive_row", "current_carrier"):
        bad = deepcopy(proof)
        bad["occurrences"][1][field] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_archivist_mnemonic_item_charge_and_identity():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    name = "Archivist's Necklace"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[180]
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    observed = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))[name]
    assert item["name"] == name
    assert meta["revid"] == proof["revision"] == observed["revision"] == 741864
    occurrence, = proof["occurrences"]
    assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (0, 0, "Minor Mnemonic Aid - 2 Charges (Recharged/Day: 2)")
    assert occurrence["tooltip"] == observed["tooltips"]["0"]
    assert occurrence["printed_adjacent_tooltips"] == ["ArchivistArchivist: Spell Points +20 (Non-stacking)"]
    assert source.restore(item, meta)["affixes"] == [dict(name="Minor Mnemonic Aid clicky", type="Bool", value=1)]
    for key, wrong in (("charges", 3), ("printed_restoration", "10-36 spell points"), ("caster_level", 2), ("uses_per_day", 1), ("tooltip", occurrence["tooltip"] + " "), ("printed_adjacent_tooltips", [])):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = wrong
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_devoted_goggles_heal_and_power_rank():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    name = "Devoted Goggles"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[1379]
    meta = HM.load()["records"][name]
    receipt = source._rows(source.RECEIPTS)[name]
    observed = source._rows(source.SHARD / (source.DIRECT_PASSIVE + ".json"))[name]
    assert item["name"] == name
    assert meta["revid"] == receipt["revision"] == observed["revision"] == 741883
    assert [(o["position"], o["raw"], o["printed"]) for o in receipt["occurrences"]] == [(0, 0, "Heal +3"), (1, 1, "Power I")]
    assert meta["quests"] == ["Sacrifices"]
    assert source.restore(item, meta)["affixes"] == [dict(name="Heal", type="Competence", value="3"), dict(name="Power", type="Enhancement", value="1")]
    for idx, key, wrong in ((0, "tooltip", observed["tooltips"]["0"] + " "), (1, "tooltip", observed["tooltips"]["1"].replace("Sorcerer", "Wizard")), (1, "printed", "Power II"), (0, "printed_location", "Sacrifices"), (0, "printed_adjacent_tooltips", [])):
        bad = deepcopy(receipt)
        bad["occurrences"][idx][key] = wrong
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_murlynd_spoon_manual_daily_use():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    name = "Murlynd's Spoon"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[5918]
    meta = HM.load()["records"][name]
    receipt = source._rows(source.RECEIPTS)[name]
    observed = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))[name]
    assert item["name"] == name
    assert meta["revid"] == receipt["revision"] == observed["revision"] == 743926
    occurrence, = receipt["occurrences"]
    assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (0, 0, "Murlynd's Spoon — 1 Charges")
    assert occurrence["tooltip"] == observed["tooltips"]["0"]
    assert source.restore(item, meta)["affixes"] == [dict(name="Murlynd's Spoon clicky", type="Bool", value=1)]
    for key, wrong in (("charges", 2), ("caster_level", 2), ("uses_per_day", 2), ("printed_recharge_per_day", 1), ("tooltip", occurrence["tooltip"] + " "), ("printed_tips", "")):
        bad = deepcopy(receipt)
        bad["occurrences"][0][key] = wrong
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_pendant_and_bracelet_activation_qualifiers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    rows = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))
    proofs = source._rows(source.RECEIPTS)
    for index, name, revision, marker, charges, daily in (
        (6250, "Phiarlan's Pendant of Time", 744022, "Warp Time", 1, 1),
        (581, "Bracelet of Friends", 742038, "Summon Party Member", 10, None),
    ):
        item, meta, proof, observed = raw[index], HM.load()["records"][name], proofs[name], rows[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == observed["revision"] == revision
        occurrence, = proof["occurrences"]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (0, 0, f"{marker} — {charges} Charges")
        assert occurrence["uses_per_day"] == daily
        assert occurrence["tooltip"] == observed["tooltips"]["0"]
        assert source.restore(item, meta)["affixes"] == [dict(name=marker + " clicky", type="Bool", value=1)]
        for key, wrong in (("charges", charges + 1), ("uses_per_day", 2), ("printed_recharge_per_day", 1), ("tooltip", occurrence["tooltip"] + " "), ("printed_tips", [])):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = wrong
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_greater_bracelet_and_ointment_qualifiers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    rows = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))
    proofs = source._rows(source.RECEIPTS)
    for index, name, revision, marker, charges in (
        (3011, "Greater Bracelet of Friends", 742901, "Summon Adventuring Party", 10),
        (3412, "Keoghtom's Ointment", 743166, "Keoghtom's Ointment", 5),
    ):
        item, meta, proof, observed = raw[index], HM.load()["records"][name], proofs[name], rows[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == observed["revision"] == revision
        occurrence, = proof["occurrences"]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (0, 0, f"{marker} — {charges} Charges")
        assert occurrence["uses_per_day"] is None
        assert occurrence["tooltip"] == observed["tooltips"]["0"]
        assert source.restore(item, meta)["affixes"] == [dict(name=marker + " clicky", type="Bool", value=1)]
        mutations = [("charges", charges + 1), ("uses_per_day", 1), ("printed_recharge_per_day", 1), ("tooltip", occurrence["tooltip"] + " "), ("printed_tips", [])]
        if name == "Keoghtom's Ointment":
            mutations.append(("printed_consumption", ""))
        for key, wrong in mutations:
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = wrong
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_titan_roc_activations_remain_separate():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    rows = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))
    proofs = source._rows(source.RECEIPTS)
    for index, name, revision, marker, charges, daily in (
        (2887, "Gloves of Titan's Grip", 631143, "Titan's Grip", 3, 1),
        (3765, "Legendary Cape of the Roc", 631910, "Roc's Strength", 5, 5),
    ):
        item, meta, proof, observed = raw[index], HM.load()["records"][name], proofs[name], rows[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == observed["revision"] == revision
        occurrence = proof["occurrences"][0]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (0, 0, f"{marker} — {charges} Charges (Recharged/Day:{daily})")
        assert occurrence["charges"] == charges and occurrence["uses_per_day"] == daily
        result = source.restore(item, meta)["affixes"]
        assert result[0] == dict(name=marker + " clicky", type="Bool", value=1)
        if index == 2887:
            assert result[1:] == [dict(name="Strength", type="Enhancement", value="6")]
        else:
            assert len(result) == 1
        for key, wrong in (("charges", charges + 1), ("printed_recharge_per_day", daily + 1), ("tooltip", occurrence["tooltip"] + " "), ("printed_adjacent_tooltips", []), ("printed_conditional_reaper", [])):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = wrong
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_madstone_rod_and_historic_axe_activation():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    rows = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))
    proofs = source._rows(source.RECEIPTS)
    for index, name, revision, marker, charges, daily in (
        (5616, "Madstone Rod", 743835, "Dispel Madstone Effects", 50, None),
        (2977, "Great Axe of the Chained Soldier (historic)", 742886, "Break Enchantment", 1, 1),
    ):
        item, meta, proof, observed = raw[index], HM.load()["records"][name], proofs[name], rows[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == observed["revision"] == revision
        occurrence, = proof["occurrences"]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (1, 0, f"{marker} — {charges} Charges")
        assert occurrence["uses_per_day"] == daily
        assert occurrence["tooltip"] == observed["tooltips"]["1"]
        assert source.restore(item, meta)["affixes"] == [dict(name=marker + " clicky", type="Bool", value=1)]
        for key, wrong in (("charges", charges + 1), ("uses_per_day", 2), ("tooltip", occurrence["tooltip"] + " "), ("printed_adjacent_tooltips", []), ("printed_description", ""), ("printed_tips", "corrupted")):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = wrong
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_boots_activations_preserve_disabled_and_reactive_context():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    rows = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))
    proofs = source._rows(source.RECEIPTS)
    for index, name, revision, pos, marker, charges, daily in (
        (5615, "Madstone Boots", 633358, 3, "Madstone Rage", 1, 1),
        (5406, "Legendary Warded Sewer Waders", 633170, 0, "Longstrider", 0, None),
    ):
        item, meta, proof, observed = raw[index], HM.load()["records"][name], proofs[name], rows[name]
        assert item["name"] == name
        assert meta["revid"] == proof["revision"] == observed["revision"] == revision
        occurrence, = proof["occurrences"]
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (pos, 0, f"{marker} — {charges} Charges")
        assert occurrence["uses_per_day"] == daily
        assert occurrence["tooltip"] == observed["tooltips"][str(pos)]
        assert source.restore(item, meta)["affixes"] == [dict(name=marker + " clicky", type="Bool", value=1)]
        if index == 5406:
            assert occurrence["printed_tips"] == "Bug: Longstrider clicky is missing charges so it does not work."
        else:
            assert "This effect stacks with the Madstone Rage clicky." in occurrence["printed_adjacent_tooltips"][3]
        for key, wrong in (("charges", charges + 1), ("uses_per_day", 2), ("tooltip", occurrence["tooltip"] + " "), ("printed_adjacent_tooltips", []), ("printed_tips", "incorrect"), ("printed_conditional_reaper", [])):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = wrong
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_epic_unkor_jerky_preserves_separate_weapon_owners():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    item = raw[2385]
    name = "Epic Unkor's Cleaver"
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    observed = source._rows(source.SHARD / (source.DIRECT_ACTIVATION + ".json"))[name]
    assert item["name"] == name and meta["revid"] == proof["revision"] == observed["revision"] == 741929
    o, = proof["occurrences"]
    assert (o["position"], o["raw"], o["charges"], o["uses_per_day"], o["caster_level"]) == (6, 0, 1, 1, 10)
    assert o["printed"] == "Jerky — 1 Charges"
    assert o["tooltip"] == observed["tooltips"]["6"]
    assert source.restore(item, meta)["affixes"] == [dict(name="Jerky clicky", type="Bool", value=1)]
    for key, wrong in (("charges", 3), ("uses_per_day", 3), ("tooltip", o["tooltip"]+" "), ("printed_adjacent_tooltips", []), ("independent_fixed_rosters", {}), ("current_occurrence_receipt", {})):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = wrong
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_direct_exact_crownblade_and_legacy_dagger_charge_fields():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]
    for i, name, rev, raw, label, charges, day, cl in (
        (6451, "Reflection of the Crownblade", 744104, 1, "The Crownblade's Blessing", 1, 1, 30),
        (2151, "Epic Ornamented Dagger (legacy) (level 20)", 742544, 0, "Lesser Maximize", 3, 3, 12),
    ):
        item=items[i]
        proof=source._rows(source.RECEIPTS)[name]
        obs=source._rows(source.SHARD/(source.DIRECT_ACTIVATION+".json"))[name]
        o=proof["occurrences"][-1]
        assert meta[name]["revid"]==proof["revision"]==obs["revision"]==rev
        assert (o["position"], o["raw"], o["charges"],o["uses_per_day"],o["caster_level"])==(6,raw,charges,day,cl)
        assert o["tooltip"]==obs["tooltips"]["6"]
        out=source.restore(item,meta[name])["affixes"]
        assert out[-1]==dict(name=label+" clicky",type="Bool",value=1)
        if i==6451:
            assert out[0]==dict(name="Legendary Radiance",type="Bool",value=1)
        else:
            assert "Expression error:" in o["printed_adjacent_tooltips"][4]
            assert o["printed_upgrade_lines"][0]=="Upgradeable - Tier 2"
        for key, wrong in (("charges",charges+1),("uses_per_day",day+1),("tooltip",o["tooltip"]+" "),("printed_adjacent_tooltips",[]),("current_passive_receipt",{})):
            bad=deepcopy(proof)
            bad["occurrences"][-1][key]=wrong
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta[name],bad)


def test_direct_exact_dagger24_and_alarphon_spell_selection():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items=json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta=HM.load()["records"]
    for i,name,rev,pos,raw,label,charges,day,cl in (
        (2152,"Epic Ornamented Dagger (legacy) (level 24)",742545,7,0,"Lesser Maximize",3,3,12),
        (73,"Alarphon's Staff",741975,4,1,"Alarphon's Staff: Spell Selection",25,0,20),
    ):
        item=items[i]
        proof=source._rows(source.RECEIPTS)[name]
        obs=source._rows(source.SHARD/(source.DIRECT_ACTIVATION+".json"))[name]
        o=proof["occurrences"][-1]
        assert meta[name]["revid"]==proof["revision"]==obs["revision"]==rev
        assert (o["position"],o["raw"],o["charges"],o["uses_per_day"],o["caster_level"])==(pos,raw,charges,day,cl)
        assert o["tooltip"]==obs["tooltips"][str(pos)]
        out=source.restore(item,meta[name])["affixes"]
        assert out[-1]==dict(name=label+" clicky",type="Bool",value=1)
        if i==73:
            assert out[0]==dict(name="Elemental Manipulation",type="Bool",value=1)
            assert "one charge every thirty seconds exactly, whilst not in use." in o["printed_recharge_context"][2]
            assert o["printed_trait"]=="Class Required: Wizard, Sorcerer, Bard"
        else:
            assert "Expression error:" in o["printed_adjacent_tooltips"][4]
            assert "Spell Lore VII → Spell Lore VIII" in o["printed_upgrade_lines"]
        for key,wrong in (("charges",charges+1),("uses_per_day",day+1),("tooltip",o["tooltip"]+" "),("printed_adjacent_tooltips",[]),("current_passive_receipt",{})):
            bad=deepcopy(proof)
            bad["occurrences"][-1][key]=wrong
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta[name],bad)


def test_broccoli_bashers_exact_everbright_presence_and_not_second_activation():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[662]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    assert item["name"] == "Broccoli Bashers" and item["affixes"] == []
    assert meta["revid"] == proof["revision"] == 742052
    occurrence, = proof["occurrences"]
    assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (4, 0, "Everbright")
    assert "An everbright shield" in occurrence["tooltip"]
    assert occurrence["printed_adjacent_tooltips"][-1] == "Blinding FlashBlinding FlashCaster level: 5Charges: 3 (3/day) — 3 Charges"
    assert source.restore(item, meta)["affixes"] == [dict(name="Everbright", type="Bool", value=1)]
    for key in ("tooltip", "printed_weapon_type", "printed_adjacent_tooltips", "current_passive_row", "current_carrier"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_brussel_and_shadowblade_10_exact_named_markers_keep_qualifiers():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, effect, qualifier in (
        (682, "Brussel Sprout Beater", 742054, "Everbright", "An everbright shield"),
        (6862, "Shadowblade (level 10)", 744183, "Nightmares", "below 500 Hit Points"),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        occurrence, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == []
        assert meta["revid"] == proof["revision"] == rev
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (4, 0, effect)
        assert qualifier in occurrence["tooltip"]
        if idx == 6862:
            assert "above 500 Hit Points" in occurrence["tooltip"]
            assert "Expires in: 30 minutes" in occurrence["printed_binding"]
        else:
            assert occurrence["printed_adjacent_tooltips"][-1] == "Blinding FlashBlinding FlashCaster level: 5Charges: 3 (3/day) — 3 Charges"
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for key in ("tooltip", "printed_weapon_type", "printed_binding", "printed_adjacent_tooltips", "current_carrier"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_shadowblade_15_20_keep_exact_nonmonotonic_nightmare_thresholds():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, effect, limit in (
        (6863, "Shadowblade (level 15)", 744184, "Greater Nightmares", "1,500"),
        (6864, "Shadowblade (level 20)", 744185, "Improved Nightmares", "1,000"),
    ):
        item = raw[idx]
        shard = HM.load()
        meta = shard["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        occurrence, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == []
        assert meta["revid"] == proof["revision"] == shard["reviewed_empty_blade_locations"][name] == rev
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (4, 0, effect)
        assert f"below {limit} Hit Points" in occurrence["tooltip"]
        assert f"above {limit} Hit Points" in occurrence["tooltip"]
        assert "significant Force damage" in occurrence["tooltip"]
        assert occurrence["printed_location"] == "" and "Expires in: 30 minutes" in occurrence["printed_binding"]
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for key in ("tooltip", "printed_binding", "printed_upgrade", "printed_location", "current_carrier"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_shadowblade_25_30_keep_literal_nightmare_thresholds_and_terminal_variant():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, effect, limit, upgrade in (
        (6865, "Shadowblade (level 25)", 744186, "Superior Nightmares", "2,500", "Spell Casting to Shadowblade (level 30)"),
        (6866, "Shadowblade (level 30)", 744187, "Sovereign Nightmares", "5,000", ""),
    ):
        item = raw[idx]
        shard = HM.load()
        meta = shard["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        occurrence, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == []
        assert meta["revid"] == proof["revision"] == shard["reviewed_empty_blade_locations"][name] == rev
        assert (occurrence["position"], occurrence["raw"], occurrence["printed"]) == (4, 0, effect)
        assert f"below {limit} Hit Points" in occurrence["tooltip"]
        assert f"above {limit} Hit Points" in occurrence["tooltip"]
        assert "significant Force damage" in occurrence["tooltip"]
        assert occurrence["printed_upgrade"] == upgrade and occurrence["printed_location"] == ""
        assert source.restore(item, meta)["affixes"] == [dict(name=effect, type="Bool", value=1)]
        for key in ("tooltip", "printed_upgrade", "printed_binding", "current_carrier"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_epic_slice_current_literal_membership_before_existing_pair_guard():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, set_catalog as SC
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[2286]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    o, = proof["occurrences"]
    marker = "Epic Slice 'n Dice Set"
    assert item["name"] == "Epic Slice" and item["affixes"] == []
    assert meta["revid"] == proof["revision"] == 671208
    assert (o["position"], o["raw"], o["printed"]) == (5, 0, marker)
    assert "both items" in o["tooltip"] and "+2 Quality bonus to Sneak Attack" in o["tooltip"]
    assert "Epic The Devil's Handiwork" in o["printed_adjacent_tooltips"][5]
    assert source.restore(item, meta)["affixes"] == [dict(name=marker, type="Bool", value=1)]
    resolved, _ = HM.apply([item], HM.load(), HM.load_rulings())
    resolved = resolved[0]
    assert "Epic The Devil's Handiwork" in resolved["sets"]
    corrected = SC.correct_slice_dice_membership(resolved)
    assert corrected["sets"] == resolved["sets"] + [marker]
    assert all(a["name"] != marker for a in corrected["affixes"])
    for key in ("tooltip", "printed_adjacent_tooltips", "printed_conditional_reaper", "affix_carrier_source"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_epic_midnight_greetings_exact_compound_finesse_keeps_clever_strike():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_armor_effects as armor
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[2130]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    o, = proof["occurrences"]
    assert item["name"] == "Epic Midnight Greetings" and item["affixes"] == []
    assert meta["revid"] == proof["revision"] == 742535
    assert (o["position"], o["raw"], o["printed"]) == (5, 0, "Finesse +9")
    assert o["explicit_feat"] == "Weapon Finesse" and o["explicit_dex_bonus_type"] == "Enhancement" and o["explicit_dex_bonus"] == 9
    grant = dict(name="Finesse", value="9")
    restored = source.restore(item, meta)
    assert restored["affixes"] == [grant]
    assert armor.restore(restored, armor.armor_effect_hosts()[item["name"]], meta) == [grant, dict(name="Clever Strike", type="Bool", value=1)]
    for key in ("tooltip", "explicit_feat", "explicit_dex_bonus_type", "explicit_dex_bonus", "current_armor_row", "current_carrier"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_legendary_finesse_and_jinx_hidden_penalty_keep_exact_scope():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_armor_effects as armor
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, pos, label, grant in (
        (4754, "Legendary Midnight Greetings", 743659, 5, "Finesse +13", dict(name="Finesse", value="13")),
        (3385, "Jinx's Vexation", 745047, 3, "Hidden effect: Will Save -3", dict(name="Will Save", type="Penalty", value="-3")),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == []
        assert meta["revid"] == proof["revision"] == rev
        assert (o["position"], o["raw"], o["printed"]) == (pos, 0, label)
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        if idx == 4754:
            assert o["explicit_feat"] == "Weapon Finesse" and o["explicit_dex_bonus_type"] == "Enhancement" and o["explicit_dex_bonus"] == 13
            assert armor.restore(restored, armor.armor_effect_hosts()[name], meta) == [dict(name="Utter Disintegration", type="Bool", value=1), grant]
        else:
            assert o["explicit_penalty"] == -3 and o["explicit_target"] == "Will saves"
            assert "Hidden effect:  Will Save -3" in o["tooltip"]
        for key in ("tooltip", "printed_adjacent_tooltips", "current_carrier", "printed_binding"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_glass_cannon_equipped_fortification_penalty_exact_page_order():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[2851]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    o, = proof["occurrences"]
    assert item["name"] == "Glass Cannon" and item["affixes"] == []
    assert proof["revision"] == meta["revid"] == 742853
    assert (o["position"], o["raw"], o["printed"]) == (5, 0, "Fortification Penalty (-25%)")
    assert o["explicit_penalty_percent"] == -25 and o["explicit_scope"] == "While equipped"
    restored = source.restore(item, meta)
    assert restored["affixes"] == [dict(name="Fortification", type="Penalty", value="-25")]
    assert o["current_item_typed_positions"] == [2, 3, 4] and o["current_item_imbue_position"] == 7
    _, grants = carriers.carrier_affixes(restored)
    assert grants == [dict(name="Force Spell Power", type="Equipment", value="125"),
                      dict(name="Kinetic Lore", type="Equipment", value="18"),
                      dict(name="Intelligence", type="Enhancement", value="11"),
                      dict(name="Fortification", type="Penalty", value="-25")]
    for key in ("tooltip", "explicit_penalty_percent", "explicit_scope", "current_item_imbue_position", "current_category_row"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_earthshatter_current_rock_shattering_preserves_conditional_presence():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[1698]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    o, = proof["occurrences"]
    assert item["name"] == "Earthshatter Warhammer" and item["affixes"] == []
    assert proof["revision"] == meta["revid"] == 742379
    assert (o["position"], o["raw"], o["printed"]) == (3, 0, "Rock Shattering")
    assert o["chance_unspecified"] is True
    assert "stone-like creatures" in o["explicit_trigger"] and "turned to stone" in o["explicit_trigger"]
    assert o["printed_tips"][0] == "Monsters slain by the Rock Shattering effect will be credited to Misadventure instead of the player."
    grant = dict(name="Rock Shattering", type="Bool", value=1)
    restored = source.restore(item, meta)
    assert restored["affixes"] == [grant]
    _, grants = carriers.carrier_affixes(restored)
    assert grants == [dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+5"), grant]
    for key in ("tooltip", "explicit_trigger", "chance_unspecified", "printed_tips", "current_fixed_weapon_labels"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_holy_flame_signed_penalty_and_sinister_offhand_scope_exact():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_armor_effects as armor
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, pos, grant in (
        (1010, "Club of the Holy Flame", 742179, 0, dict(name="Enhancement Bonus (Weapon)", type="Penalty", value="-1")),
        (7087, "Sinister Handaxe", 724198, 4, dict(name="Better Offhanded", type="Bool", value=1)),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == []
        assert proof["revision"] == meta["revid"] == rev
        assert (o["position"], o["raw"]) == (pos, 0)
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        if idx == 1010:
            assert o["explicit_penalty"] == -1 and o["explicit_scope"] == "attack and damage rolls"
            assert o["printed_ml"] == "None" and meta["ml"] == 1
        else:
            assert o["explicit_scope"] == "While this item is in your offhand" and o["explicit_amount"] == "+2[W]"
            assert armor.restore(restored, armor.armor_effect_hosts()[name], meta) == [
                dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+5"),
                dict(name="Bleed", type="Bool", value=1),
                dict(name="Keen", type="Bool", value=1), grant]
        for key in ("tooltip", "explicit_scope", "printed_damage", "retained_url_source"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_filthy_kukri_unravel_and_gnashtooth_stench_exact():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, rev, position, label, adjacent in (
        (2562, "Filthy Kukri", 672505, 2, "Unraveling Enchantments", [
            dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+1"),
            dict(name="Deception", type="Bool", value=1)]),
        (2907, "Gnashtooth Sickle", 742879, 1, "Stench", [
            dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+2")]),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == []
        assert proof["revision"] == meta["revid"] == rev
        assert (o["position"], o["raw"], o["printed"]) == (position, 0, label)
        if idx == 2562:
            assert o["historical_notice"] == "This page is about an item that no longer drops in-game."
            assert o["printed_upgrade"] == "Unraveling Enchantments to Midnight Greetings"
        else:
            assert o["explicit_trigger"] == "On critical hits" and o["no_numeric_slow_or_duration"] is True
        grant = dict(name=label, type="Bool", value=1)
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        assert carriers.carrier_affixes(restored)[1] == adjacent + [grant]
        for key in ("tooltip", "printed_upgrade", "current_carrier", "printed_adjacent_tooltips",
                    "historical_notice" if idx == 2562 else "explicit_trigger"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_ring_of_balance_stability_preserves_true_neutral_scope():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_armor_effects as armor
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[6502]
    meta = HM.load()["records"][item["name"]]
    proof = source._rows(source.RECEIPTS)[item["name"]]
    o, = proof["occurrences"]
    assert item["name"] == "Ring of Balance" and item["affixes"] == []
    assert proof["revision"] == meta["revid"] == 731230
    assert (o["position"], o["raw"], o["printed"]) == (2, 0, "Stability")
    assert o["explicit_alignment"] == "True Neutral"
    assert o["explicit_ac_bonus"] == ["Deflection", 2]
    assert o["explicit_saves_bonus"] == ["Resistance", 2]
    grant = dict(name="Stability", type="Bool", value=1)
    restored = source.restore(item, meta)
    assert restored["affixes"] == [grant]
    assert armor.restore(restored, armor.armor_effect_hosts()[item["name"]], meta) == [
        dict(name="Dismissal clicky", type="Bool", value=1),
        dict(name="Balance", type="Competence", value="13"), grant]
    for key in ("tooltip", "explicit_alignment", "explicit_ac_bonus", "explicit_saves_bonus", "current_armor_row"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_mins_handwraps_and_crownblade_ranged_threat_exact_sources():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for idx, name, revision, position, grant in (
        (5755, "Min's Handwraps", 741905, 0, dict(name="Minor Flaming", type="Bool", value=1)),
        (984, "Cloak of the Crownblade", 685088, 1, dict(name="Distant Incite", value="23")),
        (3862, "Legendary Cloak of the Crownblade", 685292, 1, dict(name="Distant Incite", value="44")),
    ):
        item, meta = raw[idx], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == []
        assert proof["revision"] == meta["revid"] == revision and (o["position"], o["raw"]) == (position, 0)
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        if idx == 5755:
            assert o["printed_ml"] == "None" and meta["ml"] == 1
            drift = ("printed_damage", "printed_location", "explicit_trigger", "tooltip")
        else:
            assert o["stated_bonus_type"] is None and "type" not in grant
            assert o["explicit_scope"] == "increased threat generation from ranged damage" and o["explicit_value_percent"] == int(grant["value"])
            out = carriers.carrier_affixes(restored)[1]
            assert out.count(grant) == 1
            assert not any(x.get("name") == "Distant Incite" and "type" in x for x in out)
            drift = ("explicit_scope", "explicit_value_percent", "stated_bonus_type", "tooltip", "retained_numeric_owner")
        for key in drift:
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_hand_of_tombs_and_undying_crossbow_exact_vorpal_scopes():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, pos, label in (
        (3141, "Hand of the Tombs", 741627, 2, "Disrupting Weapons"),
        (6467, "Repeating Light Crossbow of the Undying Age", 744112, 3, "Sovereign Vorpal"),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        o, = proof["occurrences"]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        assert item["name"] == name and item["affixes"] == []
        assert proof["revision"] == meta["revid"] == rev
        assert (o["position"], o["raw"], o["printed"]) == (pos, 0, label)
        grant = dict(name=label, type="Bool", value=1)
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        if i == 3141:
            assert "melee and ranged weapons" in o["tooltip"] and "confirmed as a critical hit" in o["tooltip"]
            assert "Powerful undead may resist" in o["tooltip"]
        else:
            assert "Passive: +0.5[W]" in o["tooltip"] and "fewer than 3000 Hit Points" in o["tooltip"]
            assert "above 3000 Hit Points, they take 300 damage" in o["tooltip"]
            assert carriers.carrier_affixes(restored)[1].count(grant) == 1
        for key in ("printed", "tooltip", "source_evidence_sha", "position"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        original_rows = source._rows
        for key in ("tooltip", "location", "revision", "current_typed_receipt"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)


def test_nova_and_cloak_of_invisibility_exact_source_fields():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, positions, grants in (
        (6070, "Nova, the Wild Star", 668754, [[2, 0]], [dict(name="Touched by Wild Magic", type="Bool", value=1)]),
        (946, "Cloak of Invisibility", 731572, [[1, 0], [2, 1]], [dict(name="Invisibility (Protection", type="Deflection", value="2"), dict(name="Ghostly", type="Bool", value=1)]),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert [[o["position"], o["raw"]] for o in proof["occurrences"]] == positions
        assert source.restore(item, meta)["affixes"] == grants
        if i == 6070:
            assert fields["presence_only"] and fields["tooltip_describes_deck_not_weapon"]
            assert "deck of Tarokka Cards" in fields["tooltip"]
        else:
            assert fields["explicit_ac_bonus_scope"] == "Armor Class" and fields["explicit_ac_bonus_value"] == 2
            assert fields["explicit_ac_bonus_type"] == "Deflection" and fields["explicit_ghostly_melee_only"]
            assert "Your melee attacks" in fields["tooltips"]["2"]
            assert "Caster level: 3Charges: 1 (1/day)" in fields["tooltips"]["0"]
        for index, occurrence in enumerate(proof["occurrences"]):
            for key in ("tooltip", "printed", "source_evidence_sha"):
                bad = deepcopy(proof)
                bad["occurrences"][index][key] = "changed"
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        original_rows = source._rows
        for key in ("location", "owner_tokens", "old_grants", "typed_receipt"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)


def test_knife_toed_boots_thorn_guard_exact_ranks_and_no_stated_type():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, rank in ((3432, "Knife Toed Boots", 741850, 4), (4612, "Legendary Knife Toed Boots", 741842, 6)):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert fields["explicit_rank"] == rank and fields["explicit_damage_dice"] == f"{rank}d8"
        assert fields["stated_bonus_type"] is None and fields["explicit_damage_type"] == "Piercing"
        assert fields["explicit_trigger"] == "When you are hit or missed in combat" and fields["chance_unspecified"]
        assert (o["position"], o["raw"], o["printed"]) == (0, 0, f"Thorn Guard +{rank}")
        grant = dict(name="Thorn Guard", value=str(rank))
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        out = carriers.carrier_affixes(restored)[1]
        assert out.count(grant) == 1 and not any(x.get("name") == "Thorn Guard" and "type" in x for x in out)
        for key in ("tooltip", "printed", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        original_rows = source._rows
        for key in ("explicit_rank", "explicit_damage_dice", "explicit_trigger", "stated_bonus_type", "current_fixed_combat_csv"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)


def test_rahl_hidden_all_threat_and_pendant_enchanting_death_exact_scopes():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, pos, rank, scope, label in (
        (6406, "Rahl's Might", 744072, 5, 15, "all threat generated", "Increases all threat generated by"),
        (6174, "Pendant of Bottled Moonlight", 744751, 1, 3, "caster level when casting enchantment and necromancy spells", "Enchanting Death"),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"]) == (pos, 0)
        assert fields["explicit_rank"] == rank and fields["explicit_scope"] == scope and fields["stated_bonus_type"] is None
        grant = dict(name=label, value=str(rank))
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        out = carriers.carrier_affixes(restored)[1]
        assert out.count(grant) == 1 and not any(x.get("name") == label and "type" in x for x in out)
        for key in ("tooltip", "printed", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        original_rows = source._rows
        for key in ("explicit_rank", "explicit_scope", "stated_bonus_type", "csv_rows", "typed_receipt"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)


def test_improved_bashing_x_is_rank_not_damage_or_auto_bash_chance():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, pos in ((6370, "Purple Dragon Shield", 634074, 3), (8004, "Ultimatum", 713836, 2)):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"], o["printed"]) == (pos, 0, "Improved Bashing X")
        assert fields["printed_rank"] == "X" and fields["rank_is_not_chance_percent"]
        assert fields["explicit_on_shield_bash_damage"] == "5d4 Bludgeoning"
        assert fields["explicit_on_melee_hit_chance_percent"] == 20 and fields["stated_bonus_type"] is None
        grant = dict(name="Improved Bashing", value="10")
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        out = carriers.carrier_affixes(restored)[1]
        assert out.count(grant) == 1 and not any(x.get("name") == "Improved Bashing" and "type" in x for x in out)
        for key in ("tooltip", "printed", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        original_rows = source._rows
        for key in ("printed_rank", "explicit_on_shield_bash_damage", "explicit_on_melee_hit_chance_percent", "stated_bonus_type", "csv_rows", "owner_tokens"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)


def test_artifact_bones_explicit_enhancement_absorption_channels():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, label, channels in (
        (7675, "The Heart of Suulomades", 678557, "Devil's Bones", ["Fire", "Evil"]),
        (7660, "The Fang of Xyzzy", 635341, "Hound's Bones", ["Acid", "Evil"]),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"], o["printed"]) == (3, 0, label + " +23%")
        assert fields["explicit_absorption_percent"] == 23 and fields["explicit_absorption_types"] == channels
        assert fields["stated_bonus_type"] == "Enhancement"
        grant = dict(name=label, type="Enhancement", value="23")
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        out = carriers.carrier_affixes(restored)[1]
        assert out.count(grant) == 1
        for key in ("tooltip", "printed", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        original_rows = source._rows
        for key in ("explicit_absorption_percent", "explicit_absorption_types", "stated_bonus_type", "named_blood_csv", "owner_tokens"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)


def test_exact_good_luck_base_rank_excludes_nested_upgrade():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    grant = dict(name="Good Luck", type="Luck", value="2")
    for i, name, rev, pos in (
        (3281, "Idol of Fortune", 631520, 1),
        (5688, "Manual of Stealthy Pilfering", 633424, 0),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"], o["printed"]) == (pos, 0, "Good Luck +2")
        assert fields["stated_bonus_type"] == "Luck" and fields["explicit_value"] == 2
        assert fields["explicit_scope"] == "all saves and skill checks"
        assert "→ Good Luck  +3" in fields["nested_upgrade_tooltip"]
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        out = carriers.carrier_affixes(restored)[1]
        assert out.count(grant) == 1
        assert dict(name="Good Luck", type="Luck", value="3") not in out
        original_rows = source._rows
        for key in ("tooltip", "explicit_value", "stated_bonus_type", "explicit_scope", "nested_upgrade_tooltip", "adjacent_receipt", "owner_tokens"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)
        for key in ("tooltip", "printed", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_orb_elemental_absorption_preserves_passive_compound_grant():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, n in (
        (2936, "Golden Orb of Death (level 26)", 700642, 20),
        (2937, "Golden Orb of Death (level 7)", 700643, 10),
    ):
        grant = dict(name="Elemental Absorption", type="Enhancement", value=str(n))
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"], o["printed"]) == (1, 0, f"Elemental Absorption +{n}%")
        assert fields["stated_bonus_type"] == "Enhancement" and fields["explicit_absorption_percent"] == n
        assert fields["explicit_absorption_types"] == ["Acid", "Cold", "Fire", "Electrical", "Sonic"]
        assert fields["activation"] == "Passive" and fields["resistance_qualifier"] == "after resistance have been taken into account."
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        out = carriers.carrier_affixes(restored)[1]
        assert out.count(grant) == 1
        original_rows = source._rows
        for key in ("tooltip", "explicit_absorption_percent", "explicit_absorption_types", "activation", "resistance_qualifier", "stated_bonus_type", "passive_receipt", "typed_receipt", "owner_tokens"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)
        for key in ("tooltip", "printed", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_warblade_mineral_and_heroic_coalesced_flame_markers():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    from src import acquisition_filters as AC
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, pos, coord, label in (
        (6452, "Reflection of the Warblade", 744106, 1, 0, "Legendary Mineral"),
        (6472, "Resplendant Fury", 634196, 5, 1, "Coalesced Flame"),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o = proof["occurrences"][-1]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"], o["printed"]) == (pos, coord, label)
        grant = dict(name=label, type="Bool", value=1)
        restored = source.restore(item, meta)
        assert restored["affixes"][coord] == grant
        out = carriers.carrier_affixes(restored)[1]
        assert out.count(grant) == 1
        if name == "Reflection of the Warblade":
            assert AC.WARBLADE_SIGIL_RECIPES[name] == rev
            assert fields["explicit_dr_text"] == "Adamantine, Byeshk, Cold Iron, Mithral, and Adamantine DR"
            assert fields["maximum_durability"] == 150
            mutation_keys = ("explicit_dr_text", "maximum_durability", "current_metadata", "armor_receipt", "csv_rows")
        else:
            assert restored["affixes"][0] == dict(name="Radiance", type="Insight", value="47")
            assert fields["trigger"] == "Whenever you cast a Fire or Light spell"
            assert (fields["temporary_spell_points"],fields["duration_seconds"],fields["minimum_trigger_interval_seconds"]) == (50,30,45)
            mutation_keys = ("trigger", "temporary_spell_points", "duration_seconds", "minimum_trigger_interval_seconds", "prior_literal_receipt", "lore_csv")
        original_rows = source._rows
        for key in ("tooltip", "owner_tokens", "typed_receipt", *mutation_keys):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = original_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name: changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)
        for key in ("tooltip", "printed", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][-1][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_shining_silver_scales_absorption():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    item = raw[7062]
    name = item["name"]
    assert name == "Silver Dragonscale Capelet"
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
    fields = observed["direct_fields"]
    o, = proof["occurrences"]
    assert item["affixes"] == [] and meta["revid"] == proof["revision"] == 634771
    assert (o["position"],o["raw"],o["printed"]) == (3,0,"Shining Silver Scales +35%")
    assert fields["explicit_absorption_type"] == "Cold" and fields["explicit_absorption_percent"] == 35
    assert fields["stated_bonus_type"] == "Enhancement"
    grant = dict(name="Shining Silver Scales", type="Enhancement", value="35")
    restored = source.restore(item,meta)
    assert restored["affixes"] == [grant] and carriers.carrier_affixes(restored)[1].count(grant) == 1
    old_rows = source._rows
    for key in ("tooltip","explicit_absorption_type","explicit_absorption_percent","stated_bonus_type","owner_tokens","passive_receipt"):
        changed = deepcopy(observed)
        changed["direct_fields"][key] = "changed"
        def rows(path):
            records = old_rows(path)
            if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                return dict(records, **{name:changed})
            return records
        with patch.object(source,"_rows",side_effect=rows), TestCase().assertRaises(ValueError):
            source.restore(item,meta)
    for key in ("tooltip","printed","source_evidence_sha"):
        bad=deepcopy(proof);bad["occurrences"][0][key]="changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)


def test_exact_festival_reflex_and_legacy_duelist_nimbleness():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, pos, grant in (
        (2556, "Festival Luck Charms", 742728, 0, dict(name="Good Luck - Reflex", type="Luck", value="1")),
        (1613, "Duelist's Leathers (legacy) (level 8)", 744872, 4, dict(name="Greater Nimbleness", type="Bool", value=1)),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"]) == (pos,0)
        restored = source.restore(item,meta)
        assert restored["affixes"] == [grant] and carriers.carrier_affixes(restored)[1].count(grant) == 1
        if name == "Festival Luck Charms":
            assert fields["printed_ml"] == "None" and fields["stated_bonus_type"] == "Luck"
            assert fields["explicit_value"] == 1 and fields["explicit_scope"] == "Reflex saves"
            keys = ("explicit_value","explicit_scope","stated_bonus_type","printed_ml")
        else:
            assert fields["maximum_dexterity_bonus_increase"] == 2 and fields["armor_check_penalty_reduction"] == 4
            assert fields["nested_upgrade_maximum_dexterity_bonus_increase"] == 4
            assert dict(name="Superior Nimbleness",type="Bool",value=1) not in carriers.carrier_affixes(restored)[1]
            keys = ("maximum_dexterity_bonus_increase","armor_check_penalty_reduction","nested_upgrade_maximum_dexterity_bonus_increase","nested_tier2_enhancement","csv_rows")
        old_rows=source._rows
        for k in ("tooltip","owner_tokens","current_metadata","passive_receipt",*keys):
            altered=deepcopy(observed);altered["direct_fields"][k]="changed"
            def rows(path):
                records=old_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records,**{name:altered})
                return records
            with patch.object(source,"_rows",side_effect=rows),TestCase().assertRaises(ValueError):
                source.restore(item,meta)
        for key in ("tooltip","printed","source_evidence_sha"):
            bad=deepcopy(proof);bad["occurrences"][0][key]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)


def test_exact_madness_wild_frenzy_dc_and_adjacent_owners():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    item = raw[5612]
    name = "Madness of the Demon Lords"
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
    fields = observed["direct_fields"]
    o, = proof["occurrences"]
    assert item["name"] == name and item["affixes"] == [] and meta["revid"] == proof["revision"] == 743834
    assert (o["position"], o["raw"], o["printed"]) == (1, 0, "Wild Frenzy +50")
    assert (fields["dc"], fields["save"], fields["duration_seconds"], fields["bonus_type"]) == (50, "Will", 15, None)
    assert fields["trigger"] == "attack roll of 20 which is confirmed as a critical hit"
    grant = dict(name="Wild Frenzy", value="50")
    restored = source.restore(item, meta)
    assert restored["affixes"] == [grant]
    assert carriers.carrier_affixes(restored)[1] == [
        dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+5"),
        grant, dict(name="Unbalancing", type="Bool", value=1),
    ]
    old_rows = source._rows
    for key in ("tooltip", "dc", "save", "duration_seconds", "bonus_type", "trigger",
                "passive_receipt", "owner_tokens", "csv_rows"):
        changed = deepcopy(observed)
        changed["direct_fields"][key] = "changed"
        def rows(path):
            records = old_rows(path)
            if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                return dict(records, **{name:changed})
            return records
        with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
            source.restore(item, meta)
    for key in ("tooltip", "printed", "source_evidence_sha"):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    # Historic Coronach prints a blank maximum charge tier and undefined tiers.
    assert raw[1099]["affixes"] == [dict(name="Maximum Charge Tier", type="Bool", value=1)]
    assert "literal_wiki_source" not in raw[1099]


def test_exact_accessory_protection_from_evil_preserves_scope():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, revision, value in (
        (3654, "Legendary Book of Spirits", 730987, 6),
        (7461, "Sworn Silver Helm", 635172, 4),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o, = proof["occurrences"]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == revision == proof["revision"]
        assert (o["position"], o["raw"], o["printed"]) == (3, 0, f"Protection from Evil +{value}")
        assert fields["explicit_deflection_ac"] == fields["explicit_resistance_saves"] == value
        assert fields["scope_text"] == "Saves vs Evil Monsters"
        grant = dict(name="Protection from Evil", type="Deflection", value=str(value))
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        if i == 3654:
            assert carriers.armor_effect_affixes(restored)[1].count(grant) == 1
        else:
            assert carriers.carrier_affixes(restored)[1].count(grant) == 1
        old_rows = source._rows
        for key in ("tooltip", "explicit_deflection_ac", "explicit_resistance_saves",
                    "scope_text", "current_metadata", "owner_tokens", "adjacent_receipt"):
            changed = deepcopy(observed)
            changed["direct_fields"][key] = "changed"
            def rows(path):
                records = old_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name:changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)
        for key in ("printed", "tooltip", "source_evidence_sha"):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = "changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)


def test_exact_deific_focus_stack_cap_and_separate_clicky():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, pos, raw_pos, rank, label in (
        (1940, "Epic Deific Diadem", 690645, 1, 1, 2, "Deific Focus II"),
        (5820, "Morion of the Undying", 691048, 3, 0, 3, "Deific Focus III"),
    ):
        item, meta = raw[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD / (source.DIRECT_FLAGS + ".json"))[name]
        fields = observed["direct_fields"]
        o = proof["occurrences"][-1]
        assert item["name"] == name and item["affixes"] == [] and meta["revid"] == rev == proof["revision"]
        assert (o["position"], o["raw"], o["printed"]) == (pos, raw_pos, label)
        assert (fields["rank"], fields["dc_per_stack"], fields["duration_seconds"], fields["stated_bonus_type"]) == (rank, 1, 5, "Sacred")
        assert fields["school_scope"] == "DC of that school" and fields["trigger"] == "On Spell Cast"
        assert fields["clears"] == "Casting a spell from another school clears all stacks of this effect."
        grant = dict(name="Deific Focus", type="Sacred", value=str(rank))
        restored = source.restore(item, meta)
        assert restored["affixes"] == ([dict(name="Lesser Heighten clicky", type="Bool", value=1), grant] if raw_pos else [grant])
        assert carriers.carrier_affixes(restored)[1].count(grant) == 1
        old_rows=source._rows
        for key in ("tooltip", "rank", "dc_per_stack", "duration_seconds",
                    "stated_bonus_type", "school_scope", "clears", "trigger", "owner_tokens", "adjacent_receipt"):
            changed=deepcopy(observed)
            changed["direct_fields"][key]="changed"
            def rows(path):
                records=old_rows(path)
                if path == source.SHARD / (source.DIRECT_FLAGS + ".json"):
                    return dict(records, **{name:changed})
                return records
            with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises(ValueError):
                source.restore(item, meta)
        for key in ("printed", "tooltip", "source_evidence_sha"):
            bad=deepcopy(proof)
            bad["occurrences"][-1][key]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)


def test_exact_upgrade_markers_keep_choices_and_requirements_separate():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, pos, costs in (
        (149, "Ancient Gemstone", 628258, 4, [5,5,5,5,5]),
        (7565, "Terrorweb Chitin Breastplate", 708257, 6, [15,15]),
        (1775, "Embrace of the Spider Queen", 708426, 7, [15]),
        (3231, "Hide of the Goristro", 708590, 6, [15]),
    ):
        item, meta=roster[i],HM.load()["records"][name]
        proof=source._rows(source.RECEIPTS)[name]
        observed=source._rows(source.SHARD/(source.DIRECT_FLAGS+".json"))[name]
        fields=observed["direct_fields"]
        o,=proof["occurrences"]
        assert item["name"]==name and item["affixes"]==[] and meta["revid"]==rev==proof["revision"]
        marker = "Upgrade" if i in (1775,3231) else "Upgrades"
        assert (o["position"],o["raw"])==(pos,0) and o["printed"].startswith(marker+":\n")
        assert fields["explicit_costs"]==costs
        if i==7565:
            assert fields["favor"]==375 and fields["ordered_note"]=="Can be made part of both sets if Knight's Loyalty is added first and Amaunator's Blessing is added second."
        grant=dict(name=marker,type="Bool",value=1)
        restored=source.restore(item,meta)
        assert restored["affixes"]==[grant] and carriers.carrier_affixes(restored)[1].count(grant)==1
        old_rows=source._rows
        for key in ("tooltip","explicit_costs","upgradeable","owner_tokens","adjacent_receipts","csv_rows"):
            changed=deepcopy(observed);changed["direct_fields"][key]="changed"
            def rows(path):
                records=old_rows(path)
                if path==source.SHARD/(source.DIRECT_FLAGS+".json"):
                    return dict(records,**{name:changed})
                return records
            with patch.object(source,"_rows",side_effect=rows),TestCase().assertRaises(ValueError):
                source.restore(item,meta)
        for key in ("printed","tooltip","source_evidence_sha"):
            bad=deepcopy(proof);bad["occurrences"][0][key]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)


def test_cloth_upgrade_markers_preserve_prior_wizardry_and_unsourced_ki():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers
    roster = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for i, name, rev, prefix, residual in (
        (7271, "Spider-spun Caparison", 708531, dict(name="Ki",type="Untyped",value="1"), True),
        (7272, "Spidersilk Robes", 713833, dict(name="Wizardry",type="Enhancement",value="9"), False),
    ):
        item, meta = roster[i], HM.load()["records"][name]
        proof = source._rows(source.RECEIPTS)[name]
        observed = source._rows(source.SHARD/(source.DIRECT_FLAGS+".json"))[name]
        fields = observed["direct_fields"]
        o = proof["occurrences"][-1]
        assert meta["revid"] == rev == proof["revision"]
        assert item["affixes"] == ([prefix] if residual else [])
        assert (o["position"],o["raw"]) == (7,1) and o["printed"].startswith("Upgrade:\n")
        assert fields["explicit_costs"] == [15] and fields["favor"] == 375
        grant = dict(name="Upgrade",type="Bool",value=1)
        restored = source.restore(item,meta)
        assert restored["affixes"] == [prefix,grant]
        assert carriers.carrier_affixes(restored)[1].count(grant) == 1
        old_rows=source._rows
        for key in ("tooltip","explicit_costs","upgradeable","owner_tokens","adjacent_receipts","csv_rows","prior_literal_receipt","residual"):
            changed=deepcopy(observed);changed["direct_fields"][key]="changed"
            def rows(path):
                records=old_rows(path)
                if path==source.SHARD/(source.DIRECT_FLAGS+".json"):
                    return dict(records,**{name:changed})
                return records
            with patch.object(source,"_rows",side_effect=rows),TestCase().assertRaises(ValueError):
                source.restore(item,meta)
        for key in ("printed","tooltip","source_evidence_sha","raw"):
            bad=deepcopy(proof);bad["occurrences"][-1][key]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)


def test_cove_hat_parent_marker_does_not_claim_nested_upgrades():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source
    roster=json.loads(Path(planner_items.RAW_PATH).read_bytes())
    label="Treasure of Crystal Cove Hat Upgrades"
    for i,name,rev,luck in ((54,"Admiral's Tricorne",718657,"30%"),(794,"Captain's Chapeau",718660,"25%"),(1120, "Corsair's Skullcap", 718654, '20%'),(1555, "Dread Admiral's Tricorne", 718656, '35%'),(2731, "Freebooter's Bandana", 718653, '15%'),(7420, "Swabby's Kerchief", 718652, '10%'),(7577, 'The Admiral of Bling', 718658, '35%')):
        item,meta=roster[i],HM.load()["records"][name]
        proof=source._rows(source.RECEIPTS)[name]
        observed=source._rows(source.SHARD/(source.DIRECT_FLAGS+".json"))[name]
        fields=observed["direct_fields"]
        assert item["affixes"]==[] and meta["revid"]==rev==proof["revision"]
        assert fields["printed_ml"]=="None" and luck in fields["nested"][0]
        assert len(fields["nested"])==4 and len(fields["reaper"])==4
        grant=dict(name=label,type="Bool",value=1)
        restored=source.restore(item,meta)
        assert restored["affixes"]==[grant] and restored["affixes"].count(grant)==1
        old_rows=source._rows
        for key in ("nested","reaper","printed_ml","binding","identity_csv_row","link","upgradeable","owner_tokens"):
            changed=deepcopy(observed);changed["direct_fields"][key]="changed"
            def rows(path):
                records=old_rows(path)
                if path==source.SHARD/(source.DIRECT_FLAGS+".json"):
                    return dict(records,**{name:changed})
                return records
            with patch.object(source,"_rows",side_effect=rows),TestCase().assertRaises(ValueError):
                source.restore(item,meta)
        for key in ("printed","source_evidence_sha","raw"):
            bad=deepcopy(proof);bad["occurrences"][0][key]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)


def test_cormyrian_challenge_marker_does_not_infer_random_enchantments():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source
    roster=json.loads(Path(planner_items.RAW_PATH).read_bytes())
    label="See: Eveningstar Challenge Pack"
    for i,name,rev in ((1078,"Cormyrian Breastplate",744767),(1079,"Cormyrian Breeches",744768),(1080,"Cormyrian Chainmail Shirt",744769),(1081,"Cormyrian Docent",744770),(1082,"Cormyrian Full Plate",744771),(1088,"Cormyrian Leather Armor",744777),(1089,"Cormyrian Light Plate",744778),(1095,"Cormyrian Robes",744784),(1096,"Cormyrian Scalemail",744785)):
        item,meta=roster[i],HM.load()["records"][name]
        proof=source._rows(source.RECEIPTS)[name]
        observed=source._rows(source.SHARD/(source.DIRECT_FLAGS+".json"))[name]
        fields=observed["direct_fields"]
        assert item["affixes"]==[] and meta["revid"]==rev==proof["revision"]
        assert fields["printed_ml"]=="16" and fields["notes"][0]=="Minimum Levels available are 16, 20 and 24."
        assert fields["typed_receipt"]==dict(affixes=[],revid=rev)
        grant=dict(name=label,type="Bool",value=1)
        assert source.restore(item,meta)["affixes"]==[grant]
        old_rows=source._rows
        for key in ("notes","marker_link","printed_ml","binding","identity_row","typed_receipt","owner_tokens"):
            changed=deepcopy(observed);changed["direct_fields"][key]="changed"
            def rows(path):
                records=old_rows(path)
                if path==source.SHARD/(source.DIRECT_FLAGS+".json"):
                    return dict(records,**{name:changed})
                return records
            with patch.object(source,"_rows",side_effect=rows),TestCase().assertRaises(ValueError):
                source.restore(item,meta)
        for key in ("printed","source_evidence_sha","raw"):
            bad=deepcopy(proof);bad["occurrences"][0][key]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)

def test_legendary_wolf_whistle_no_effect_marker_is_separate():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source
    name="Legendary Wolf Whistle"
    item=json.loads(Path(planner_items.RAW_PATH).read_bytes())[5433];meta=HM.load()["records"][name]
    proof=source._rows(source.RECEIPTS)[name]; observed=source._rows(source.SHARD/(source.DIRECT_FLAGS+".json"))[name]
    assert item["affixes"]==[]
    assert source.restore(item,meta)["affixes"]==[dict(name="Summon Legendary Werewolf clicky",type="Bool",value=1),dict(name="Summon Legendary Werewolf",type="Bool",value=1)]
    assert "On its own, this enchantment has no effect." in observed["tooltips"]["5"]
    original=source._rows
    for key in ("lines","tooltips","direct_fields","positions"):
        altered=deepcopy(observed);altered[key]="changed"
        def rows(path):
            data=original(path)
            return dict(data,**{name:altered}) if path==source.SHARD/(source.DIRECT_FLAGS+".json") else data
        with patch.object(source,"_rows",side_effect=rows),TestCase().assertRaises(ValueError):
            source.restore(item,meta)
    for key in ("raw","position","printed","tooltip"):
        changed=deepcopy(proof);changed["occurrences"][1][key]="changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item,literal_wiki_source=source.digest(changed)),meta,changed)


def test_exact_liturgist_keeps_enhanced_bloodrage_and_blood_rage_separate():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source
    name = "Legendary Dagger of the Liturgist"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[3944]
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    observed = source._rows(source.SHARD/(source.DIRECT_FLAGS+".json"))[name]
    assert item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [
        dict(name="Bloodrage", type="Bool", value=1),
        dict(name="Blood Rage", type="Bool", value=1)]
    assert observed["positions"] == [[2, 0], [3, 1]]
    for field in ("printed", "tooltip", "category", "raw", "position"):
        bad = deepcopy(proof)
        bad["occurrences"][0][field] = "changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    bad = deepcopy(proof)
    bad["occurrences"].pop()
    with TestCase().assertRaises(ValueError):
        source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    original = source._rows
    for key in ("positions", "category", "tooltips", "lines"):
        altered = deepcopy(observed)
        altered[key] = "changed"
        def rows(path):
            data = original(path)
            return dict(data, **{name: altered}) if path == source.SHARD/(source.DIRECT_FLAGS+".json") else data
        with patch.object(source, "_rows", side_effect=rows), TestCase().assertRaises((ValueError, TypeError, AttributeError)):
            source.restore(item, meta)

def test_exact_cold_of_night_spell_level_ceiling():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    name="Legendary The Cold of Night"
    item=json.loads(Path(planner_items.RAW_PATH).read_bytes())[5293]
    meta=HM.load()["records"][name]
    proof=source._rows(source.RECEIPTS)[name]
    assert item["affixes"]==[]
    assert source.restore(item,meta)["affixes"]==[dict(name="Improved Cold Augmentation",value="9")]
    assert "by three." in proof["occurrences"][0]["tooltip"]
    for k in ("printed","position","raw","tooltip","rank_categories"):
        bad=deepcopy(proof);bad["occurrences"][0][k]="changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item,literal_wiki_source=source.digest(bad)),meta,bad)


def test_exact_lesser_divine_augmentation_ceiling_and_ring_hold():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    raw=json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata=HM.load()["records"]
    grant=dict(name="Lesser Divine Augmentation",value="9")
    for index,n,pos in [(1051,"Conduit of the Soul",0),(3283,"Ik'thanor's Signet Ring",1)]:
        item=raw[index]
        proof=source._rows(source.RECEIPTS)[n]
        restored=source.restore(item,metadata[n])["affixes"]
        assert restored[pos]==grant
        assert restored[:pos]+restored[pos+1:]==item["affixes"]
        assert "by one." in proof["occurrences"][0]["tooltip"]
        fields=["printed","position","raw","tooltip","rank_categories"]
        if pos==1:
            assert item["affixes"]==[dict(name="Lesser Arcane Augmentation",type="Untyped",value="9")]
            assert "will disable this item's Arcane Augmentation" in proof["occurrences"][0]["printed_tips"]
            fields+=["printed_tips","arcane_category","arcane_tooltip"]
        for key in fields:
            bad=deepcopy(proof);bad["occurrences"][0][key]="changed"
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),metadata[n],bad)


def test_exact_guardians_girdle_lightning_guard():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    name="Guardian's Girdle (level 26)"
    item=json.loads(Path(planner_items.RAW_PATH).read_bytes())[3103]
    metadata=HM.load()["records"][name]
    proof=source._rows(source.RECEIPTS)[name]
    assert item["affixes"]==[]
    assert source.restore(item,metadata)["affixes"]==[dict(name="Lightning Guard",value="7")]
    assert "When Hit in Melee: Deals 7 to 28 Electric damage to your attacker." in proof["occurrences"][0]["tooltip"]
    for key in ("printed","position","raw","tooltip","rank_categories","adjacent_hp_tooltip"):
        bad=deepcopy(proof);bad["occurrences"][0][key]="changed"
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item,literal_wiki_source=source.digest(bad)),metadata,bad)


def test_exact_packrat_capacity_only_not_general_strength():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw_items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for i, name, amount in (
        (6136, "Packrat's Rat Pack", "5"),
        (4808, "Legendary Packrat's Rat Pack", "15"),
    ):
        item = raw_items[i]
        assert item["name"] == name and item["affixes"] == []
        proof = source._rows(source.RECEIPTS)[name]
        row = source._rows(source.SHARD / (source.DIRECT_PASSIVE + ".json"))[name]
        assert row["positions"] == [[4, 0]]
        assert row["categories"] == {"4": f"Carrying Capacity +{amount} items"}
        assert source.restore(item, metadata[name])["affixes"] == [
            dict(name="Carrying Capacity", type="Enhancement", value=amount)]
        for field, change in (
            ("tooltip", f"Grants +{amount} Enhancement to Strength."),
            ("rank_category", "Strength items"),
            ("position", 3), ("raw", 1),
            ("source_evidence_sha", "not the exact item source"),
        ):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = change
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), metadata[name], bad)


def test_exact_buckle_and_seal_fixed_effects_preserve_separate_owners():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw_items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for i, name, label, amount in (
        (4794, "Legendary Official Kobold Union Buckle", "Carrying Capacity", "15"),
        (6810, "Seal of House Avithoul", "Improved Deception", "5"),
    ):
        item = raw_items[i]
        assert item["name"] == name and item["affixes"] == []
        proof = source._rows(source.RECEIPTS)[name]
        result = source.restore(item, metadata[name])
        assert result["affixes"] == [dict(name=label, type="Enhancement", value=amount)]
        assert {k:v for k,v in result.items() if k != "affixes"} == {
            k:v for k,v in item.items() if k not in ("literal_wiki_source","affixes")}
        for field, change in (
            ("tooltip", "Unconditional general Strength or damage."),
            ("rank_category", "Changed items"), ("position", 2), ("raw", 1),
            ("source_evidence_sha", "not the exact item source"),
        ):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = change
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),metadata[name],bad)


def test_exact_daggertooth_armor_mastery_excludes_tower_shields():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    items = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    for i, name, amount in (
        (1227, "Daggertooth's Belt (level 12)", "2"),
        (1228, "Daggertooth's Belt (level 13)", "2"),
        (1229, "Daggertooth's Belt (level 14)", "2"),
        (1230, "Daggertooth's Belt (level 23)", "3"),
        (1231, "Daggertooth's Belt (level 24)", "3"),
        (1232, "Daggertooth's Belt (level 25)", "4"),
    ):
        item = items[i]
        proof = source._rows(source.RECEIPTS)[name]
        expected = [dict(name="Armor Mastery", type="Enhancement", value=amount)]
        if i == 1227:
            expected.append(dict(name="Constitution", type="Enhancement", value="4"))
        assert source.restore(item, metadata[name])["affixes"] == expected
        for key, value in (
            ("tooltip", f"+{amount} Enhancement to all armor and tower shields."),
            ("rank_category", "Strength items"),
            ("position", 1), ("raw", 1),
            ("source_evidence_sha", "not the exact item source"),
        ):
            bad = deepcopy(proof)
            bad["occurrences"][0][key] = value
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),metadata[name],bad)
        if i == 1227:
            bad = deepcopy(proof)
            bad["occurrences"].pop()
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item,literal_wiki_source=source.digest(bad)),metadata[name],bad)


def test_exact_iron_wolf_diversion():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    name = "Iron Cloak of the Wolf"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[3346]
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert proof["revision"] == meta["revid"] == 631587
    seeker = dict(name="Seeker", type="Exceptional", value="3")
    assert item["affixes"] == []
    assert source.restore(item, meta)["affixes"] == [seeker, dict(name="Diversion 20% (Insight)", type="Bool", value=1)]
    for key, value in (("tooltip", "all threat"), ("source_evidence_sha", "changed"), ("raw", 0), ("position", 2)):
        bad = deepcopy(proof)
        bad["occurrences"][0][key] = value
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    bad = dict(item, occurrence_source="changed")
    with TestCase().assertRaisesRegex(ValueError, "changed exact Iron Wolf Diversion"):
        source.restore(bad, meta)


def test_exact_legendary_madness_direct_enhancement():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    from src import value_corrections
    name = "Legendary Madness of the Demon Lords"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[4700]
    meta = HM.load()["records"][name]
    row = effects.armor_effect_hosts()[name]
    assert item["affixes"] == []
    assert effects.restore(item, row, meta) == [
        dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+16"),
        dict(name="Wild Frenzy", value="122"),
        dict(name="Unbalancing", type="Bool", value=1)]
    source = next(HM.resolve_structure([item]))
    from src import harvest_affixes
    typed = harvest_affixes.load()
    historical = deepcopy(typed["records"][name])
    unresolved_source = deepcopy(source)
    [source], stats = harvest_affixes.apply([source], typed)
    assert typed["records"][name] == historical
    assert stats["replaced"] == 0 and stats["unchanged"] == 2
    assert source["affixes"][0]["value"] == "+16"
    bad_typed = {"records": {name: dict(historical, revid=743644)}}
    with TestCase().assertRaisesRegex(ValueError, "changed historical or direct enhancement overlay"):
        harvest_affixes.apply([unresolved_source], bad_typed)
    value_corrections.correct_legendary_madness([source])
    assert source["affixes"][0] == dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="16")
    for key, value in (("revision", 730992), ("tooltip", "+16 damage only"),
                       ("printed_damage", "+5"), ("position", 1), ("printed", "+5 Enhancement Bonus")):
        changed = deepcopy(row)
        changed["enhancement_source"][key] = value
        with TestCase().assertRaisesRegex(ValueError, "changed direct enhancement source"):
            effects.restore(dict(item, armor_effect_source=effects.signature(changed, [], None)), changed, meta)
    bad = dict(source, affixes=[dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+5")])
    with TestCase().assertRaisesRegex(ValueError, "recheck enhancement"):
        value_corrections.correct_legendary_madness([bad])


def test_exact_legendary_null_blade_direct_enhancement():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_armor_effects as effects, value_corrections, harvest_affixes
    name = "Legendary Null Blade"
    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[4791]
    meta = HM.load()["records"][name]
    row = effects.armor_effect_hosts()[name]
    assert item["affixes"] == []
    expected = [
        dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="+16"),
        dict(name="Unholy", type="Bool", value=1),
        dict(name="Murderous Edge", type="Bool", value=1),
        dict(name="Lawful Outsider Bane", type="Bool", value=1),
        dict(name="Taint of Evil", type="Bool", value=1),
    ]
    assert effects.restore(item, row, meta) == expected
    source = next(HM.resolve_structure([item]))
    typed = harvest_affixes.load()
    historical = deepcopy(typed["records"][name])
    unresolved = deepcopy(source)
    [source], stats = harvest_affixes.apply([source], typed)
    assert typed["records"][name] == historical
    assert stats["replaced"] == 0 and stats["unchanged"] == 4
    assert source["affixes"][0]["value"] == "+16"
    with TestCase().assertRaisesRegex(ValueError, "changed historical or direct enhancement overlay"):
        harvest_affixes.apply([unresolved], {"records": {name: dict(historical, revid=743666)}})
    value_corrections.correct_legendary_null_blade([source])
    assert source["affixes"][0] == dict(name="Enhancement Bonus (Weapon)", type="Enhancement", value="16")
    for key, value in (("revision", 739958), ("tooltip", "+16 damage only"),
                       ("printed_damage", "+5"), ("position", 1), ("printed", "+5 Enhancement Bonus")):
        changed = deepcopy(row)
        changed["enhancement_source"][key] = value
        with TestCase().assertRaisesRegex(ValueError, "changed direct enhancement source"):
            effects.restore(dict(item, armor_effect_source=effects.signature(changed, [], None)), changed, meta)


def test_exact_null_offhand_metamagic_and_palisade_absorption():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_armor_effects as effects, wiki_affix_carriers as carriers
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]
    for index, name, key, changes, expected in (
        (6074, "Null, the Darkness Without", "metamagic_source",
         (("hand", "Main hand:"), ("discount_sp", 3), ("stated_bonus_type", "Enhancement"),
          ("tooltip", "All spells cost less."), ("position", 6)),
         dict(name="Efficient Metamagic - Empower Healing", type="Enhancement", value="2")),
        (6153, "Palisade, the Ward of Karliath", "absorption_source",
         (("activation", "click"), ("charges", 20), ("recharge_per_day", 5),
          ("tooltip", "Absorbs all spells."), ("position", 2)),
         dict(name="Curse Absorption", type="Bool", value=1)),
    ):
        item = raw[index]
        row = effects.armor_effect_hosts()[name]
        assert item["name"] == name and item["affixes"] == []
        got = next(HM.resolve_structure([item]))["affixes"]
        assert got.count(expected) == 1
        assert got[7 if index == 6074 else 2] == expected
        for field, value in changes:
            bad = deepcopy(row)
            bad[key][field] = value
            candidate = dict(item, armor_effect_source=effects.signature(bad, [], item.get("affix_carrier_source")))
            with TestCase().assertRaisesRegex(ValueError, "changed exact"):
                effects.restore(candidate, bad, meta[name])
    item = raw[6153]
    resolved = next(HM.resolve_structure([item]))
    resolved["slot"] = "Off Hand"
    effects.correct_palisade_absorption([resolved], effects.armor_effect_hosts())
    assert resolved["affixes"][-1] == dict(name="Curse Absorption", type="Bool", value=1)


def test_direct_shield_absorption_and_legendary_cloak_and_bead_receipts():
    from unittest import TestCase
    from src import wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    records = effects.armor_effect_hosts()
    meta = HM.load()["records"]

    def rejects(item, row, **changes):
        changed = dict(row, **changes)
        signed = effects.signature(changed, item["affixes"], item.get("affix_carrier_source"))
        with TestCase().assertRaises(ValueError):
            effects.restore(dict(item, armor_effect_source=signed), changed, meta[item["name"]])

    for index, name, revision, label in (
        (380, "Battered Phiarlan Shield (angular)", 677539, "Absorb Enchantment Spells"),
        (381, "Battered Phiarlan Shield (round)", 677528, "Absorb Enchantment Spells"),
        (6923, "Shield of Reflecting", 634637, "Absorb Petrification"),
        (5038, "Legendary Shield of Reflecting", 632848, "Absorb Petrification"),
    ):
        item, row = raw[index], records[name]
        assert item["name"] == name and item["affixes"] == []
        assert row["revision"] == revision
        receipt = row["absorb_receipt"]
        assert receipt["position"] == 3 and receipt["activation"] is None
        assert receipt["charges"] == receipt["recharge_per_day"] == 5
        restored, = HM.resolve_structure([item])
        # These compatibility labels are normalized before the catalog is written.
        assert restored["affixes"][-1] == dict(name=label + " clicky", type="Bool", value=1)
        for key, value in (("activation", "clicky"), ("charges", 6), ("recharge_per_day", 4), ("position", 2)):
            rejects(item, row, absorb_receipt=dict(receipt, **{key: value}))
        if index == 5038:
            assert restored["affixes"] == [
                dict(name="Enhancement Bonus (Armor)", type="Enhancement", value="+15"),
                dict(name="Parrying", type="Insight", value="6"),
                dict(name="Physical Sheltering", type="Insight", value="17"),
                dict(name="Absorb Petrification clicky", type="Bool", value=1),
            ]
            rejects(item, row, url="/page/Item:Shield_of_Reflecting")
            rejects(item, row, revision=634637)
            rejects(item, row, rule_revision_url="wrong rule")
            rejects(item, row, positions=[[3, 1]])
            rejects(dict(item, affix_carrier_source=raw[6923]["affix_carrier_source"]), row)
            for key in ("printed", "tooltip", "scope"):
                rejects(item, row, absorb_receipt=dict(receipt, **{key: receipt[key] + " "}))
            with TestCase().assertRaises(ValueError):
                list(HM.resolve_structure([dict(item, armor_effect_source="altered")]))
        else:
            rejects(item, row, url="/page/Item:Legendary_Shield_of_Reflecting")
        rejects(item, row, source_revision_url="wrong revision")
        rejects(item, row, positions=[])
        rejects(dict(item, affixes=restored["affixes"][-1:]), row)

    for index, level, revision, amount in ((3852, 32, 738692, 14), (3853, 36, 738693, 15)):
        item = raw[index]
        name = f"Legendary Cloak of Night (level {level})"
        row = records[name]
        assert item["name"] == name and row["revision"] == revision
        assert item["affixes"] == []
        dr = dict(name="DR", type="Good", value="15")
        assert effects.restore(item, row, meta[name]) == [
            dict(name="Dodge", type="Enhancement", value=str(amount)), dr]
        receipt = row["dr_receipt"]
        current = 745757 if level == 32 else 745758
        assert receipt["revision"] == current
        assert receipt["source_revision_url"] == f"https://ddowiki.com/index.php?title=Item:Legendary_Cloak_of_Night_(level_{level})&oldid={current}"
        assert receipt["labels"] == ["Invisibility Guard", "Enhanced Ghostly", "Deathblock",
                                     "Nightmare Guard", f"Dodge +{amount}%", "DR 15/Good"]
        assert receipt["tooltip"] == "Damage Reduction 15/Good: Reduces  physical damage by 15, except from Good attacks."
        assert receipt["dodge_tooltip"] == f" Dodge +{amount}%: +{amount}% Enhancement bonus to Dodge."
        assert row["positions"] == [[4, 0], [5, 1]]
        # Replay the previous signed Dodge receipt with its original residual.
        previous = dict(row, positions=[[4, 0]])
        del previous["dr_receipt"]
        assert effects.signature(previous, [dr], None) == (
            "d51aba5136172fc5f4754ebbfd895fea8fef398e01b5f83577a56b4b3ae1f072" if level == 32 else
            "379334cd159d1e49905f63b9ea152802514b7213509364faa7bf44ef80c17aa8")
        rejects(item, row, positions=[[4, 0], [3, 1]])
        rejects(item, row, positions=[[4, 0], [5, 0]])
        rejects(item, row, identity_revision=revision)
        rejects(item, row, revision=current)
        rejects(item, row, grant=dict(row["grant"], percent=amount + 1))
        rejects(item, row, grant=dict(row["grant"], bonus_type="Insight"))
        rejects(dict(item, affixes=[dr]), row)
        rejects(item, row, dr_receipt=records[raw[3853 if index == 3852 else 3852]["name"]]["dr_receipt"])
        for key, value in (("revision", revision), ("source_revision_url", row["source_revision_url"]),
                           ("labels", list(reversed(receipt["labels"]))),
                           ("labels", receipt["labels"][:-1] + ["DR 15/Evil"]),
                           ("tooltip", receipt["tooltip"].replace("  ", " ")),
                           ("tooltip", receipt["tooltip"].replace("Good", "Lawful")),
                           ("dodge_tooltip", receipt["dodge_tooltip"].strip())):
            rejects(item, row, dr_receipt=dict(receipt, **{key: value}))

    item, row = raw[3296], records["Incandescent Band"]
    assert item["name"] == "Incandescent Band" and row["revision"] == 729286
    assert item["affixes"] == [dict(name="Deathblock", type="Bool", value=1)]
    assert effects.restore(item, row, meta[item["name"]]) == [
        *item["affixes"], dict(name="Wisdom", type="Enhancement", value="6")]
    rejects(item, row, redirect_url=row["source_revision_url"])
    rejects(item, row, source_item="Incandescent Band")
    rejects(item, row, grant=dict(row["grant"], raw_position=0))
    rejects(item, row, grant=dict(row["grant"], value=7))
    rejects(dict(item, affixes=[]), row)


def test_cloak_of_night_dusk_uses_only_the_individual_typed_presence():
    from unittest import TestCase
    from unittest.mock import patch
    from src import vocabulary, wiki_armor_effects as effects
    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    guard = dict(name="Invisibility Guard", type="Bool", value=1)
    dusk = dict(name="Dusk", type="Bool", value=1)
    for index, level, revision in ((948, 12, 722705), (951, 8, 722704)):
        name = f"Cloak of Night (level {level})"
        item = raw[index]
        assert item["name"] == name and item["affixes"] == [guard]
        row, meta = effects.armor_effect_hosts()[name], metadata[name]
        assert row["revision"] == meta["revid"] == revision
        assert row["ml"] == level and row["typed_index"] == 0 and row["raw_index"] == 1
        assert effects.restore(item, row, meta) == [guard, dusk]
        assert list(vocabulary.iter_affixes(item)) == [guard, dusk]
        host, = HM.resolve_structure([item])
        assert host["affixes"] == [guard, dusk]
        for changed in (dict(row, typed_index=1), dict(row, raw_index=0),
                        dict(row, source_revision_url="wrong"), dict(row, prefix=["Dusk"]),
                        dict(row, url="/page/Item:Cloak_of_Night_(level_16)")):
            signed = effects.signature(changed, [guard], None)
            with TestCase().assertRaises(ValueError):
                effects.restore(dict(item, armor_effect_source=signed), changed, meta)
        for tail in ([], [guard, dusk], [dusk]):
            signed = effects.signature(row, tail, None)
            with TestCase().assertRaises(ValueError):
                effects.restore(dict(item, affixes=tail, armor_effect_source=signed), row, meta)
        receipt = {"affixes": [["Dusk", "Bool", 1]], "revid": revision}
        for changed in (None, dict(receipt, revid=revision + 1), dict(receipt, unread=["Concealment"]),
                        dict(receipt, affixes=[["Dusk", "Bool", True]]),
                        dict(receipt, affixes=[["Dusk", "Bool", 10]]),
                        dict(receipt, affixes=[["Ghostly", "Bool", 1]]),
                        dict(receipt, affixes=receipt["affixes"] * 2)):
            with patch.object(effects, "_records", return_value={name: changed}), TestCase().assertRaises(ValueError):
                effects.restore(item, row, meta)


def test_turmoil_ml25_restores_two_typed_resistances_before_independent_accuracy():
    from copy import deepcopy
    from unittest import TestCase
    from unittest.mock import patch
    from src import wiki_literal_grants as source
    from src.vocabulary import _item_affixes

    item = json.loads(Path(planner_items.RAW_PATH).read_bytes())[7791]
    name = "The Turmoil Within (level 25)"
    assert item["name"] == name and item["affixes"] == []
    meta = HM.load()["records"][name]
    proof = source._rows(source.RECEIPTS)[name]
    assert proof["revision"] == meta["revid"] == 699746
    assert [(o["position"], o["raw"]) for o in proof["occurrences"]] == [(3, 0), (4, 1)]
    grants = [dict(name="Acid Resistance", type=t, value=v) for t, v in (("Competence", "5"), ("Insight", "10"))]
    original = dict(item, affixes=grants)
    del original["literal_wiki_source"]
    assert source.restore(item, meta) == original
    assert _item_affixes(item) == [dict(name="Accuracy", type="Competence", value="4"), *grants]
    for idx, expected in enumerate(grants):
        for key, value in (("position", 4 - idx), ("raw", 1 - idx), ("printed", "Acid Resistance"),
                           ("tooltip", proof["occurrences"][idx]["tooltip"].replace(expected["type"], "Inherent"))):
            bad = deepcopy(proof)
            bad["occurrences"][idx][key] = value
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    for bad in (dict(proof, revision=699744), dict(proof, occurrences=proof["occurrences"][:1]),
                dict(proof, url="/page/Item:The_Turmoil_Within_(level_24)")):
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
    with TestCase().assertRaises(ValueError):
        source.restore(dict(item, affixes=grants), meta)
    rows = source._rows
    for table, key, value in (
        ("wiki_item_affixes", "revid", 699744),
        ("wiki_item_affixes", "affixes", [["Acid Resistance", "Competence", 5]]),
        ("wiki_item_affixes", "affixes", [["Acid Resistance", "Insight", 5], ["Acid Resistance", "Competence", 10]]),
        ("wiki_item_affixes", "affixes", [["Acid Resistance", "Competence", 5], ["Acid Resistance", "Insight", 11]]),
        ("direct_item_passive_values", "bonus_links", ["/page/Insight_bonus", "/page/Competence_bonus"]),
        ("direct_item_passive_values", "positions", [[3, 1], [4, 0]]),
        ("direct_item_passive_values", "resistance_link", "/page/Cold_Resistance"),
    ):
        def changed(path):
            data = rows(path)
            return {name: dict(data[name], **{key: value})} if path.stem == table else data
        with patch.object(source, "_rows", changed), TestCase().assertRaises(ValueError):
            source.restore(item, meta, proof)


def test_recertified_flame_blade_and_protector_preserve_prior_receipts():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source, wiki_affix_carriers as carriers

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    for index, name, revision, old, position, grant in (
        (2606, "Flame Blade (level 10)", 742747, 707103, 4, dict(name="Incineration", type="Bool", value=1)),
        (6353, "Protector's Gloves", 741886, 634057, 1, dict(name="DR", type="-", value="1")),
    ):
        item, meta = raw[index], HM.load()["records"][name]
        assert item["name"] == name and item["affixes"] == []
        proof = source._rows(source.RECEIPTS)[name]
        occurrence, = proof["occurrences"]
        direct = source._rows(source.SHARD / (occurrence["table"] + ".json"))[name]
        assert occurrence["position"] == position and occurrence["raw"] == 0
        assert meta["revid"] == proof["revision"] == direct["revision"] == revision
        assert direct["prior_metadata"]["revid"] == direct["prior_typed_affix_receipt"]["revid"] == old
        assert direct["prior_passive_receipt"]["item_revision"] == old
        assert direct["prior_passive_receipt"]["lines"] == direct["lines"][:position]
        restored = source.restore(item, meta)
        assert restored["affixes"] == [grant]
        rev, ordered = carriers.carrier_affixes(restored)
        assert rev == revision and ordered[position] == grant and ordered.count(grant) == 1
        for field in ("tooltip", "position", "raw", "table", "kind", "printed", "direct_digest"):
            bad = deepcopy(proof)
            bad["occurrences"][0][field] = "changed"
            with TestCase().assertRaises((ValueError, KeyError)):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        for bad_meta in (dict(meta, revid=old), dict(meta, ml=9), dict(meta, quests=["other"])):
            with TestCase().assertRaises(ValueError):
                source.restore(item, bad_meta)
        for field in ("lines", "tooltips", "printed_adjacent_tooltips", "rank_categories",
                      "prior_typed_affix_receipt", "prior_passive_receipt", "printed_binding",
                      "prior_affix_carrier", "current_affix_carrier", "revision"):
            bad = dict(direct, **{field: "changed"})
            with TestCase().assertRaises(ValueError):
                source._check_recertification(item, meta, proof, bad)


def test_tendon_duration_receipts_bind_seconds_and_exclude_percent_and_bugged_hosts():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    metadata = HM.load()["records"]
    records = source._rows(source.RECEIPTS)
    cases = (
        (5402, "Legendary Wallwatch Circlet", 633161, 0, 10),
        (986, "Cloak of the Forest's Arrow", 685089, 2, 6),
        (987, "Cloak of the Forest's Blade", 685090, 2, 6),
        (3863, "Legendary Cloak of the Forest's Arrow", 685293, 2, 12),
        (3864, "Legendary Cloak of the Forest's Blade", 685294, 2, 12),
        (5554, "Ludendorf Class Ring", 658183, 1, 4),
        (4695, "Legendary Ludendorf Class Ring", 659071, 1, 12),
        (5742, "Memories of the Mighty", 633483, 2, 3),
        (2127, "Epic Memories of the Mighty", 630235, 2, 9),
        (561, "Bottle o' Rum", 671138, 3, 4),
        (3665, "Legendary Bottle o' Rum", 671232, 3, 11),
    )
    for index, name, rev, pos, seconds in cases:
        item, meta = raw[index], metadata[name]
        assert item["name"] == name and item["affixes"] == []
        proof = records[name]
        receipt = proof["tendon_duration"]
        assert proof["revision"] == meta["revid"] == rev
        assert (receipt["raw"], receipt["printed_index"], receipt["printed"]) == (0, pos, f"Tendon Slice +{seconds}")
        assert (receipt["chance_percent"], receipt["slow_percent"], receipt["duration_seconds"]) == (6, 50, seconds)
        assert receipt["stated_bonus_type"] is None and receipt["tips"] == ""
        expected = [dict(name="Tendon Slice", type="Untyped", value=str(seconds))]
        assert source.resolve_raw(item)["affixes"] == expected
        for key, value in (("printed", "Tendon Slice 6%"), ("printed_index", pos + 1), ("raw", 1),
                           ("duration_seconds", seconds + 1), ("chance_percent", 12), ("slow_percent", 30),
                           ("trigger", "on critical"), ("tips", "does not proc"), ("stated_bonus_type", "Untyped"),
                           ("stacking", "stacks"), ("template_revision", 673271), ("neighbors", []),
                           ("typed_sha256", "changed"), ("carrier", "changed"), ("receipt", "changed")):
            bad = deepcopy(proof)
            bad["tendon_duration"][key] = value
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta, bad)
        for bad_meta in (dict(meta, revid=rev + 1), dict(meta, ml=1), dict(meta, quests=[])):
            with TestCase().assertRaises(ValueError):
                source.restore(item, bad_meta)
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affixes=expected), meta)
    assert {k for k, p in records.items() if "tendon_duration" in p} == {c[1] for c in cases}
    for index, legacy in ((8104, "6"), (1984, "6"), (6434, "10"), (6932, "6")):
        item = raw[index]
        assert item["affixes"] == [dict(name="Tendon Slice", type="Untyped", value=legacy)]
        with TestCase().assertRaises(ValueError):
            source.restore(dict(item, affixes=[], literal_wiki_source=source.digest(proof)), metadata[item["name"]], proof)


def test_block_rank_receipts_keep_physical_reduction_separate_from_rank():
    from copy import deepcopy
    from unittest import TestCase
    from src import wiki_literal_grants as source
    from src.vocabulary import _item_affixes

    raw = json.loads(Path(planner_items.RAW_PATH).read_bytes())
    meta = HM.load()["records"]
    proofs = source._rows(source.RECEIPTS)
    cases = (
        (3444, "Kobold Admiral's Tiller", 631680, 2, 7, ("Axeblock", "Hammerblock")),
        (3106, "Guardian's Helmet (level 19)", 649921, 1, 5, ("Hammerblock",)),
        (3097, "Guardian's Cloak (level 19)", 649918, 0, 5, ("Axeblock", "Spearblock")),
        (3098, "Guardian's Cloak (level 27)", 649933, 0, 6, ("Axeblock", "Spearblock")),
        (3107, "Guardian's Helmet (level 27)", 649924, 1, 7, ("Hammerblock",)),
        (7150, "Slave Master's Cloak", 634866, 2, 2, ("Spearblock",)),
        (5148, "Legendary Slave Master's Cloak", 632948, 2, 8, ("Spearblock",)),
        (3089, "Guardian Mantle", 631313, 1, 3, ("Spearblock",)),
        (5678, "Mantle of Stria", 633413, 0, 3, ("Axeblock",)),
        (2763, "Furor's Hide", 631018, 0, 2, ("Axeblock",)),
        (6569, "Ring of the Mire", 634298, 0, 3, ("Spearblock",)),
        (2204, "Epic Ring of the Mire", 630337, 0, 10, ("Spearblock",)),
        (619, "Bramble-Casters", 628747, 2, 5, ("Spearblock",)),
        (1856, "Epic Bramble-Casters", 629870, 2, 5, ("Spearblock",)),
        (3689, "Legendary Bramble-Casters", 631883, 2, 5, ("Spearblock",)),
        (7060, "Silken Mail", 708318, 4, 5, ("Axeblock",)),
        (8152, "Widow Weave Cloak", 635811, 0, 3, ("Spearblock",)),
        (7658, "The Falling Darkness", 635339, 3, 7, ("Spearblock",)),
        (7361, "Stonedust Chain", 745338, 1, 2, ("Axeblock",)),
        (7363, "Stonedust Leather", 745339, 1, 2, ("Axeblock",)),
        (7268, "Spider Silk Robe", 745333, 1, 2, ("Axeblock",)),
        (2275, "Epic Silken Mail", 744942, 4, 10, ("Axeblock",)),
        (5128, "Legendary Silken Mail", 745120, 4, 10, ("Axeblock",)),
        (3445, "Kobold Admiral's Uniform", 745048, 1, 3, ("Axeblock", "Spearblock")),
        (2511, "Fencer's Garb", 744955, 1, 3, ("Spearblock",)),
        (274, "Axe Bane", 741878, 0, 2, ("Axeblock",)),
        (7193, "Spear Bane", 741876, 0, 2, ("Spearblock",)),
        (5547, "Lost Docent of the Mastermind", 745144, 1, 2, ("Axeblock",)),
    )
    scopes = {
        "Axeblock": (617790, "Slashing", ["Bludgeoning", "Piercing"]),
        "Hammerblock": (617788, "Bludgeoning", ["Piercing", "Slashing"]),
        "Spearblock": (617789, "Piercing", ["Slashing", "Bludgeoning"]),
    }
    for i, name, rev, start, rank, stats in cases:
        item = raw[i]
        assert item["name"] == name and item["affixes"] == []
        proof = proofs[name]
        assert proof["revision"] == meta[name]["revid"] == rev
        block = proof["block_ranks"]
        assert block["rule"]["revision"] == 719268
        assert block["rule"]["stacking"] == "highest applicable non-bypassed passive source only"
        previous = {
            7361: 708328, 7363: 708540, 7268: 708634, 2275: 683620, 5128: 632929,
            3445: 708546, 2511: 708552, 274: 628388, 7193: 634916, 5547: 633294,
        }
        if i in previous:
            rec = block["recertification"]
            prior = rec["prior"]
            assert prior["metadata"] == dict(meta[name], revid=previous[i])
            typed = source._rows(source.SHARD / "wiki_item_affixes.json")[name]
            assert prior["typed"] == dict(typed, revid=previous[i])
            assert prior["url_source"] == item["url_source"]
            key = "armor_effect_source" if i == 7268 else "affix_carrier_source"
            assert len(rec["ordered_text"]) == len(rec["printed_order"])
            for field in block["fields"]:
                index = field["printed_index"]
                assert rec["printed_order"][index] == field["printed"]
                assert rec["ordered_text"][index] == field["tooltip"]
                assert field["printed"] + " items" in rec["categories"]
            if i in (274, 7193):
                assert key not in item and prior["carrier"] is block["carrier"] is None
                assert block["printed_ml"] == "None" and proof["ml"] == 1
                assert block["race"] == "None" and not block["sockets"]
                assert len(rec["printed_order"]) == 1 and not typed["affixes"]
            else:
                assert prior["carrier"] != item[key] == block["carrier"]
                assert rec["armor_check_penalty"] == {7361: "-1", 2275: "0", 3445: "None"}.get(i, "")
                if i == 5547:
                    assert block["race"] == "requires Warforged"
                    assert rec["armor_bonus"] == {"Adamantine Body": 8, "Mithral Body": 4}
                    assert rec["maximum_dexterity"] == rec["arcane_spell_failure"] == ""
                else:
                    assert block["race"] == "excludes Warforged"
            if i in (3445, 2511, 5547):
                assert rec["printed_order"] == [prior["category_first_enhancement"]["line"],
                                                *(f["printed"] for f in block["fields"]), "Blue Augment Slot"]
                assert rec["ordered_text"][-1] == "Blue and/or Colorless"
                assert block["neighbors"] == [[0, *typed["affixes"][0]]]
            if i in (2275, 5128):
                assert rec["printed_order"] == prior["numeric_row"]["lines"]
                assert block["sockets"] == ["Colorless", "Blue"]
                assert rec["ordered_text"][5] == rec["material_tooltip"]
            for k, v in (("categories", []), ("ordered_text", rec["ordered_text"][1:]),
                         ("prior", dict(prior, carrier="changed")), ("armor_bonus", 0)):
                bad = deepcopy(proof)
                bad["block_ranks"]["recertification"][k] = v
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta[name], bad)
        if i == 7658:
            assert block["separate_shield_dr"] == 12
            assert block["sockets"] == ["Yellow or Blue or Red", "Green or Orange or Purple"]
        if i == 8152:
            assert block["sockets"] == ["Yellow"]
        if i == 2763:
            assert block["printed_ml"] == "None" and proof["ml"] == 1
        for key, value in (("printed_ml", "1"), ("sockets", ["wrong socket"]), ("neighbors", ["changed"])):
            bad = deepcopy(proof)
            bad["block_ranks"][key] = value
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta[name], bad)
        expected = [dict(name=s, type="Untyped", value=str(rank)) for s in stats]
        assert source.resolve_raw(item)["affixes"] == expected
        ordered = _item_affixes(item)
        # Spider Silk Robe's printed Armor Bonus is supplied outside raw intake.
        offset = 0 if i == 7268 else start
        assert ordered[offset:offset + len(stats)] == expected
        assert len(block["fields"]) == len(stats)
        for j, stat in enumerate(stats):
            field = block["fields"][j]
            assert (field["raw"], field["printed_index"], field["name"]) == (j, start + j, stat)
            assert (field["rank"], field["physical_dr"], field["stated_bonus_type"]) == (rank, 2 * rank, None)
            assert (field["rule_revision"], field["against"], field["bypassed_by"]) == scopes[stat]
            assert ordered.count(expected[j]) == 1
            if i in (8152, 7658):
                assert field["tooltip"] == (
                    f"{field['printed']}: Passive: Reduces physical damage taken by {2 * rank}, "
                    f"except from Bludgeoning or Slashing weapons. (Damage Reduction: {2 * rank}/Slash, Bludgeon)")
                bad = deepcopy(proof)
                bad["block_ranks"]["fields"][j]["tooltip"] = field["tooltip"].replace("Slashing", "Piercing")
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta[name], bad)
            for key, change in (("rank", 2 * rank), ("physical_dr", rank), ("raw", j + 1),
                                ("printed_index", start + j + 1), ("printed", stat + " IV"),
                                ("against", "all"), ("bypassed_by", []), ("rule_revision", 1),
                                ("stated_bonus_type", "Untyped")):
                bad = deepcopy(proof)
                bad["block_ranks"]["fields"][j][key] = change
                with TestCase().assertRaises(ValueError):
                    source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta[name], bad)
        for key, change in (("stacking", "sum"), ("revision", 1), ("exceptions", [])):
            bad = deepcopy(proof)
            bad["block_ranks"]["rule"][key] = change
            with TestCase().assertRaises(ValueError):
                source.restore(dict(item, literal_wiki_source=source.digest(bad)), meta[name], bad)
        for bad_meta in (dict(meta[name], revid=rev+1), dict(meta[name], ml=1 if meta[name]["ml"] != 1 else 2),
                         dict(meta[name], quests=[] if meta[name]["quests"] else ["wrong quest"])):
            with TestCase().assertRaises(ValueError):
                source.restore(item, bad_meta)
        for bad in (dict(item, affixes=expected), dict(item, affix_carrier_source="changed"),
                    dict(item, name="Stone Wall")):
            with TestCase().assertRaises(ValueError):
                source.restore(bad, meta[name], proof)
    assert {n for n, p in proofs.items() if "block_ranks" in p} == {c[1] for c in cases}
