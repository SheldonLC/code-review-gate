from __future__ import annotations

import argparse
from pathlib import Path

from _review_common import (
    COMMENTABLE_SUFFIXES,
    git_context,
    json_dump,
    json_load,
    load_policy,
    parse_args_common,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate code review artifacts and hard gates.")
    parse_args_common(parser)
    parser.add_argument("--review-dir", required=True, help="Review round directory containing generated artifacts.")
    return parser


def validate_required_files(review_dir: Path, policy: dict) -> list[str]:
    missing = []
    for name in policy.get("output", {}).get("required_files", []):
        if not (review_dir / name).exists():
            missing.append(name)
    return missing


def validate_required_inputs(context: dict, policy: dict) -> list[str]:
    missing = []
    for key in policy.get("inputs", {}).get("required", []):
        if not context.get(key):
            missing.append(key)
    return missing


def validate_requirement_mapping(result: dict) -> list[str]:
    errors = []
    mappings = result.get("requirement_mapping", [])
    if not mappings:
        return ["No requirement_mapping entries recorded."]
    for index, item in enumerate(mappings, start=1):
        if not item.get("requirement"):
            errors.append(f"Mapping #{index} is missing requirement.")
        if not item.get("files"):
            errors.append(f"Mapping #{index} is missing files.")
        if not item.get("change_summary"):
            errors.append(f"Mapping #{index} is missing change_summary.")
    return errors


def validate_change_comments(workspace: Path, context: dict) -> dict:
    compare = context.get("compare") or context.get("git") or {}
    base_ref = context.get("base_ref")
    story_id = str(context.get("story_id") or "")
    files = compare.get("changed_files") or []
    results = []
    overall_pass = True

    refreshed_compare = compare
    if compare.get("provider") == "git" and base_ref:
        refreshed_compare = build_compare_context(workspace, base_ref, files)
    excerpts = refreshed_compare.get("diff_excerpt_by_file") or {}

    for file_path in files:
        suffix = Path(file_path).suffix.lower()
        if suffix not in COMMENTABLE_SUFFIXES:
            continue
        absolute = workspace / file_path
        if not absolute.exists():
            continue
        diff_excerpt = excerpts.get(file_path, "")
        if "\n+" not in diff_excerpt and not diff_excerpt.startswith("+"):
            continue
        content = absolute.read_text(encoding="utf-8", errors="replace")
        labels = [
            "Author:",
            "On:",
            "UserStory or Case Reference:",
            "Purpose:",
        ]
        missing_labels = [label for label in labels if label not in content]
        story_present = story_id in content if story_id else False
        file_pass = not missing_labels and story_present
        if not file_pass:
            overall_pass = False
        results.append(
            {
                "file": file_path,
                "status": "PASS" if file_pass else "BLOCK",
                "missing_labels": missing_labels,
                "story_id_present": story_present,
            }
        )

    details = "All inspected files contain the required change comment markers."
    if not overall_pass:
        details = "One or more changed files are missing the required change comment markers."
    if not results:
        details = "No commentable changed files with added diff hunks were found for heuristic validation."

    return {
        "status": "PASS" if overall_pass else "BLOCK",
        "details": details,
        "files_checked": results,
    }


def main() -> int:
    args = build_parser().parse_args()
    workspace = Path(args.workspace).resolve()
    policy = load_policy(workspace, args.policy)
    review_dir = Path(args.review_dir).resolve()
    context = json_load(review_dir / "review-context.json", {})
    result = json_load(review_dir / "review-result.json", {})
    if not context or not result:
        raise SystemExit("review-context.json and review-result.json are required")

    failures = []
    missing_files = validate_required_files(review_dir, policy)
    if missing_files:
        failures.extend(f"Missing required artifact: {name}" for name in missing_files)

    missing_inputs = validate_required_inputs(context, policy)
    if missing_inputs:
        failures.extend(f"Missing required input: {name}" for name in missing_inputs)

    blocked = [gate.get("id") for gate in result.get("gates", []) if gate.get("status") != "PASS"]
    if blocked:
        failures.append("Blocked hard gates: " + ", ".join(blocked))

    mapping_errors = validate_requirement_mapping(result)
    failures.extend(mapping_errors)

    comment_check = validate_change_comments(workspace, context)
    result["change_comment_check"] = comment_check
    if comment_check.get("status") != "PASS":
        failures.append(comment_check.get("details", "Change comment validation failed."))

    validation = {
        "review_dir": str(review_dir),
        "passed": not failures,
        "failures": failures,
        "blocked_gates": blocked,
        "change_comment_check": comment_check,
    }
    json_dump(review_dir / "validation-result.json", validation)
    json_dump(review_dir / "review-result.json", result)

    if failures:
        for item in failures:
            print(item)
        return 1

    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
