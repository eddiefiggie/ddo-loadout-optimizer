"""Offline PR rehearsal: plan, execute one whole-module shard, or audit its logs.

Run plan independently on the exact checkout. Run each shard on its own runner
with the same verified dataset. Only audit successful, same-attempt job logs.
"""
import argparse
import importlib
import json
from pathlib import Path
import re

import run_tests


def partition(modules, seconds, count):
    if not 1 <= count <= len(modules) or len(set(modules)) != len(modules):
        raise ValueError("invalid shard count or repeated module")
    shards = [[] for _ in range(count)]
    totals = [0] * count
    for module in sorted(modules, key=lambda m: (-seconds.get(m, 1), m)):
        index = min(range(count), key=lambda i: (totals[i], len(shards[i]), i))
        shards[index].append(module)
        totals[index] += seconds.get(module, 1)
    return [sorted(shard) for shard in shards]


def discovered_ids(modules):
    ids = []
    for name in modules:
        module = importlib.import_module(name)
        ids.extend(f"{name}.{fn}" for fn in sorted(dir(module))
                   if fn.startswith("test_") and callable(getattr(module, fn)))
    return ids


def audit(expected, logs):
    if len(expected) != len(logs):
        raise ValueError("missing or extra shard")
    seen = set()
    for ids, log in zip(expected, logs):
        passed = re.findall(r"^  PASS (\S+)$", log, re.MULTILINE)
        if (not ids or ids != passed or seen.intersection(ids)
                or len(ids) != len(set(ids))
                or not log.rstrip().endswith(f"\n{len(ids)} passed, 0 failed")):
            raise ValueError("shard receipt mismatch")
        seen.update(ids)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["plan", "run", "audit"])
    parser.add_argument("--count", type=int, required=True)
    parser.add_argument("--index", type=int)
    parser.add_argument("logs", nargs="*")
    args = parser.parse_intermixed_args()
    seconds = json.loads(Path(__file__).with_name("shard_seconds.json").read_text())
    shards = partition(list(run_tests.discover()), seconds, args.count)
    if args.command == "run":
        if args.index is None or not 0 <= args.index < len(shards):
            parser.error("supply a valid zero-based shard index")
        raise SystemExit(run_tests.run(modules=shards[args.index]))
    expected = [discovered_ids(shard) for shard in shards]
    if args.command == "audit":
        audit(expected, [Path(path).read_text() for path in args.logs])
    else:
        print(json.dumps(expected, indent=2))
