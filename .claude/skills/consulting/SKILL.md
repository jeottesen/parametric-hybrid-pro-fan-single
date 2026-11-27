---
name: consulting
description: Use before you build on an assumption outside your own role, when you are stuck, before escalating a coding task to a stronger model, and when a supervisor assigns you work and you are unsure who owns part of it. Covers asking a team member one short question, finding who to ask, and recording the answer.
---

# Consulting a team member

A consult is one short question to the member who owns the topic. It is cheaper and more reliable than guessing, and it keeps you from quietly doing someone else's job. This is guidance: use judgment, and say in the task issue when you step outside your role anyway.

## Find who to ask
- Each team keeps a roster with a role table; its "consult them about" column says where a question goes. Read the roster for your team; do not assume who is on it.
- Draft Horses: `git show origin/v1-prompt:reference/team.md` (roster and roles); member cards in `members/` on `origin/v1-draft-horses/team`.
- Other teams: look for their `reference/team.md` or ask the supervisor where it lives.
- Can't tell who owns the topic? Ask the supervisor (one line, they route it). If the question is about the roles themselves (who should own this, is a role missing), ask HR.

## When it pays off
- You are about to rely on a fact or method outside your role: a short answer now beats a rework later.
- You are stuck. Consult the owner of the topic before anything bigger; many "hard" problems are one expert answer away.
- A coding task seems to need a stronger model. Consult first, since the stuck point is often a missing fact, not missing capability. If it still needs escalation, the supervisor decides and writes the reason in the task issue.
- A supervisor hands you work that touches another member's area: ask rather than assume, in the same breath as starting.
- Skip it when the answer is in the repo docs or a quick search; those cost less than a member.

## How, cheaply
- One question, the context they need (paths, numbers, not whole files) and the decision the answer feeds. They can then answer in a few lines.
- Starting a new agent costs about 65k tokens. If the member is already running in this session, ask them directly (`SendMessage` with their name or id). Otherwise ask the supervisor to start one from the member's card, with only your question.
- A consult is an answer, not a task. If the answer needs real work (code, a sim, a write-up), it becomes a task issue for that member.

## Record it
One comment in the task issue: the question, the answer, who gave it. If it changes the plan, mention it in the next report. That way the next person doesn't ask again.
