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
