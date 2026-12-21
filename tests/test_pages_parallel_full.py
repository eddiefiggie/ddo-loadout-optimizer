"""Guard the full Pages rebuild separately from any future PR-artifact promotion."""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = (ROOT / ".github/workflows/deploy.yml").read_text()
CI = (ROOT / ".github/workflows/ci.yml").read_text()


def test_pages_requires_each_successful_gate_before_privileged_deploy():
    verify, deploy = PAGES.split("  verify:\n")[1].split("  deploy:\n")
    assert "needs: [prepare, javascript, shard, audit]" in verify and "if: always()" in verify
    run_marker = "        run: |\n"
    assert verify.count(run_marker) == 1
    cmd = verify.split(run_marker, 1)[1].strip()
    full = dict.fromkeys(["PREPARE", "JAVASCRIPT", "SHARD", "AUDIT"], "success")
    full["SCOPE"] = "full"
    source_only = dict(full, SCOPE="source-only", SHARD="skipped", AUDIT="skipped")
    allowed = (full, source_only)
    # The bootstrap still requires every broad check. Only the separately
    # verified source-only scope may deliberately skip the Python matrix and audit.
    for good in allowed:
        assert subprocess.run(["bash", "-c", cmd], env=good).returncode == 0
        for key in good:
            for state in ("success", "skipped", "failure", "cancelled", "", "full", "source-only", "docs"):
                candidate = {**good, key: state}
                passed = subprocess.run(["bash", "-c", cmd], env=candidate).returncode == 0
                assert passed == (candidate in allowed), candidate
    # An explicit status function suppresses the default transitive success()
    # guard, which otherwise skips deployment after the allowed Python skips.
    # Explicitly require the aggregate to pass; never publish on cancellation,
    # aggregate failure/skip, or an untrusted ref.
    assert "needs: verify" in deploy
    deploy_conditions = [ln.strip() for ln in deploy.splitlines() if ln.startswith("    if: ")]
    assert deploy_conditions == [
        "if: ${{ !cancelled() && needs.verify.result == 'success' && github.ref == 'refs/heads/main' }}"
    ]
    assert "pages: write" not in PAGES.split("  deploy:\n")[0]
    assert "id-token: write" not in PAGES.split("  deploy:\n")[0]
    assert deploy.index("--published-app") < deploy.index("actions/deploy-pages@")
    assert "pull_request" not in PAGES and "workflow_run:" not in PAGES


def test_pages_checks_exact_dataset_and_reuses_audited_shard_contract():
    def sections(workflow):
        return workflow.split("  shard:\n")[1].split("  verify:\n")[0]
    expected = sections(CI).replace("github.event.pull_request.head.sha || github.sha", "github.sha")
    assert sections(PAGES) == expected
    # Both the shard and the receipt audit must keep their full-scope guard.
    assert expected.count("    if: needs.prepare.outputs.scope == 'full'\n") == 2
    assert PAGES.count("sha256sum --check --strict") == 3
    assert "for t in tests/*.test.js;" in PAGES and "node \"$t\" || exit 1" in PAGES
    assert PAGES.count("pages-${{ github.run_id }}-${{ github.run_attempt }}") == 2
    assert "path: web\n" in PAGES and "cancel-in-progress: false" in PAGES


def test_pages_tar_must_match_site_bytes_paths_and_multiplicity():
    from scripts.pages_site_manifest import site_manifest
    from unittest import TestCase
    import io
    import tarfile
    import tempfile
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp) / "web"
        (root / "data").mkdir(parents=True)
        entries = [("index.html", b"site"), ("data/items.json", b"data")]
        for name, content in entries:
            (root / name).write_bytes(content)
        expected = site_manifest(root)
        archive = Path(temp) / "artifact.tar"

        def package(rows):
            with tarfile.open(archive, "w") as tar:
                for name, content in rows:
                    header = tarfile.TarInfo("./" + name)
                    header.size = len(content)
                    tar.addfile(header, io.BytesIO(content))
            return site_manifest(archive, True)

        assert package(entries[::-1]) == expected
        assert package([entries[0], ("data/items.json", b"other")]) != expected
        assert package(entries + [("unexpected.js", b"code")]) != expected
        for bad in (entries[:1], entries + entries[:1], entries + [("../outside", b"")]):
            with TestCase().assertRaises(ValueError):
                package(bad)
