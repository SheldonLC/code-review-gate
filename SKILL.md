---
name: code-review-gate
description: Impact-aware code review workflow for enterprise and legacy repositories. Use when the task is to review a code change, enforce hard review gates, map code changes to requirements, generate workspace review artifacts, or compare a change set against a baseline. Reuse legacy-impact-audit results when available and prefer existing shared utilities and similar patterns in legacy projects.
---

# Code Review Gate

## Purpose

Run a consistent code review workflow that:

- scales review effort by impact
- reuses `legacy-impact-audit` results when available
- enforces eight hard gates before completion
- checks for reuse of existing shared utilities and legacy patterns
- generates review artifacts under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`

## Trigger Scope

Use this skill when the user asks to:

- review code changes
- prepare a review package for handoff or approval
- compare a change set against a baseline
- enforce review standards before marking work done

If the code change itself is still being implemented, run the repository's required pre-change workflow first. In legacy and shared-code repositories, that usually includes plan-first behavior and `legacy-impact-audit` before editing.

## Required Inputs

Collect these before finalizing the review:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

If one is missing, report it explicitly and block completion under the traceability gate.

`base_ref` is generic: it may be a git branch, an SVN revision, a patch baseline, or another compare anchor.

## Output Location

All review outputs must stay in the current workspace:

- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`

Increment `seq` for the same date in the same workspace. Do not overwrite a previous round.

Required outputs:

- `review-report.html`
- `review-report.docx`
- `code-compare.html`
- `code-compare.docx`
- `review-result.json`
- `review-context.json`

## Workflow

1. Collect review context:
   - changed files
   - base ref and compare target
   - requirement source
   - author metadata
   - compare provider and diff evidence
2. Reuse `legacy-impact-audit` results if present and relevant.
3. Classify review effort using `review-policy.yaml`.
4. For legacy code, inspect similar implementations before judging the diff:
   - same file or class
   - same package or module
   - shared utility or base service path
5. Evaluate the eight hard gates.
6. Generate the review report and compare report.
7. Do not mark the task done until every hard gate passes.

## Eight Hard Gates

Use the exact gate set from `references/review-gates.md`:

1. Functionality
2. Security design issue
3. Side-check
4. Regression impact
5. Fallback
6. Hardcode
7. Redundant code
8. Traceability requirement mapping

The completion rule is strict:

- `PASS`: the gate is fully cleared
- `BLOCK`: the gate is not cleared

If any gate is `BLOCK`, the review is not complete.

## Legacy Review Rules

When the change is in a legacy project:

- prefer existing similar code structure over inventing a new pattern
- flag duplicate helpers when a shared util already exists
- flag new DAO or service paths when a base/common path already covers the need
- treat shared service, API, query, DTO, cache, and workflow changes as higher review effort

Read `references/legacy-review-patterns.md` when the change is in a legacy or shared codebase.

## Required Change Comment Format

For each changed logical block, verify this comment format exists or is intentionally excluded by repo convention:

```text
Author: {name}
On: {date}
UserStory or Case Reference: {Story Id}
Purpose: {purpose of the change and mapped requirement}
```

Do not require one comment per line. Judge by logical block.

## Enforcement Modes

The default is skill-level enforcement only. CI is optional.

- `skill_only`
- `local_validator`
- `ci`

Even in `skill_only`, never mark the task done when:

- any hard gate is `BLOCK`
- required change comments are missing
- requirement mapping is incomplete
- required output artifacts are missing

## Adapter Model

The canonical policy lives in this workspace pack. User-profile agent files should be thin adapters only.

Staged adapter drafts live in `adapters/` and are intended for:

- `%USERPROFILE%\.copilot\copilot-instructions.md`
- `%USERPROFILE%\.claude\CLAUDE.md`
- `%USERPROFILE%\.config\opencode\AGENTS.md`
- `%USERPROFILE%\.gemini\GEMINI.md`
- `%USERPROFILE%\.codex\AGENTS.md`

## References

- `review-policy.yaml`
- `references/review-gates.md`
- `references/legacy-review-patterns.md`
- `references/example-usage.md`
- `portable/install-kit.py`
- `scripts/collect_review_context.py`
- `scripts/build_review_report.py`
- `scripts/build_compare_report.py`
- `scripts/validate_review_gates.py`
