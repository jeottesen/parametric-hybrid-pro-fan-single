"""Where a repository keeps its results: one folder shared by every worktree, outside the working tree and invisible to git."""

import os


def git_common_dir(root: str) -> str | None:
    """The repository's shared git directory (the same from every worktree), read from the .git file or folder without running git."""
    dotgit = os.path.join(root, ".git")
    if os.path.isdir(dotgit):
        return dotgit
    try:
        with open(dotgit) as f:
            gitdir = f.read().strip().removeprefix("gitdir:").strip()
        with open(os.path.join(gitdir, "commondir")) as f:
            return os.path.abspath(os.path.join(gitdir, f.read().strip()))
    except OSError:
        return None


def default_root(root: str) -> str:
    """<git common dir>/artifacts, shared by all worktrees (no copy, symlink or ignore rule needed), else <repo>/.artifacts when there is no git."""
    common = git_common_dir(root)
    return os.path.join(common, "artifacts") if common else os.path.join(root, ".artifacts")
