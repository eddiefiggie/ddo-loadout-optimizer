"""Changing an executable or even one approved input byte must use the full gate."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def test_base_policy_qualifies_only_exact_reviewed_source_and_normal_stamps():
    digest = lambda b: hashlib.sha256(b).hexdigest()
    with TemporaryDirectory() as d:
        root = Path(d)
        gate = root / "trusted-gate.py"
        shutil.copy2(ROOT / "scripts/source_only_release.py", gate)
        work = root / "isolated"
        work.mkdir()

        def git(*args):
            return subprocess.check_output(["git", *args], cwd=work, stderr=subprocess.PIPE).decode().strip()

        def write(path, data):
            dest = work / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)

        def commit(message):
            git("add", "--all")
            git("-c", "user.name=Source gate test", "-c", "user.email=test@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-qm", message)
            return git("rev-parse", "HEAD")

        def classify(base, head):
            return subprocess.run(["python3", str(gate), "classify", base, head],
                                  cwd=work, capture_output=True, text=True)

        git("init", "-q")
        old, new = b"12202026.4", b"12202026.5"
        source = "data/seed/compendium/authorized.json"
        a, b = b'{"legacy": true}\n', b'{"wiki_revision": 123}\n'
        registry_path = "docs/wiki-evidence/source-only-release-batches.json"
        write(registry_path, json.dumps({
            "version": 1, "catalog_sha256": digest(b"known from production"),
            "batches": [{
                "id": "sealed-example", "effect_count": 1,
                "approved_files": [{"path": source, "before": digest(a), "after": digest(b)}],
                "focused_tests": ["test_followon_example"],
            }],
        }).encode())
        write(source,a)
        write("README.md", b"Current "+old)
        write("web/index.html", b'<script src="app.js?v='+old+b'"></script>')
        write("web/app.js", b'const BUILD = "'+old+b'";\n')
        base = commit("Trusted base")

        write(source,b)
        write("README.md", b"Current "+new)
        write("web/index.html", b'<script src="app.js?v='+new+b'"></script>')
        write("web/app.js", b'const BUILD = "'+new+b'";\n')
        exact = commit("Sealed source-only change")
        ok = classify(base, exact)
        assert ok.returncode==0 and ok.stdout.strip()=="source-only",ok.stderr

        write(source,b+b" ")
        near = commit("One different receipt byte")
        assert classify(base,near).returncode!=0
        git("reset","--hard",exact)
        write("web/app.js",b'const BUILD = "'+new+b'";\nconst OPTIMIZER_CHANGED = true;\n')
        changed = commit("Browser behavior change")
        assert classify(base,changed).returncode!=0
        git("reset","--hard",exact)
        write(registry_path,b'{}')
        self_approval = commit("Attempted candidate-side policy override")
        assert classify(base,self_approval).returncode!=0
