"""Run from repository root with python -m unittest scripts.rehearsal.test_pages_transfer."""
import hashlib
import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.pages_site_manifest import site_manifest
from scripts.rehearsal.pages_transfer import verify


def digest(data):
    return hashlib.sha256(data).hexdigest()


class TransferTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.package = self.root / "source.zip"
        self.output = self.root / "accepted.tar"
        self.inner = self.pack()
        self.expected = dict(repo="owner/project", path=".github/workflows/ci.yml",
                             tree="a"*40, tested_sha="b"*40, run=71, attempt=2, artifact=91,
                             outer=digest(self.package.read_bytes()), inner=digest(self.inner),
                             manifest=site_manifest(self.root / "input.tar", archive=True))
        self.observed = dict(self.expected, expired=False)

    def pack(self, content=b"hello", mtime=0, extra=None):
        source = self.root / "input.tar"
        with tarfile.open(source, "w") as tar:
            for name, data in [("index.html", content), ("data/items.json", b"[]")]:
                info = tarfile.TarInfo(name)
                info.size, info.mtime = len(data), mtime
                tar.addfile(info, io.BytesIO(data))
            if extra:
                tar.addfile(extra)
        data = source.read_bytes()
        with zipfile.ZipFile(self.package, "w") as z:
            z.writestr("artifact.tar", data)
        return data

    def check(self):
        return verify(self.expected, self.observed, self.package, self.output)

    def test_stale_output_cannot_admit_hosted_step(self):
        import os
        import subprocess

        root = Path(__file__).resolve().parents[2]
        directory = self.root / "transport"
        directory.mkdir()
        stale = directory / "artifact.tar"
        stale.write_bytes(b"stale")
        outputs = self.root / "outputs"
        env = dict(os.environ, RUNNER_TEMP=str(self.root), GITHUB_OUTPUT=str(outputs),
                   GITHUB_REPOSITORY="eddiefiggie/ddo-loadout-optimizer",
                   GITHUB_RUN_ATTEMPT="1", EVENT_HEAD=subprocess.check_output(
                       ["git", "rev-parse", "HEAD"], cwd=root, text=True).strip())
        run = subprocess.run(["bash", "scripts/rehearsal/hosted_transport.sh", "sample"],
                             cwd=root, env=env, capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn(b"File exists", run.stderr)
        self.assertFalse(outputs.exists())
        self.assertEqual(stale.read_bytes(), b"stale")

    def test_round_trip(self):
        self.check()
        self.assertEqual(self.output.read_bytes(), self.inner)
        self.assertEqual(site_manifest(self.output, archive=True), self.expected["manifest"])

    def test_missing_or_mismatched_bindings(self):
        for field in self.expected:
            for missing in [True, False]:
                with self.subTest(field=field, missing=missing):
                    self.observed = dict(self.expected, expired=False)
                    if missing:
                        del self.observed[field]
                    else:
                        self.observed[field] = "changed"
                    with self.assertRaises(ValueError):
                        self.check()
                    self.assertFalse(self.output.exists())

    def test_expired_or_absent(self):
        self.observed["expired"] = True
        with self.assertRaises(ValueError):
            self.check()
        self.observed["expired"] = False
        self.package.unlink()
        with self.assertRaises(FileNotFoundError):
            self.check()

    def test_changed_outer_inner_and_manifest(self):
        self.pack(content=b"changed")
        for field, value in [("outer", digest(self.package.read_bytes())),
                             ("inner", digest((self.root / "input.tar").read_bytes())),
                             ("manifest", None)]:
            with self.assertRaisesRegex(ValueError, field):
                self.check()
            self.expected[field] = self.observed[field] = value

    def test_repack_same_manifest(self):
        self.pack(mtime=10)
        self.assertEqual(site_manifest(self.root / "input.tar", archive=True), self.expected["manifest"])
        self.expected["outer"] = self.observed["outer"] = digest(self.package.read_bytes())
        with self.assertRaisesRegex(ValueError, "inner"):
            self.check()

    def test_unsafe_tar(self):
        for name, kind in [("../bad", tarfile.REGTYPE), ("../bad", tarfile.DIRTYPE),
                           ("link", tarfile.SYMTYPE), ("index.html", tarfile.REGTYPE)]:
            info = tarfile.TarInfo(name)
            info.type = kind
            data = self.pack(extra=info)
            self.expected["outer"] = self.observed["outer"] = digest(self.package.read_bytes())
            self.expected["inner"] = self.observed["inner"] = digest(data)
            with self.assertRaises(ValueError):
                self.check()
            self.assertFalse(self.output.exists())
