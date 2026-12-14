import json
import unittest
from pathlib import Path

from scripts.rehearsal import test_pages_transfer as transport
from scripts.rehearsal.fallback_selector import FULL, JOBS, VERIFIED, binding, select


class FallbackTest(unittest.TestCase):
    def test_route_matrix(self):
        fixture = transport.TransferTest()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        repo = "eddiefiggie/ddo-loadout-optimizer"
        workflow = ".github/workflows/producer-rehearsal.yml"
        ref = "refs/pull/7/merge"
        base, head, tested, tree = [x * 40 for x in "abcd"]
        env = dict(GITHUB_REPOSITORY=repo, GITHUB_EVENT_NAME="pull_request",
                   GITHUB_RUN_ATTEMPT="1", GITHUB_RUN_ID="71", GITHUB_REF=ref,
                   GITHUB_SHA=tested, GITHUB_WORKFLOW_REF=f"{repo}/{workflow}@{ref}")
        event = dict(number=7, action="opened", pull_request=dict(draft=True,
                     base=dict(repo=dict(full_name=repo), ref="main", sha=base),
                     head=dict(repo=dict(full_name=repo), ref="rehearsal/1275-producer", sha=head)))
        checkout = " ".join((tested, tree, base, head))
        artifact = fixture.observed | dict(repo=repo, path=workflow, tree=tree, tested_sha=tested,
                    attempt=1, head_sha=head, head_branch="rehearsal/1275-producer",
                    artifact_name="producer-71-1", expected_id=91, expected_outer=fixture.expected["outer"])
        data = transport.digest(b"[]")
        good = binding(env, event, checkout) | dict(dataset_sha256=data,
                   site_manifest=artifact["manifest"], inner_tar_sha256=artifact["inner"])
        kwargs = dict(env=env, event=event, checkout=checkout, artifact=artifact, dataset=data,
                      jobs=dict.fromkeys(JOBS, "success"), now=100, expires=101)
        path = fixture.root / "receipt"
        paths = set(fixture.root.iterdir())
        self.assertEqual(select(path, fixture.package, **kwargs), FULL)
        path.write_text("{")
        self.assertEqual(select(path, fixture.package, **kwargs), FULL)
        path.write_text(json.dumps(good))
        self.assertEqual(select(path, fixture.package, **kwargs), VERIFIED)
        cases = [dict(expires=100), dict(jobs={}), dict(checkout=" ".join((tested, tree, head, base)))]
        for name in JOBS:
            cases.append(dict(jobs=kwargs["jobs"] | {name: "skipped"}))
        for key in artifact:
            cases.append(dict(artifact=artifact | {key: "wrong"}))
        for change in cases:
            with self.subTest(change=change):
                self.assertEqual(select(path, fixture.package, **(kwargs | change)), FULL)
        for key in good:
            with self.subTest(key=key):
                path.write_text(json.dumps(good | {key: None}))
                self.assertEqual(select(path, fixture.package, **kwargs), FULL)
        self.assertEqual(set(fixture.root.iterdir()), paths | {path})

    def test_gate_copy_and_single_route(self):
        import subprocess
        workflow = Path(".github/workflows/fallback-rehearsal.yml").read_text()
        original = subprocess.check_output(["git", "show",
            "dc9b8bbf09b7c4274e18b0b7f2023d80a77fd8a5:.github/workflows/producer-rehearsal.yml"], text=True)
        for text in (workflow, original):
            self.assertIn("permissions:\n  contents: read\n  actions: read\n", text)
        start, end = "  suites:\n", "  package:\n"
        self.assertEqual(workflow.split(start)[1].split(end)[0], original.split(start)[1].split(end)[0])
        self.assertEqual(workflow.count("if: needs.select.outputs.route == 'full_verification'"), 1)
        for forbidden in ("deploy-pages", "configure-pages", "id-token:", "environment:", "pages: write"):
            self.assertNotIn(forbidden, workflow)
