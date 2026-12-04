"""Artifact root tests (stdlib only; run under scripts/py): one folder shared by every worktree, and the tests' own root."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from helpers import *  # noqa: E402  (must come before the repo imports below)
import shutil
import tempfile

from geom import paths as PA


class TestArtifactRoot(unittest.TestCase):
    """Where results live: one folder shared by every worktree, outside the working tree. Would have caught: results copied between worktrees, tests overwriting real runs."""

    def setUp(self):
        self.t = tempfile.mkdtemp()
        from geom import artroot

        self.artroot = artroot

    def tearDown(self):
        shutil.rmtree(self.t, ignore_errors=True)

    def worktree(self, name):
        common = os.path.join(self.t, "repo", ".git")
        gitdir = os.path.join(common, "worktrees", name)
        os.makedirs(gitdir, exist_ok=True)
        with open(os.path.join(gitdir, "commondir"), "w") as f:
            f.write("../..\n")
        root = os.path.join(self.t, "worktrees", name)
        os.makedirs(root, exist_ok=True)
        with open(os.path.join(root, ".git"), "w") as f:
            f.write("gitdir: %s\n" % gitdir)
        return root, common

    def test_plain_repository_uses_its_git_folder(self):
        root = os.path.join(self.t, "plain")
        os.makedirs(os.path.join(root, ".git"))
        self.assertEqual(self.artroot.default_root(root), os.path.join(root, ".git", "artifacts"))

    def test_every_worktree_shares_one_root(self):
        a, common = self.worktree("a")
        b, _ = self.worktree("b")
        self.assertEqual(self.artroot.default_root(a), self.artroot.default_root(b))
        self.assertEqual(self.artroot.default_root(a), os.path.join(common, "artifacts"))

    def test_without_git_the_root_is_beside_the_code(self):
        root = os.path.join(self.t, "tarball")
        os.makedirs(root)
        self.assertEqual(self.artroot.default_root(root), os.path.join(root, ".artifacts"))

    def test_the_tests_run_in_their_own_root(self):
        self.assertTrue(PA.OUT.endswith(os.path.join("artifacts", "tests")), PA.OUT)


if __name__ == "__main__":
    unittest.main()
