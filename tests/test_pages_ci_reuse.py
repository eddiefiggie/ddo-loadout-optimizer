"""Focused exact-input checks for releasing with an existing Python CI run."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import pages_ci_reuse as gate

BASE, HEAD, MERGE, TESTED, TREE = (c * 40 for c in "abcde")
DATA = "1" * 64
REPO = 123

def fixture():
    pr = {"merged_at": "2026-12-21T17:00:00Z", "merge_commit_sha": MERGE,
          "base": {"ref": "main", "sha": BASE, "repo": {"id": REPO}},
          "head": {"ref": "release", "sha": HEAD, "repo": {"id": REPO}}}
    run = {"id": 41, "run_attempt": 1, "head_sha": HEAD, "head_branch": "release",
           "event": "pull_request", "status": "completed", "conclusion": "success",
           "workflow_id": 88, "path": gate.CI_PATH, "repository": {"id": REPO},
           "head_repository": {"id": REPO}, "updated_at": "2026-12-21T16:59:00Z"}
    jobs = [{"id": i, "name": name, "status": "completed", "conclusion": "success",
             "run_id": run["id"]} for i, name in enumerate(sorted(gate.JOBS), 101)]
    job = next(j["id"] for j in jobs if j["name"] == "Python shard 0")
    bin = BytesIO()
    with ZipFile(bin, "w") as z:
        z.writestr("binding", f"41\n1\n{job}\n{TESTED}\n{HEAD}\n{DATA}\n0\n")
    archive = bin.getvalue()
    artifact = {"id": 71, "expired": False, "name": "python-41-1-0",
                "size_in_bytes": len(archive), "digest": "sha256:" + sha256(archive).hexdigest(),
                "workflow_run": {"id": 41, "repository_id": REPO, "head_repository_id": REPO,
                                 "head_sha": HEAD}}
    refs = {
        f"git/commits/{MERGE}": {"sha": MERGE, "verification": {"verified": True}, "tree": {"sha": TREE}},
        f"commits/{MERGE}/pulls?per_page=30": [pr],
        f"actions/runs?event=pull_request&head_sha={HEAD}&per_page=10": {"workflow_runs": [run]},
        "actions/workflows/ci.yml": {"path": gate.CI_PATH, "id": 88},
        "actions/runs/41/attempts/1/jobs?per_page=100": {"jobs": jobs},
        "actions/runs/41/artifacts?per_page=100": {"artifacts": [artifact]},
        "actions/artifacts/71/zip": archive,
        f"git/commits/{TESTED}": {"sha": TESTED, "tree": {"sha": TREE},
                                  "parents": [{"sha": BASE}, {"sha": HEAD}]},
    }
    commands = {("git", "rev-parse", "HEAD"): MERGE.encode(),
                ("git", "rev-list", "--parents", "-1", "HEAD"): f"{MERGE} {BASE}".encode(),
                ("git", "diff", "--name-only", BASE, MERGE, "--", ".github", gate.SCRIPT): b"",
                ("git", "rev-parse", "HEAD^{tree}"): TREE.encode()}
    return pr, run, jobs, artifact, refs, commands

def run_case(state, dataset=DATA):
    *_, refs, commands = state
    with patch.object(gate, "api", side_effect=lambda repo, path, binary=False: refs[path]), \
         patch.object(gate, "command", side_effect=lambda *args: commands[args]):
        return gate.reuse("owner/repo", REPO, MERGE, BASE, dataset)


def refuses(state, dataset=DATA):
    try:
        run_case(state, dataset)
    except gate.NotReusable:
        return
    raise AssertionError("nonqualifying build reused Python checks")


def test_pages_ci_reuse_exact_tree_and_catalog_from_audited_run():
    assert run_case(fixture()) == 41


def test_pages_ci_reuse_requires_the_exact_merge_tree_and_parents():
    for key, value in (("tree", {"sha": "0" * 40}),
                       ("parents", [{"sha": HEAD}, {"sha": BASE}])):
        state = fixture()
        state[-2][f"git/commits/{TESTED}"][key] = value
        refuses(state)


def test_pages_ci_reuse_rejects_catalog_mismatch_and_artifact_changes():
    refuses(fixture(), "2" * 64)
    state = fixture()
    state[-2]["actions/artifacts/71/zip"] += b"x"
    refuses(state)
    state = fixture()
    state[3]["workflow_run"]["id"] = 40
    refuses(state)


def test_pages_ci_reuse_requires_successful_audit_and_unique_verified_pr():
    state = fixture()
    next(job for job in state[2] if job["name"] == "Audit Python receipts")["conclusion"] = "skipped"
    refuses(state)
    state = fixture()
    state[-2][f"commits/{MERGE}/pulls?per_page=30"].append(state[0])
    refuses(state)
    state = fixture()
    state[0]["head"]["repo"]["id"] += 1
    refuses(state)


def test_pages_ci_reuse_requires_trusted_workflow_and_signed_release():
    state = fixture()
    state[1]["path"] = ".github/workflows/different.yml"
    refuses(state)
    state = fixture()
    state[-1][("git", "diff", "--name-only", BASE, MERGE, "--", ".github", gate.SCRIPT)] = b".github/workflows/ci.yml"
    refuses(state)
    state = fixture()
    state[-2][f"git/commits/{MERGE}"]["verification"]["verified"] = False
    refuses(state)
