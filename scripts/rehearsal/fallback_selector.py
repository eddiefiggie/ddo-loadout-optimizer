"""Non-publishing rehearsal. Expected evidence is supplied by an independent auditor."""
import json
import re
import tarfile
import tempfile
import zipfile
from pathlib import Path

from scripts.rehearsal.pages_transfer import verify
from scripts.rehearsal.producer_receipt import binding

FULL = "full_verification"
VERIFIED = "verified_for_comparison_only"
JOBS = ("Classify and build dataset", "Full gate (javascript)", "Full gate (performance)",
        "Python shard 0", "Python shard 1", "Python shard 2", "Audit Python receipts",
        "Build dataset and run both suites", "Measure and upload candidate",
        "Independently reconcile candidate")


def select(receipt_path, package, *, env=None, event=None, checkout=None, artifact=None,
           dataset=None, jobs=None, now=None, expires=None):
    """No artifact handle escapes either decision. Missing evidence is ordinary fallback."""
    try:
        receipt = json.loads(receipt_path.read_bytes())
        identity = binding(env, event, checkout)
        if (type(jobs) is not dict or jobs != dict.fromkeys(JOBS, "success")
                or not now < expires or artifact["expired"] is not False
                or not re.fullmatch("[0-9a-f]{64}", dataset)):
            return FULL
        if (artifact["head_sha"] != identity["reviewed_head"]
                or artifact["head_branch"] != event["pull_request"]["head"]["ref"]
                or artifact["artifact_name"] != identity["artifact_name"]
                or not all(re.fullmatch("[0-9a-f]{40}", value)
                           for value in checkout.split())):
            return FULL
        measurements = dict(dataset_sha256=dataset, inner_tar_sha256=artifact["inner"],
                            site_manifest=artifact["manifest"])
        if json.dumps(receipt, sort_keys=True) != json.dumps(identity | measurements, sort_keys=True):
            return FULL
        expected = dict(repo=identity["repository"], path=identity["workflow"],
                        tree=identity["tested_tree"], tested_sha=identity["tested_sha"],
                        run=identity["run"], attempt=identity["attempt"],
                        artifact=artifact["expected_id"], outer=artifact["expected_outer"],
                        inner=measurements["inner_tar_sha256"], manifest=measurements["site_manifest"])
        with tempfile.TemporaryDirectory() as tmp:
            verify(expected, artifact, package, Path(tmp) / "verified.tar")
        return VERIFIED
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError,
            EOFError, tarfile.TarError, zipfile.BadZipFile):
        return FULL


if __name__ == "__main__":
    # This entry point intentionally has no channel for trusted producer evidence.
    # The hosted case must be genuinely missing, never silently substituted.
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("receipt", type=Path)
    parser.add_argument("package", type=Path)
    args = parser.parse_args()
    if args.receipt.exists() or args.package.exists():
        parser.error("missing-proof rehearsal requires a fresh empty directory")
    print(select(args.receipt, args.package))
