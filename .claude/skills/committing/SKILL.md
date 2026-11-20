---
name: committing
description: Use only when your task explicitly tells you to commit (and push) changes in a worktree of this repo: staging exactly the given paths, committing with the pre-commit check in the background, verifying the result, pushing, and reporting. Never commit on your own initiative.
---

# Committing and pushing

The pre-commit hook runs `mise run check` and `audit` (3-5 minutes). Do not sit in it: run the commit as a background shell task (Bash `run_in_background`), keep working, and finish when you are notified. The agent that wrote the changes commits them, so the co-author line names that model.

## Steps
1. In the worktree: `git status --short`, confirm the branch.
2. Stage exactly the intended paths (`git add -- <paths>`, `git rm` for deletions). Never `git add -A` over the repo root; never stage `data/` model files, `.pixi/`, results or untracked files you did not create.
3. `git diff --cached --stat`: only the intended files, or stop.
4. Start the commit in the background, message through a heredoc, ending with the attribution line for your own model:
   `git commit -q -F - <<'EOF' > <scratch>/commit.log 2>&1; echo "exit=$?" >> <scratch>/commit.log` ... `EOF`
5. When notified: read the log tail. Success shows `ALL TESTS PASSED` and `figure check: 0 problem(s)`. On failure, leave the changes staged and report the failing suite.
6. Verify: `git log --oneline -1`, `git ls-tree -r HEAD | wc -l` (never 0), `git diff --stat HEAD~1 HEAD` (only the intended files).
7. Push: `git -c credential.helper='!f() { echo username=jeottesen; echo password=$(gh auth token); }; f' push origin <branch>` (`-u` for a new branch); retry network errors up to 3 times.

## Never
- `SKIP_HOOKS=1`, `--no-verify`, `--force`, `--force-with-lease`, `git reset --hard`, history rewrites.
- Delete `.git/.../index.lock`: a stopped or interrupted commit may still be running its hook and will write an empty commit if the lock is removed. Wait for its notification; if it never comes, report.
- Start a second commit in the same worktree while one is running.

## Report (short)
Commit hash and subject; files changed (count); the check result (or the failing suite and its first error lines); the push result (`old..new branch`).
