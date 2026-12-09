"""Exercise the required CI shell checks with successful and damaged receipts."""
import os
from pathlib import Path
import subprocess
import tempfile
import textwrap


WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml"


def test_required_check_accepts_only_complete_results_for_each_scope():
    final = WORKFLOW.read_text().split("  verify:\n", 1)[1]
    assert "if: always()" in final
    assert "needs: [prepare, suites, shard, audit]" in final
    script = textwrap.dedent(final.split("        run: |\n", 1)[1])
    for scope in ("full", "docs"):
        expected = "success" if scope == "full" else "skipped"
        good = dict(PREPARE="success", SCOPE=scope, SHARD=expected, SUITES=expected, AUDIT=expected)
        for key in good:
            for value in (good[key], "failure", "cancelled", "success", "skipped", ""):
                env = {**good, key: value}
                result = subprocess.run(["bash", "-eu", "-c", script], env=env)
                assert (result.returncode == 0) == (env == good), env


def test_shard_bindings_reject_mixed_attempt_head_job_input_or_index():
    workflow = WORKFLOW.read_text()
    write, check = [line.strip() for line in workflow.splitlines()
                    if line.strip().startswith("printf") and "binding" in line]
    with tempfile.TemporaryDirectory() as directory:
        dest = Path(directory) / "receipt"
        dest.mkdir()
        env = dict(os.environ, GITHUB_RUN_ID="123", GITHUB_RUN_ATTEMPT="1", job="456",
                   GITHUB_SHA="merge", HEAD_SHA="head", EXPECTED_DATA="digest", INDEX="0",
                   index="0", dir=str(dest))
        subprocess.run(["bash", "-eu", "-c", write], cwd=directory, env=env, check=True)
        for key in ("GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "job", "GITHUB_SHA", "HEAD_SHA",
                    "EXPECTED_DATA", "index"):
            for value in [env[key], "changed"]:
                result = subprocess.run(["bash", "-eu", "-c", check], env={**env, key: value},
                                        capture_output=True)
                assert (result.returncode == 0) == (value == env[key])


def test_parallel_gate_dependencies_and_independent_inventory():
    workflow = WORKFLOW.read_text()
    assert "suite: [javascript, performance]" in workflow
    assert "for t in tests/*.test.js;" in workflow and "node tests/perf_utility.js" in workflow
    assert "index: [0, 1, 2]" in workflow and "needs: [prepare, shard]" in workflow
    assert "observed != expected" in workflow and "max(observed.values()) != 1" in workflow
    assert "select(.name == $name and .conclusion ==" in workflow
    assert "select(length == 1)" in workflow
    assert workflow.count("sha256sum --check --strict") == 3
