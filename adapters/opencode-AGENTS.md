# Code Review Gate Adapter

For review tasks, use the canonical workspace review pack:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Review rules:

- scale effort by impact
- reuse `legacy-impact-audit` evidence when present
- in legacy projects, prefer existing similar structure and shared utilities
- require requirement mapping and logical-block change comments
- emit review artifacts under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- never mark the review complete while any hard gate is `BLOCK`
