# Code Review Gate Adapter

When performing code review, use the workspace review pack:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Required inputs:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Required outputs:

- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-result.json`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-context.json`

Do not mark the task done until all hard gates pass.
