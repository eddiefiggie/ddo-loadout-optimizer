"""PID-independent, base-reviewed source-only release receipts.

The base commit seals exact input bytes for individually Wiki-reviewed
batches. Parity is a separate check; a matching catalog alone is not enough.
This gate never trusts a registry changed by the candidate.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

REGISTRY = "docs/wiki-evidence/source-only-release-batches.json"
OPTIONAL_STAMP = frozenset(("README.md", "web/index.html", "web/app.js"))
PROOF_PREFIX = (
    "data/seed/compendium/",
    "src/wiki_affix_carriers.py",
    "src/wiki_armor_effects.py",
    "tests/test_structural_roster_sources.py",
)
RETIRED = ("YOURDDO_SOURCE.json", "yourddo_essence_recipes.json")
SHA = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
STAMP = re.compile(rb'^const BUILD = "([0-9]{8}\.[1-9][0-9]*)";$', re.M)
README_STAMP = re.compile(rb"^\*\*Current build:\*\*[ \t]+([0-9]{8}\.[1-9][0-9]*)(?=[ \t\r\n]|$)", re.M)
TEST = re.compile(r"test_followon_[a-z0-9_]+\Z")


class NotQualified(ValueError):
    pass


def require(pred, message):
    if not pred:
        raise NotQualified(message)


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.PIPE)


def blob(rev, path):
    obj = git("ls-tree", "-z", rev, "--", path)
    if not obj:
        return None
    require(obj.startswith(b"100644 blob ") and obj.count(b"\0") == 1, "Not one regular Git blob")
    return git("show", f"{rev}:{path}")


def digest(raw):
    return None if raw is None else hashlib.sha256(raw).hexdigest()


def validate_stamps(base, head):
    before = blob(base, "web/app.js")
    after = blob(head, "web/app.js")
    matches = [STAMP.findall(raw) for raw in (before, after)]
    require(all(len(m) == 1 for m in matches), "Missing or ambiguous app stamp")
    old, new = matches[0][0], matches[1][0]
    require(old != new and before.count(old) == 1 and before.replace(old, new, 1) == after,
            "App changed beyond its stamp")
    source, candidate = (blob(rev, "web/index.html") for rev in (base, head))
    require(source is not None and old in source and source.replace(old, new) == candidate,
            "HTML changed beyond its stamp")
    for rev, stamp in ((base, old), (head, new)):
        readme = blob(rev, "README.md")
        require(readme is not None and README_STAMP.findall(readme) == [stamp],
                "README current build must match its app stamp exactly once")


def classify(base, head):
    require(COMMIT.fullmatch(base) and COMMIT.fullmatch(head), "Expected exact Git commits")
    git("merge-base", "--is-ancestor", base, head)
    registered = json.loads(blob(base, REGISTRY))
    require(registered["version"] == 1 and SHA.fullmatch(registered["catalog_sha256"]), "Unrecognized base registry")
    changes = {os.fsdecode(s) for s in git("diff", "--name-only", "--no-renames", "-z", base, head).split(b"\0") if s}
    require(OPTIONAL_STAMP <= changes, "Source-only release must carry exactly the normal stamp paths")
    paths = changes - OPTIONAL_STAMP
    validate_stamps(base, head)
    observed = {path: (digest(blob(base, path)), digest(blob(head, path))) for path in paths}
    require(all(path.startswith(PROOF_PREFIX) for path in paths), "Changed a nonapproved path")
    matching = []
    for b in registered["batches"]:
        expect = {p["path"]: (p["before"], p["after"]) for p in b["approved_files"]}
        require(len(expect) == len(b["approved_files"]), "Duplicate sealed path")
        require(type(b["effect_count"]) is int and b["effect_count"] > 0
                and b["focused_tests"] and all(TEST.fullmatch(t) for t in b["focused_tests"]),
                "Invalid sealed batch")
        if observed == expect:
            matching.append(b)
    require(len(matching) == 1, "Not one sealed item-source batch")
    return registered, matching[0]


def site_files(web):
    records = {}
    for p in web.rglob("*"):
        require(not p.is_symlink(), "Symlink in release website")
        if p.is_file():
            rel = p.relative_to(web).as_posix()
            if rel not in ("app.js", "index.html"):
                records[rel] = digest(p.read_bytes())
    return records


def verify(base, head):
    registered, batch = classify(base, head)
    actual = Path.cwd().resolve()
    require(git("rev-parse", "HEAD").decode().strip() == head, "Did not build the exact candidate")
    with tempfile.TemporaryDirectory(prefix="signed-parent-wiki-source-") as d:
        parent = Path(d)
        with subprocess.Popen(["git", "archive", base], stdout=subprocess.PIPE) as archive:
            subprocess.run(["tar", "-xf", "-"], cwd=parent, stdin=archive.stdout, check=True)
            archive.stdout.close()
            require(archive.wait() == 0, "Parent archive failed")
        for root in (parent, actual):
            for filename in RETIRED:
                require(not (root/"data"/"seed"/"compendium"/"raw"/filename).exists(), "Retired input present")
        subprocess.run(["python3", "build_dataset.py"], cwd=parent, check=True)
        before = (parent/"web/data/items.json").read_bytes()
        candidate = (actual/"web/data/items.json").read_bytes()
        require(before == candidate and digest(candidate) == registered["catalog_sha256"],
                "Catalog differs by one or more bytes")
        require(site_files(parent/"web") == site_files(actual/"web"),
                "A packaged web file changed beyond the version stamps")
        require((actual/"web/app.js").read_bytes() == blob(head, "web/app.js")
                and (actual/"web/index.html").read_bytes() == blob(head, "web/index.html"),
                "Generated step changed stamped frontend bytes")
    for test in batch["focused_tests"]:
        subprocess.run(["python3", "-c", "from tests import test_structural_roster_sources as scope;"
                        "import sys;getattr(scope,sys.argv[1])()", test], cwd=actual, check=True)
        print("PASS exact item/revision/source and owner:", test)
    print(f"PASS sealed Wiki batch: {batch['id']}; {batch['effect_count']} placements; catalog {registered['catalog_sha256']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=("classify", "verify"))
    p.add_argument("base")
    p.add_argument("head")
    x = p.parse_args()
    try:
        if x.mode == "classify":
            _, b = classify(x.base, x.head)
            print("source-only")
        else:
            verify(x.base, x.head)
    except (NotQualified, KeyError, TypeError, OSError, subprocess.CalledProcessError) as error:
        p.exit(1, f"Source-only gate did not qualify: {error}\n")
