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
    assert len(linked) == 1393 and all("url" not in r for r in linked)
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
