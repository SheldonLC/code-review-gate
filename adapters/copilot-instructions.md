# Code Review Gate Adapter

When reviewing a code change, load the canonical review policy from the current workspace:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Required inputs:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Required behavior:

- determine review effort from impact
- reuse `legacy-impact-audit` results when available
- prefer existing similar code structure and shared utilities in legacy projects
- generate outputs under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark the task done until all 8 hard gates pass
