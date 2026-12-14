"""Emit a pre-upload measurement to stdout. This alone cannot authorize promotion."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pages_site_manifest import site_manifest


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def measure(site, tar, tested_data):
    if tar.is_symlink() or not tar.is_file() or tar.name != "artifact.tar":
        raise ValueError("expected regular artifact.tar")
    dataset = sha256(site / "data/items.json")
    manifest = site_manifest(site)
    inner = sha256(tar)
    if dataset != tested_data or site_manifest(tar, archive=True) != manifest:
        raise ValueError("package disagrees with built site or tested dataset")
    if sha256(tar) != inner:
        raise ValueError("package changed during measurement")
    return dict(dataset_sha256=dataset, site_manifest=manifest, inner_tar_sha256=inner)


def binding(env, event, git):
    repo = "eddiefiggie/ddo-loadout-optimizer"
    branch = "rehearsal/1275-producer"
    pr = event["pull_request"]
    base, head = pr["base"], pr["head"]
    number = event["number"]
    run = int(env["GITHUB_RUN_ID"])
    if (env["GITHUB_REPOSITORY"] != repo or env["GITHUB_EVENT_NAME"] != "pull_request"
            or env["GITHUB_RUN_ATTEMPT"] != "1" or run <= 0
            or event["action"] != "opened" or pr["draft"] is not True
            or head["repo"]["full_name"] != repo or base["repo"]["full_name"] != repo
            or head["ref"] != branch or base["ref"] != "main"
            or env["GITHUB_REF"] != f"refs/pull/{number}/merge"):
        raise ValueError("unexpected producer context")
    tested, tree, *parents = git.split()
    if tested != env["GITHUB_SHA"] or parents != [base["sha"], head["sha"]]:
        raise ValueError("unexpected merge checkout or parents")
    workflow = ".github/workflows/producer-rehearsal.yml"
    if env["GITHUB_WORKFLOW_REF"] != f"{repo}/{workflow}@{env['GITHUB_REF']}":
        raise ValueError("unexpected workflow")
    return dict(repository=repo, workflow=workflow, run=run, attempt=1, pr=number,
                reviewed_head=head["sha"], base_ref=base["ref"], base_sha=base["sha"],
                tested_sha=tested, tested_tree=tree, artifact_name=f"producer-{run}-1")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    parser.add_argument("tar", type=Path)
    parser.add_argument("tested_dataset_sha256")
    args = parser.parse_args()
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    checkout = subprocess.check_output(["git", "show", "-s", "--format=%H %T %P", "HEAD"], text=True)
    receipt = binding(os.environ, event, checkout)
    receipt.update(measure(args.site, args.tar, args.tested_dataset_sha256))
    print(json.dumps(receipt, sort_keys=True))
