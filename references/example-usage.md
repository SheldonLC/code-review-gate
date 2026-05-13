# Example Usage

This example is fictional. It is not derived from any real project or repository.

## Scenario

Repository: `acme-orders-service`

Requested change:

- add a guard so cancelled orders cannot re-enter the shipment workflow
- reuse the existing order-state helper instead of adding a parallel status check
- document the change with the required comment format

Requirement reference:

- `STORY-4821`
- "Cancelled orders must not proceed to shipment creation. Attempts should fail fast with a clear domain error."

Baseline:

- `origin/main` or another approved comparison anchor

Author metadata:

- `author_name=Jordan Lee`
- `review_date=2026-05-12`

## Example Flow

1. Collect context:

```text
python ai/code-review-gate/scripts/collect_review_context.py \
  --workspace . \
  --author-name "Jordan Lee" \
  --review-date 2026-05-12 \
  --story-id STORY-4821 \
  --requirement-source "docs/requirements/story-4821.md" \
  --base-ref origin/main
```

2. Reviewer fills `review-result.json`:

- mark `Functionality` as `PASS` if the workflow correctly blocks cancelled orders
- mark `Redundant code` as `BLOCK` if the diff adds a new helper while `OrderStateUtil` already covers the check
- mark `Traceability requirement mapping` as `BLOCK` until the changed logical block includes:

```text
Author: Jordan Lee
On: 2026-05-12
UserStory or Case Reference: STORY-4821
Purpose: Prevent cancelled orders from entering shipment creation and map the change to STORY-4821 requirement 1.
```

3. Generate artifacts:

```text
python ai/code-review-gate/scripts/build_review_report.py --workspace . --review-dir CODE_REVIEW/20260512_ROUND_01
python ai/code-review-gate/scripts/build_compare_report.py --workspace . --review-dir CODE_REVIEW/20260512_ROUND_01
```

4. Validate gates:

```text
python ai/code-review-gate/scripts/validate_review_gates.py --workspace . --review-dir CODE_REVIEW/20260512_ROUND_01
```

## Expected Review Focus

- `Functionality`: shipment creation must stop for cancelled orders
- `Regression impact`: inspect other shipment entry points and order-state callers
- `Fallback`: reject any silent fallback that downgrades the domain error
- `Redundant code`: prefer `OrderStateUtil` over duplicate inline checks
- `Traceability requirement mapping`: every changed logical block maps back to `STORY-4821`

## Expected Output Location

- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-result.json`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-context.json`
