from unittest import TestCase

from src.fiddle_artifact import NAME, load_evidence, validate_artifact


def check(*, claim=True, evidence=None, revision=631504, name=NAME):
    meta = dict(ml=29, slot="Offhand", type="Orbs", revid=revision)
    item = dict(meta, name=name, url="/page/Item:Hyrsam%27s_Fiddle")
    validate_artifact(item, meta, load_evidence() if evidence is None else evidence, claim)


def test_positive():
    check()


def test_orb_alone_supports_neither_claim():
    evidence = dict(load_evidence(), rows=[])
    for claim in (False, True):
        with TestCase().assertRaises(ValueError):
            check(claim=claim, evidence=evidence)


def test_negative_claim_conflicts_with_marker():
    with TestCase().assertRaises(ValueError):
        check(claim=False)


def test_changed_revision():
    with TestCase().assertRaises(ValueError):
        check(revision=631505)


def test_unpinned_source():
    with TestCase().assertRaises(ValueError):
        check(evidence=dict(load_evidence(), source="https://ddowiki.com/page/Named_item_sets"))


def test_different_identity():
    with TestCase().assertRaises(ValueError):
        check(name="Another Orb")


def test_conflicting_or_ambiguous_second_row():
    for label in ("Raid", "Raid not MA", "Raid MA?"):
        evidence = load_evidence()
        row = evidence["rows"][1]
        row[1] = row[1].replace(NAME + " Raid MA", NAME + " " + label)
        with TestCase().assertRaises(ValueError):
            check(evidence=evidence)


def export_fixture():
    from urllib.parse import quote
    from src.fiddle_artifact import AUDITED
    items, records = [], {}
    for name, (revision, slot, kind, _) in AUDITED.items():
        records[name] = dict(revid=revision, ml=29, slot=slot, type=kind)
        items.append(dict(source_item=name, variant_id=name, ml=29, type=kind,
                          slot="Off Hand" if slot == "Offhand" else slot,
                          wiki_url="https://ddowiki.com/page/Item:" + quote(name.replace(" ", "_")),
                          artifact=True))
    from src.fiddle_artifact import SYNE
    records[SYNE] = dict(ml=33, slot="Goggles", type="Eye items", revid=691393)
    items.append(dict(source_item=SYNE, variant_id=SYNE, artifact=True, ml=33,
                      slot="Goggles", type="Eye items",
                      wiki_url="https://ddowiki.com/page/Item:Syne,_the_Way_of_the_Melody"))
    return items, records, load_evidence()


def test_unmarked_orbs_and_legacy_flags_have_unknown_evidence_status():
    from src.fiddle_artifact import check_exported_claims
    items, records, evidence = export_fixture()
    items.extend(dict(source_item=f"other {flag}", type="Orbs", artifact=flag)
                 for flag in (True, False, None))
    assert check_exported_claims(items, records, evidence) == {
        "positive": 6, "negative": 0, "unknown_to_this_audit": 3}


def test_positive_marker_requires_exact_export_and_item_identity():
    from src.fiddle_artifact import check_exported_claims
    for field, wrong in (("artifact", False), ("artifact", 1), ("ml", 30), ("type", "Orbs"),
                         ("slot", "Off Hand"), ("wiki_url", ""), ("variant_id", "Other")):
        items, records, evidence = export_fixture()
        items[1][field] = wrong
        with TestCase().assertRaises(ValueError):
            check_exported_claims(items, records, evidence)
    for field in ("slot", "type", "ml", "revid"):
        items, records, evidence = export_fixture()
        records["Magmatic Grasp"][field] = None
        with TestCase().assertRaises(ValueError):
            check_exported_claims(items, records, evidence)


def test_table_marker_scope_conflicts_and_missing_hosts_fail_closed():
    from src.fiddle_artifact import check_exported_claims
    for replacement in ("", " - Necklace", " MA?", " Not a Minor Artifact"):
        items, records, evidence = export_fixture()
        evidence["rows"][0][1] = evidence["rows"][0][1].replace(
            " MA - Necklace (Spring/Autumn)", replacement)
        with TestCase().assertRaises(ValueError):
            check_exported_claims(items, records, evidence)
    items, records, evidence = export_fixture()
    for malformed in (items[1:], items + items[:1]):
        with TestCase().assertRaises(ValueError):
            check_exported_claims(malformed, records, evidence)
    evidence["rows"][1][1] += "\nRosethorn Necklace - Not a Minor Artifact"
    with TestCase().assertRaises(ValueError):
        check_exported_claims(items, records, evidence)

def test_direct_page_claim_rejects_capacity_alone_wrong_scope_or_drift():
    from src.fiddle_artifact import SYNE, check_exported_claims
    for key, value in (("classification", "5 slots"), ("classification", "Non-Minor Artifact"),
                       ("classification", None), ("scope", "set member"), ("slot", "Orb"),
                       ("ml", 29), ("source", "https://ddowiki.com/page/Item:Syne"),
                       ("name", "Syne")):
        items, records, evidence = export_fixture()
        evidence["item_pages"][0][key] = value
        with TestCase().assertRaises(ValueError):
            check_exported_claims(items, records, evidence)
    items, records, evidence = export_fixture()
    records[SYNE]["revid"] += 1
    with TestCase().assertRaises(ValueError):
        check_exported_claims(items, records, evidence)


def test_artifact_list_requires_exact_links_ml_metadata_revision_and_positive_flag():
    import csv
    import json
    from pathlib import Path
    from src.fiddle_artifact import check_list_members

    root = Path(__file__).resolve().parents[1]
    compendium = root / "data/seed/compendium"
    with (compendium / "minor_artifact_capacity.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    records = json.loads((compendium / "wiki_item_meta.json").read_text())["records"]
    items = json.loads((root / "web/data/items.json").read_text())["items"]
    assert check_list_members(items, records, rows) == 101
    row = rows[0]
    name = "Epic Voice of the Master"
    item = next(i for i in items if i["source_item"] == name)
    for key, bad in (("artifact", False), ("ml", 1), ("wiki_url", None), ("slot", "Ring"),
                     ("variant_id", "unreviewed")):
        with TestCase().assertRaises(ValueError):
            check_list_members([dict(i, **{key: bad}) if i is item else i for i in items], records, rows)
    for changed in (rows[1:], rows + [row], [dict(row, minimum_level="21")] + rows[1:]):
        with TestCase().assertRaises(ValueError):
            check_list_members(items, records, changed)
    with TestCase().assertRaises(ValueError):
        check_list_members(items + [item], records, rows)
    with TestCase().assertRaises(ValueError):
        check_list_members(items, dict(records, **{name: dict(records[name], revid=0)}), rows)
    assert check_list_members(items, records, [dict(r, maximum_filigree_slots="unread") for r in rows]) == 101

    ring = next(i for i in items if i.get("variant_id") == "Dinosaur Bone Ring")
    for key, wrong in (("source", "item"), ("slot", "Belt"), ("minimum_level", 30),
                       ("artifact", False), ("wiki_url", item["wiki_url"]), ("source_item", "Other")):
        with TestCase().assertRaises(ValueError):
            check_list_members([dict(i, **{key: wrong}) if i is ring else i for i in items], records, rows)
    with TestCase().assertRaises(ValueError):
        check_list_members(items + [dict(item, wiki_url="unrelated")], records, rows)
    with TestCase().assertRaises(ValueError):
        check_list_members(items, dict(records, **{"Dinosaur Bone Ring": dict(records["Dinosaur Bone Ring"],
                                                                             revid=636042)}), rows)
