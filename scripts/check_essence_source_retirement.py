"""Rebuild committed HEAD with both historical Essence inputs physically absent.

Run after committing the candidate. Local git archive excludes ignored/generated
outputs. The build must succeed and reproduce the entire reference dataset.
"""
import hashlib
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main():
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix="essence-cutover-") as temp:
        checkout = Path(temp) / "checkout"
        checkout.mkdir()
        archive = Path(temp) / "head.tar"
        subprocess.run(["git", "archive", "-o", str(archive), "HEAD"], cwd=root, check=True)
        with tarfile.open(archive) as files:
            files.extractall(checkout, filter="data")
        output = checkout / "web/data/items.json"
        subprocess.run([sys.executable, "build_dataset.py"], cwd=checkout, check=True)
        expected = digest(output)
        output.unlink()
        raw = checkout / "data/seed/compendium/raw"
        for filename in ("yourddo_essence_recipes.json", "YOURDDO_SOURCE.json"):
            (raw / filename).unlink(missing_ok=True)
        subprocess.run([sys.executable, "build_dataset.py"], cwd=checkout, check=True)
        if digest(output) != expected:
            raise SystemExit("Wiki-only rebuild differs from clean reference")
        print(f"Both-file absence check passed. Dataset SHA-256 {expected}")


if __name__ == "__main__":
    main()
