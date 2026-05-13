# Code Review Gate Adapter

Use the canonical review pack in the current workspace for all code review tasks:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Review expectations:

- determine review effort from impact
- reuse `legacy-impact-audit` artifacts when available
- follow legacy project structure and shared utility reuse rules
- require requirement mapping for each code change area
- require logical-block change comments using the canonical format
- write outputs under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark completion while any hard gate remains `BLOCK`
