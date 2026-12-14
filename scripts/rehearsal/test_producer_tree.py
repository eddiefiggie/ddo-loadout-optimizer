"""Offline #1275 rehearsal of the Git identity part of a producer receipt."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path


class ProducerTreeTest(unittest.TestCase):
    def git(self, *args):
        return subprocess.check_output(
            ["git", *args], cwd=self.repo, text=True,
            env=dict(os.environ, GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                     GIT_AUTHOR_EMAIL="fixture@example.invalid",
                     GIT_COMMITTER_EMAIL="fixture@example.invalid"),
        ).strip()

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name)
        self.git("init", "-q")
        (self.repo / "base").write_text("base\n")
        self.git("add", "base")
        self.base = self.git("commit-tree", self.git("write-tree"), "-m", "base")
        (self.repo / "candidate").write_text("candidate\n")
        self.git("add", "candidate")
        self.head = self.git("commit-tree", self.git("write-tree"), "-p", self.base, "-m", "head")
        self.tree = self.git("merge-tree", "--write-tree", self.base, self.head)
        self.merge = self.git("commit-tree", self.tree, "-p", self.base, "-p", self.head, "-m", "tested")
        self.squash = self.git("commit-tree", self.tree, "-p", self.base, "-m", "detached rehearsal")

    def matches(self, tested, reviewed, base, receipt_tree, squash):
        def identity(commit):
            return self.git("show", "-s", "--format=%T %P", commit).split()
        return (identity(tested) == [receipt_tree, base, reviewed]
                and identity(squash) == [receipt_tree, base])

    def test_distinct_commits_match_without_moving_a_ref(self):
        self.assertEqual(len({self.head, self.merge, self.squash}), 3)
        self.assertTrue(self.matches(self.merge, self.head, self.base, self.tree, self.squash))
        self.assertEqual(self.git("for-each-ref"), "")

    def test_wrong_checkout_review_base_tree_or_parent_fails(self):
        base_tree = self.git("rev-parse", self.base + "^{tree}")
        other_tree = self.git("commit-tree", base_tree, "-p", self.base, "-m", "wrong content")
        wrong_parent = self.git("commit-tree", self.tree, "-p", self.head, "-m", "wrong parent")
        for args in [
            (self.head, self.head, self.base, self.tree, self.squash),
            (self.merge, self.base, self.base, self.tree, self.squash),
            (self.merge, self.head, self.head, self.tree, self.squash),
            (self.merge, self.head, self.base, base_tree, self.squash),
            (self.merge, self.head, self.base, self.tree, other_tree),
            (self.merge, self.head, self.base, self.tree, wrong_parent),
            (self.merge, self.head, self.base, self.tree, self.merge),
        ]:
            with self.subTest(args=args):
                self.assertFalse(self.matches(*args))


if __name__ == "__main__":
    unittest.main()
