#!/usr/bin/env python3
"""Validate a PR stamp against its base, or a Pages candidate against the live stamp."""
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from src.build_stamp import parse_stamp, requires_stamp_bump  # noqa: E402
from tests.test_build_stamp import BUILD_RE  # noqa: E402


def _git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True)


def _stamp_at(ref):
    """`const BUILD` as of `ref`, or None when the file or the value is unreadable."""
    res = _git("show", f"{ref}:web/app.js")
    if res.returncode != 0:
        return None
    m = BUILD_RE.search(res.stdout)
    return m.group(1) if m else None


def _current_stamp():
    with open(os.path.join(ROOT, "web", "app.js"), encoding="utf-8") as fh:
        m = BUILD_RE.search(fh.read())
    return m.group(1) if m else None


def next_stamp(previous, instant):
    parsed = parse_stamp(previous)
    if parsed is None or instant.utcoffset() is None:
        raise ValueError("expected a valid prior stamp and timezone-aware release instant")
    year, month, day, counter = parsed
    prior_date = datetime(year, month, day).date()
    release_date = instant.astimezone(ZoneInfo("America/Los_Angeles")).date()
    if release_date < prior_date:
        raise ValueError("release date precedes the previous build")
    iteration = counter + 1 if release_date == prior_date else 1
    return f"{release_date:%m%d%Y}.{iteration}"


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("base", nargs="?")
    mode.add_argument("--published-app", type=Path)
    parser.add_argument("--release-ref", default="HEAD")
    args = parser.parse_args(argv[1:])
    base = args.base
    current = _current_stamp()
    if parse_stamp(current) is None:
        print(f"FAIL: web/app.js ships an unparseable stamp: {current!r}", file=sys.stderr)
        return 1

    if args.published_app:
        match = BUILD_RE.search(args.published_app.read_text(encoding="utf-8"))
        if not match:
            print("FAIL: cannot establish the published build", file=sys.stderr)
            return 2
        previous = match.group(1)
        if previous == current:
            print(f"Re-publishing existing release {current}")
            return 0
        return check_next(previous, current, datetime.now(timezone.utc))

    previous = _stamp_at(base)
    if previous is None:
        # Refuse to inspect nothing. A base we cannot read is not a pass — it is a
        # broken check reporting success, which is how a guard becomes decorative.
        print(f"FAIL: could not read web/app.js at base ref {base!r}. This check needs"
              " real history; make sure the checkout is not shallow"
              " (actions/checkout with fetch-depth: 0).", file=sys.stderr)
        return 2

    diff = _git("diff", "--name-only", f"{base}...HEAD")
    if diff.returncode != 0:
        print(f"FAIL: could not diff {base}...HEAD:\n{diff.stderr}", file=sys.stderr)
        return 2
    changed = [ln for ln in diff.stdout.splitlines() if ln.strip()]
    owed = requires_stamp_bump(changed)

    print(f"base {base[:12]} stamp {previous} -> tree stamp {current}")
    print(f"{len(changed)} changed path(s), {len(owed)} player-facing")

    if current == previous:
        if not owed:
            print("PASS: nothing player-facing changed, so the stamp owes no bump.")
            return 0
        print(f"FAIL: the stamp is unchanged at {current}, but this branch changes"
              f" player-facing files:\n  " + "\n  ".join(sorted(owed)[:10])
              + ("\n  ..." if len(owed) > 10 else "")
              + "\n\nBump web/app.js BUILD, every ?v= in web/index.html, and README's"
                " **Current build:** line together. If you took this value from a base"
                " that has since shipped it, resolve FORWARD — not to either side.",
              file=sys.stderr)
        return 1

    result = _git("show", "-s", "--format=%cI", args.release_ref)
    if result.returncode:
        print(result.stderr, file=sys.stderr)
        return 2
    return check_next(previous, current, datetime.fromisoformat(result.stdout.strip()))


def check_next(previous, current, instant):
    try:
        expected = next_stamp(previous, instant)
    except ValueError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    if current != expected:
        print(f"FAIL: previous {previous}, release instant {instant.isoformat()}, "
              f"expected {expected}, found {current}", file=sys.stderr)
        return 1
    print(f"PASS: {previous} -> {expected}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
