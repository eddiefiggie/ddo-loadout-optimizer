"""Reuse an audited PR's Python checks only for the exact Pages inputs."""
import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import zipfile

CI_PATH = ".github/workflows/ci.yml"
SCRIPT = "scripts/pages_ci_reuse.py"
JOBS = {"Classify and build dataset", "Full gate (javascript)",
        "Full gate (performance)", "Audit Python receipts",
        "Build dataset and run both suites", *(f"Python shard {i}" for i in range(3))}
SHA = re.compile(r"[0-9a-f]{40}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
MAX_ZIP = 131072


class NotReusable(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise NotReusable(reason)


def command(*args):
    return subprocess.check_output(args, stderr=subprocess.PIPE, timeout=20)


def api(repo, path, binary=False):
    raw = command("gh", "api", f"repos/{repo}/{path}")
    return raw if binary else json.loads(raw)


def approved_pr(rows, merge, base, repo_id):
    merged = [p for p in rows if p["merged_at"] and p["merge_commit_sha"] == merge
              and p["base"]["ref"] == "main" and p["base"]["sha"] == base
              and p["base"]["repo"]["id"] == repo_id and p["head"]["repo"]["id"] == repo_id]
    check(len(merged) == 1, "no unique same-repository merged PR")
    pr = merged[0]
    check(SHA.fullmatch(pr["head"]["sha"]), "invalid PR head")
    return pr


def verified_jobs(run, jobs):
    check(len(jobs) == len(JOBS) and {j["name"] for j in jobs} == JOBS
          and all(j["status"] == "completed" and j["conclusion"] == "success"
                  and j["run_id"] == run["id"] for j in jobs), "prior full CI gates not all successful")
    return next(j["id"] for j in jobs if j["name"] == "Python shard 0")


def artifact_for(rows, run, repo_id):
    name = f"python-{run['id']}-{run['run_attempt']}-0"
    matches = [a for a in rows if a["name"] == name and a["expired"] is False]
    check(len(matches) == 1, "missing unique Python run artifact")
    artifact = matches[0]
    owner = artifact["workflow_run"]
    check(owner["id"] == run["id"] and owner["repository_id"] == repo_id
          and owner["head_repository_id"] == repo_id and owner["head_sha"] == run["head_sha"]
          and 0 < artifact["size_in_bytes"] <= MAX_ZIP, "artifact not bound to exact CI run")
    return artifact


def tested_commit(archive, artifact, run, job, dataset):
    check(len(archive) == artifact["size_in_bytes"] <= MAX_ZIP
          and artifact["digest"] == "sha256:" + hashlib.sha256(archive).hexdigest(),
          "artifact bytes do not match GitHub digest")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        files = [i for i in z.infolist() if i.filename == "binding"]
        check(len(files) == 1 and files[0].file_size <= 512, "invalid artifact binding")
        fields = z.read(files[0]).decode("ascii").splitlines()
    check(len(fields) == 7 and SHA.fullmatch(fields[3])
          and fields[:3] == [str(run["id"]), str(run["run_attempt"]), str(job)]
          and fields[4:] == [run["head_sha"], dataset, "0"], "test receipt addresses different input")
    return fields[3]


def verify_tested_tree(commit, tested, tree, base, head):
    check(commit["sha"] == tested and commit["tree"]["sha"] == tree
          and [p["sha"] for p in commit["parents"]] == [base, head],
          "tested merge tree or lineage differs from Pages")


def reuse(repo, repo_id, merge, base, dataset):
    check(SHA.fullmatch(merge) and SHA.fullmatch(base) and DIGEST.fullmatch(dataset),
          "invalid release coordinates")
    check(command("git", "rev-parse", "HEAD").decode().strip() == merge
          and command("git", "rev-list", "--parents", "-1", "HEAD").decode().split() == [merge, base],
          "not an exact single-parent release push")
    check(not command("git", "diff", "--name-only", base, merge, "--", ".github", SCRIPT),
          "release changes workflow or receipt verifier")
    merged = api(repo, f"git/commits/{merge}")
    check(merged["sha"] == merge and merged["verification"]["verified"] is True,
          "release commit is not verified by GitHub")
    tree = command("git", "rev-parse", "HEAD^{tree}").decode().strip()
    check(merged["tree"]["sha"] == tree, "release tree differs from GitHub")
    pr = approved_pr(api(repo, f"commits/{merge}/pulls?per_page=30"), merge, base, repo_id)
    head = pr["head"]["sha"]
    runs = api(repo, f"actions/runs?event=pull_request&head_sha={head}&per_page=10")
    workflow = api(repo, "actions/workflows/ci.yml")
    for run in runs["workflow_runs"]:
        if not (run["event"] == "pull_request" and run["status"] == "completed"
                and run["conclusion"] == "success" and run["head_sha"] == head
                and run["head_branch"] == pr["head"]["ref"] and run["path"] == CI_PATH
                and run["workflow_id"] == workflow["id"] and workflow["path"] == CI_PATH
                and run["repository"]["id"] == repo_id and run["head_repository"]["id"] == repo_id
                and run["updated_at"] <= pr["merged_at"]):
            continue
        run_id, attempt = run["id"], run["run_attempt"]
        jobs = api(repo, f"actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")["jobs"]
        job = verified_jobs(run, jobs)
        artifacts = api(repo, f"actions/runs/{run_id}/artifacts?per_page=100")["artifacts"]
        artifact = artifact_for(artifacts, run, repo_id)
        data = api(repo, f"actions/artifacts/{artifact['id']}/zip", binary=True)
        tested = tested_commit(data, artifact, run, job, dataset)
        verify_tested_tree(api(repo, f"git/commits/{tested}"), tested, tree, base, head)
        return run_id
    raise NotReusable("no matching successful PR workflow run")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base")
    p.add_argument("merge")
    p.add_argument("dataset")
    args = p.parse_args()
    try:
        run = reuse(os.environ["GITHUB_REPOSITORY"], int(os.environ["GITHUB_REPOSITORY_ID"]),
                    args.merge, args.base, args.dataset)
    except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError, zipfile.BadZipFile) as exc:
        reason = str(exc) if isinstance(exc, NotReusable) else type(exc).__name__
        p.exit(1, f"Python CI reuse unavailable: {reason}\n")
    print(run)


if __name__ == "__main__":
    main()
