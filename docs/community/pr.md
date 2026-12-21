# Make first contributions easier to claim and verify

> Historical draft. The [published issue index](../first-contributions.md) reflects the completed rollout.

## Purpose

Help new contributors find unfinished work after the onboarding changes in #13. The review covers issues #2 through #11. This PR does not close or publish issues.

## Changes

- Send both README task links directly to the first-contribution index. Allow immediate starts on unclaimed small tasks after a comment. Keep design and security discussions separate.
- Document the ten issue decisions, local evidence and eight English drafts. Four drafts replace existing descriptions. Four propose new work.
- Reserve community deliverables for contributors and outline a two-week follow-up plan. No runtime, authorization, schema, release or dependency changes.

## Evidence

- `uv sync --locked`, `uv run --locked python tools/ci.py` and `uv run --locked python tools/ci.py --m2` passed locally with 195 tests, reference and runtime 24/24 each, inventory 3/3 and the M2 protocol comparison 6/6.
- `uv run --locked python tools/tour/check_english.py` passed. The [local observations](evidence.md) include the REST trial and eleven paired discovery inputs.
- Codex assisted with investigation, writing and local verification. Human review is pending. No independent first-time user study, fresh third-party model run or hosted CI result is claimed.

## Rollout and rollback

Review the [triage decisions](triage.md) before separately authorizing any GitHub changes. Confirm active claims again before publication. To roll back, revert only the contribution documentation, task links, protection instructions and this review's status entry. Preserve unrelated local notes.
