"""Run the complete Python suite in three isolated worktrees of the current commit."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

DATA = Path("web/data/items.json")
RUNNER = "tests/shard_rehearsal.py"


def git(root, *args):
    return subprocess.check_output(["git", "-C", root, *args], text=True).strip()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(root, commit, expected):
    if git(root, "rev-parse", "HEAD") != commit or git(root, "status", "--porcelain"):
        raise ValueError(f"Checkout changed or contains uncommitted files: {root}")
    if digest(root / DATA) != expected:
        raise ValueError(f"Dataset digest mismatch: {root}")


def run(root):
    commit = git(root, "rev-parse", "HEAD")
    expected = digest(root / DATA)
    verify(root, commit, expected)
    logs = Path(tempfile.mkdtemp(prefix="local-python-receipts-")).resolve()
    print(f"Commit {commit}, dataset {expected}, Python {sys.version}, logs {logs}", flush=True)
    with tempfile.TemporaryDirectory(prefix="local-python-trees-") as scratch, ExitStack() as cleanup:
        def checkout(name):
            tree = Path(scratch).resolve() / name
            git(root, "worktree", "add", "--quiet", "--detach", str(tree), commit)
            cleanup.callback(git, root, "worktree", "remove", "--force", str(tree))
            return tree

        source = checkout("source")
        subprocess.run([sys.executable, "build_dataset.py"], cwd=source, check=True)
        verify(source, commit, expected)
        trees = [checkout(str(i)) for i in range(3)]

        def worker(index):
            tree = trees[index]
            (tree / DATA).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source / DATA, tree / DATA)
            verify(tree, commit, expected)
            tmp = Path(scratch).resolve() / f"tmp-{index}"
            tmp.mkdir()
            env = dict(os.environ, TMPDIR=str(tmp), TEMP=str(tmp), TMP=str(tmp))
            log = logs / f"{index}.log"
            with log.open("w") as stream:
                subprocess.run([sys.executable, "-u", RUNNER, "run", "--count", "3",
                                "--index", str(index)], cwd=tree, env=env, stdout=stream,
                               stderr=subprocess.STDOUT, check=True)
            verify(tree, commit, expected)
            return log

        with ThreadPoolExecutor(max_workers=3) as pool:
            receipts = list(pool.map(worker, range(3)))
        subprocess.run([sys.executable, RUNNER, "audit", "--count", "3", *receipts],
                       cwd=source, check=True)
        verify(source, commit, expected)
        verify(root, commit, expected)
    print(f"All three shards passed the exact-ID audit for {commit}.", flush=True)


if __name__ == "__main__":
    run(Path(__file__).resolve().parents[1])
