# Review Gates

Use these eight gates exactly. A review cannot complete until all are `PASS`.

## 1. Functionality

Check whether the change actually implements the intended requirement.

Block when:

- requirement behavior is incomplete
- logic contradicts the requirement
- success path or error path is broken

## 2. Security Design Issue

Check for security flaws and design weaknesses.

Block when:

- sensitive data is exposed
- permissions or tenant boundaries are weakened
- validation or escaping is missing where needed
- design adds unsafe trust assumptions

## 3. Side-Check

Check adjacent assumptions and side effects.

Block when:

- caller assumptions are now stale
- config, DTO, query, cache, or wiring impacts were ignored
- nearby paths that share the same logic were not reviewed

## 4. Regression Impact

Check blast radius and required retest scope.

Block when:

- shared callers were not assessed
- impact-audit evidence exists but was ignored
- required regression tests or manual checks are missing

## 5. Fallback

Check whether fallback behavior is necessary, safe, and unlikely to hide defects.

Block when:

- fallback is unnecessary and adds avoidable behavior branches
- fallback hides real defects
- fallback can silently preserve a wrong result or stale result instead of failing clearly
- fallback silently changes the business result
- multiple fallback layers create ambiguity

## 6. Hardcode

Check for hardcoded values, paths, or rules that should come from config, source of truth, or shared constants.

Block when:

- business values are embedded without justification
- environment-specific values are hardcoded
- existing shared config or constants were bypassed

## 7. Redundant Code

Check for duplicate logic, over-fallback, and missed reuse.

Block when:

- a shared util already solves the problem
- the change duplicates an existing pattern without reason
- new helper layers recreate base/common behavior

## 8. Traceability Requirement Mapping

Check code-to-requirement traceability and required comments.

Block when:

- the story or case reference is missing
- requirement mapping is missing or vague
- required logical-block comments are absent
- the compare report cannot explain which requirement each code change serves
