from shard_rehearsal import audit, partition
from unittest import TestCase


def test_shard_plan_is_disjoint_complete_and_stable_with_unknown_modules():
    names = ["test_x", "test_x_extra", "test_new", "test_a"]
    plan = partition(names, {"test_x": 10}, 3)
    assert plan == partition(list(reversed(names)), {"test_x": 10}, 3)
    assert sorted(m for shard in plan for m in shard) == sorted(names)
    assert all(plan)
    with TestCase().assertRaises(ValueError):
        partition(names + names, {}, 3)


def test_shard_receipts_require_exact_successful_ids():
    ids = [["a.test_one"], ["b.test_two"]]
    logs = [f"  PASS {row[0]}\n\n1 passed, 0 failed\n" for row in ids]
    audit(ids, logs)
    for bad in [logs[:1], logs[::-1], [logs[0], logs[0]], [logs[0] * 2, logs[1]],
                [logs[0], "  PASS b.test_two\n"], [logs[0], logs[1].replace("0 failed", "1 failed")]]:
        with TestCase().assertRaises(ValueError):
            audit(ids, bad)
