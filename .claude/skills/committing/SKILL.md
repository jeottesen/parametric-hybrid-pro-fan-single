---
name: committing
description: Use only when your task explicitly tells you to commit (and push) changes in a worktree of this repo: staging exactly the given paths, committing with the pre-commit check, verifying the result, pushing, and reporting. Never commit on your own initiative.
---

# Committing and pushing

The pre-commit hook runs `mise run check` (3-5 minutes). The agent that asked you to commit is not blocked while you wait; report back when done.

## Steps
1. `cd` into the worktree you were given. `git status --short` and confirm the branch.
2. Stage exactly the paths you were given (`git add -- <paths>`, `git rm` for deletions). Never `git add -A` over the repo root, and never stage `data/` model files, `.pixi/`, results or anything untracked you were not told about.
3. `git diff --cached --stat`: it must show only the intended files. If not, stop and report.
4. Commit with the message you were given, through a heredoc, ending with the attribution line you were given. Let the hook run to the end; it prints `ALL TESTS PASSED` and `figure check: 0 problem(s)` on success.
5. Verify: `git log --oneline -1`, `git ls-tree -r HEAD | wc -l` (never 0), `git diff --stat HEAD~1 HEAD` (only the intended files).
6. Push: `git -c credential.helper='!f() { echo username=jeottesen; echo password=$(gh auth token); }; f' push origin <branch>` (`-u` for a new branch); retry network errors up to 3 times with a short wait.

## Never
- `SKIP_HOOKS=1`, `--no-verify`, `--force`, `--force-with-lease`, `git reset --hard`, history rewrites.
- Delete `.git/.../index.lock`: another commit may still be running its hook. Wait, then report if it stays.
- Retry a failed hook by skipping it. If the check fails, leave the changes staged and report.

## Report (short)
Commit hash and subject; files changed (count); the check result lines (or the failing suite and its first error lines); the push result (`old..new branch`).
