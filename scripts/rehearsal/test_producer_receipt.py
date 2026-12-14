import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from producer_receipt import binding, measure, sha256


class ProducerReceiptTest(unittest.TestCase):
    def test_merge_event_binding(self):
        repo = "eddiefiggie/ddo-loadout-optimizer"
        ref = "refs/pull/7/merge"
        env = dict(GITHUB_REPOSITORY=repo, GITHUB_EVENT_NAME="pull_request", GITHUB_REF=ref,
                   GITHUB_SHA="tested", GITHUB_RUN_ID="9", GITHUB_RUN_ATTEMPT="1",
                   GITHUB_WORKFLOW_REF=f"{repo}/.github/workflows/producer-rehearsal.yml@{ref}")
        pr = dict(draft=True, base=dict(repo=dict(full_name=repo), ref="main", sha="base"),
                  head=dict(repo=dict(full_name=repo), ref="rehearsal/1275-producer", sha="reviewed"))
        event = dict(number=7, action="opened", pull_request=pr)
        checkout = "tested tree base reviewed"
        self.assertEqual(binding(env, event, checkout)["tested_tree"], "tree")
        for change in [dict(GITHUB_SHA="reviewed"), dict(GITHUB_RUN_ATTEMPT="2"),
                       dict(GITHUB_WORKFLOW_REF="different")]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                binding(env | change, event, checkout)
        with self.assertRaises(ValueError):
            binding(env, event, "tested tree reviewed base")

    def test_preupload_bytes_and_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "web"
            (site / "data").mkdir(parents=True)
            (site / "index.html").write_text("fixture")
            data = site / "data/items.json"
            data.write_text("[]")
            tar = root / "artifact.tar"

            def pack(mtime):
                with tarfile.open(tar, "w") as output:
                    for name in ("index.html", "data/items.json"):
                        payload = (site / name).read_bytes()
                        member = tarfile.TarInfo(name)
                        member.size, member.mtime = len(payload), mtime
                        output.addfile(member, io.BytesIO(payload))

            pack(0)
            original = measure(site, tar, sha256(data))
            pack(1)
            repacked = measure(site, tar, sha256(data))
            self.assertEqual(original["site_manifest"], repacked["site_manifest"])
            self.assertNotEqual(original["inner_tar_sha256"], repacked["inner_tar_sha256"])
            with self.assertRaises(ValueError):
                measure(site, tar, "wrong dataset")
            (site / "index.html").write_text("different")
            with self.assertRaises(ValueError):
                measure(site, tar, sha256(data))
