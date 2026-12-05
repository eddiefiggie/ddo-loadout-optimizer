"""Discovery remains independent of historical catalog identities and copies."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from scripts.equipment_index import build_index, compatibility

START = "https://ddowiki.com/page/Category:Back_items"
NEXT = "https://ddowiki.com/index.php?title=Category:Back_items&pagefrom=Legendary+Cowl+of+the+Giant+Warriors#mw-pages"


def fixture():
    pages, identities = [], {}
    for page_id, name, url, following in [(4, "A", START, NEXT), (5, "Wiki Only", NEXT, None)]:
        title = "Item:" + name
        href = "/page/" + title.replace(" ", "_")
        pages.append(dict(title="Category:Back items", url=url, revision=10, pageId=1, total=2,
                          next=following, members=[dict(title=title, href=href)]))
        identities[title] = dict(title=title, pageId=page_id, revision=20,
                                 canonical="https://ddowiki.com" + href)
    return dict(schema=1, pages=pages, identities=identities)


def test_raw_absent_and_wiki_only_item_discovered():
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        script = Path(__file__).resolve().parents[1] / "scripts/equipment_index.py"
        shutil.copy(script, directory)
        (directory / "scope").write_text(json.dumps([START]))
        (directory / "capture").write_text(json.dumps(fixture()))
        out = subprocess.check_output([sys.executable, "-I", script.name, "scope", "capture"],
                                      cwd=directory)
    index = json.loads(out)
    assert index["items"]["Item:Wiki Only"]["appearances"][0]["page"] == NEXT
    report = compatibility(index, [dict(publishedId=k, pageId=4) for k in ("a", "a-alt")])
    assert report["wikiOnly"] == [5]
    assert [r["position"] for r in report["positions"]] == [0, 1]
    assert all(r["matched"] for r in report["positions"])


def test_rejects_incomplete_changed_or_ambiguous_captures():
    cases = [("next", None), ("next", START), ("next", NEXT + "broken"),
             ("total", 3), ("revision", 11), ("pageId", 2)]
    for field, value in cases:
        capture = fixture()
        capture["pages"][0][field] = value
        reject(capture)
    for field, value in [("title", "Item:Other"), ("pageId", 4), ("revision", 0),
                         ("canonical", "https://example.org/page/Item:Wiki_Only")]:
        capture = fixture()
        capture["identities"]["Item:Wiki Only"][field] = value
        reject(capture)
    capture = fixture()
    capture["pages"][1]["members"] = copy.deepcopy(capture["pages"][0]["members"])
    reject(capture)


def reject(capture):
    try:
        build_index([START], capture)
    except ValueError:
        return
    raise AssertionError("Incomplete or ambiguous source was accepted")

def test_fragment_only_allowed_on_category_member_continuation():
    from scripts.equipment_index import article_title
    for url, continuation in [(NEXT, False), (START + "#mw-pages", True),
                              (NEXT.replace("#mw-pages", "#other"), True),
                              (NEXT.replace("Category:Back_items", "Item:A"), True),
                              (NEXT.replace("pagefrom=", "other="), True)]:
        try:
            article_title(url, continuation=continuation)
        except ValueError:
            continue
        raise AssertionError("Unexpected fragment accepted")
