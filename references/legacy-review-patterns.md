# Legacy Review Patterns

Use this reference when reviewing code in large shared or legacy repositories.

## Review Posture

- Prefer matching established code structure over introducing a cleaner but foreign pattern.
- Reuse shared utility, base service, and common retrieval paths before accepting new helpers.
- Treat shared boundary changes as blast-radius work, not local refactors.

## Similarity Search Order

When assessing whether the change is aligned with existing practice, look in this order:

1. Same class
2. Same package
3. Same module
4. Shared utility or base/common service path

## High-Risk Legacy Change Types

Escalate review effort when the diff touches:

- shared services
- public APIs
- DTO or JSON contracts
- DAO or query behavior
- cache dispatch
- workflow logic
- financial or approval logic

## Reuse Expectations

Flag the change under the redundant-code gate when:

- a shared util already provides the same result
- a new DAO path bypasses an established base/common retrieval path
- a parallel helper duplicates behavior that should stay centralized

## Impact-Audit Usage

If `legacy-impact-audit` results exist:

- use the blast radius to set review effort
- use caller evidence to drive regression-impact review
- report residual uncertainty explicitly when dynamic dispatch or runtime wiring may hide dependencies
