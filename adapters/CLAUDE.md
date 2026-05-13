# Code Review Gate Adapter

When asked to review code, use the workspace review pack at:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Collect:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Completion rule:

- output `review-report.html`, `review-report.docx`, `code-compare.html`, `code-compare.docx`, `review-result.json`, and `review-context.json` under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark the task done until every hard gate in the canonical policy is `PASS`
