## Summary
<!-- What this PR does and why, in two or three sentences. -->

## Status (agents: keep this current, it is how a lost session is resumed)
**Branch / worktree:** `<branch>` in `worktrees/<repo>-<name>`
**Where it stopped:** <!-- the last thing done and the very next step -->

- [ ] item done
- [ ] (next) item still to do
<!-- Mark follow-ups that are out of scope for this PR with "(follow-up)". Update with `gh api -X PATCH repos/<owner>/<repo>/pulls/<n> -F body=@file` (`gh pr edit` can fail on a Projects GraphQL error). -->

## Close-out (before asking for the merge)
- [ ] `mise run check` passes (or it already failed and is no worse: say what)
- [ ] `mise run audit` passes
- [ ] Public APIs or docstrings changed: `mise run docs` regenerates cleanly
- [ ] Each behaviour change or bug fix has a test (the regression test came first)
- [ ] Non-obvious choices have their why in an inline comment or the commit message
- [ ] the test count in `tests/README.md` is current, and plans or open questions this PR changes are updated in their issues
- [ ] Findings from the not-yet-enforced checks (`mise run debt:lint`, `debt:types`) in the touched code are fixed, or listed above
- [ ] Unfinished work is listed above as (next) or (follow-up), nothing is left only in the chat

## After the merge (the owner says the task is finished)
- [ ] `git -C repos/<repo> pull --ff-only`
- [ ] Remove the worktree and the local branch; delete the remote branch
- [ ] Update the memory note of the project
