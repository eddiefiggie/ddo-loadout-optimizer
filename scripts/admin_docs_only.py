"""Classify the tested PR merge tree against its base. Print 'full' on uncertainty."""
import re
import subprocess
import sys


def classify(base, head):
    if not all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha in (base, head)):
        return "full"
    diff = subprocess.run(
        ["git", "diff", "--no-renames", "--name-only", "-z", base, head, "--"],
        capture_output=True,
    )
    if diff.returncode or not diff.stdout.endswith(b"\0"):
        return "full"
    paths = diff.stdout[:-1].split(b"\0")
    for path in paths:
        if path != b"AGENTS.md" and not re.fullmatch(
            rb"\.agents/skills/[a-z0-9_-]+/SKILL\.md", path
        ):
            return "full"
    return "docs"


if __name__ == "__main__":
    print(classify(*sys.argv[1:]))
