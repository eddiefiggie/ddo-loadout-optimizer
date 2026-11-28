"""Exercise the same git tree comparison that PR CI calls."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.admin_docs_only import classify


def test_only_known_administrative_paths_skip_the_full_gate():
    with TemporaryDirectory() as temp:
        repo = Path(temp)
        def git(*args):
            return subprocess.check_output(["git", "-C", temp, *args], text=True).strip()

        def commit():
            git("add", "-A")
            git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-qm", "fixture")
            return git("rev-parse", "HEAD")

        git("init", "-q")
        (repo / "runtime.js").write_text("base")
        base = commit()
        (repo / "AGENTS.md").write_text("guidance")
        skill = repo / ".agents/skills/check/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("skill")
        docs = commit()
        # Run the CLI in this isolated repository, just as checkout sets the CI cwd.
        script = Path(__file__).resolve().parents[1] / "scripts/admin_docs_only.py"
        def scope(start, end):
            return subprocess.check_output(["python3", script, start, end], cwd=temp, text=True).strip()

        assert scope(base, docs) == "docs"
        assert scope(base, base) == "full"
        assert scope("0" * 40, docs) == "full"
        for path in ["README.md", ".github/workflows/ci.yml", "tests/test_example.py",
                     ".agents/skills/check/helper.py", "AGENTS.md\nunknown"]:
            target = repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("unknown")
            assert scope(base, commit()) == "full", path
            target.unlink()
            commit()
        (repo / "AGENTS.md").unlink()
        (repo / "runtime.js").rename(repo / "AGENTS.md")
        assert scope(docs, commit()) == "full"
    assert classify("", "") == "full"


def test_pages_retains_full_recovery_on_every_main_push():
    # A docs push can supersede a queued runtime push or follow a failed one.
    # Both must enter the existing unconditional build, test, and deploy path.
    workflow = (Path(__file__).resolve().parents[1] / ".github/workflows/deploy.yml").read_text()
    assert "  push:\n    branches: [main]" in workflow and "  workflow_dispatch:" in workflow
    assert "paths:" not in workflow and "paths-ignore:" not in workflow
    assert not any(line.lstrip().startswith("if:") for line in workflow.splitlines())
