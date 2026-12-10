"""Exercise isolation and failure handling with a tiny real Git repository."""
from contextlib import contextmanager
from pathlib import Path
import shutil
import subprocess
import tempfile
from unittest import TestCase, mock

import run_local_shards as runner


@contextmanager
def fixture(extra=""):
    with tempfile.TemporaryDirectory() as folder, mock.patch.object(tempfile, "tempdir", folder):
        root = Path(folder) / "repo"
        root.mkdir()
        runner.git(root, "init", "-q")
        tests = root / "tests"
        tests.mkdir()
        for name in ["shard_rehearsal.py", "run_tests.py"]:
            shutil.copyfile(Path(__file__).with_name(name), tests / name)
        (tests / "shard_seconds.json").write_text("{}")
        (root / ".gitignore").write_text("__pycache__/\nweb/data/\n")
        (root / "build_dataset.py").write_text(
            "from pathlib import Path\np = Path('web/data/items.json')\n"
            "p.parent.mkdir(parents=True, exist_ok=True)\np.write_text('test data')\n")
        for i in range(3):
            (tests / f"test_{i}.py").write_text(
                "from pathlib import Path\nimport tempfile\ndef test_isolated():\n"
                f"    assert Path.cwd().name == '{i}'\n"
                f"    assert Path(tempfile.gettempdir()).name == 'tmp-{i}'\n"
                "    assert Path('web/data/items.json').read_text() == 'test data'\n"
                + (extra if i == 0 else ""))
        runner.git(root, "add", ".")
        runner.git(root, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                   "commit", "-qm", "fixture")
        (root / runner.DATA).parent.mkdir(parents=True)
        (root / runner.DATA).write_text("test data")
        yield root
        assert runner.git(root, "worktree", "list", "--porcelain").count("worktree ") == 1


def test_local_shards_run_in_isolated_trees_and_temp_dirs():
    with fixture() as root:
        runner.run(root)


def test_local_shards_reject_stale_input_and_changed_worker_output():
    with fixture() as root:
        (root / runner.DATA).write_text("stale")
        with TestCase().assertRaisesRegex(ValueError, "digest mismatch"):
            runner.run(root)
    with fixture("    Path('web/data/items.json').write_text('changed')\n") as root:
        with TestCase().assertRaisesRegex(ValueError, "digest mismatch"):
            runner.run(root)


def test_local_shards_propagate_worker_failure():
    with fixture("    assert False\n") as root:
        with TestCase().assertRaises(subprocess.CalledProcessError):
            runner.run(root)
