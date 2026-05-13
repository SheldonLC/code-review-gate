from __future__ import annotations

import argparse
from pathlib import Path

from _review_common import (
    build_compare_context,
    classify_review_effort,
    find_latest_impact_dir,
    json_dump,
    load_policy,
    make_serializable,
    next_round_dir,
    normalize_review_date,
    parse_args_common,
    parse_impact_dir,
    seed_review_result,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Collect code review context and seed review JSON artifacts.")
    parse_args_common(parser)
    parser.add_argument("--author-name", required=True, help="Author name for the review metadata.")
    parser.add_argument("--review-date", default=None, help="Review date in YYYY-MM-DD or YYYYMMDD format.")
    parser.add_argument("--story-id", required=True, help="User story or case reference.")
    parser.add_argument("--requirement-source", required=True, help="Requirement file, URL, or free-text reference.")
    parser.add_argument("--base-ref", required=True, help="Git base ref used for compare and validation.")
    parser.add_argument("--impact-dir", default=None, help="Optional explicit legacy-impact-audit directory.")
    parser.add_argument("--review-dir", default=None, help="Optional explicit review round directory.")
    parser.add_argument("--changed-file", action="append", default=None, help="Optional changed file override.")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    workspace = Path(args.workspace).resolve()
    policy = load_policy(workspace, args.policy)
    review_date_iso, review_date_compact = normalize_review_date(args.review_date)

    if args.review_dir:
        review_dir = Path(args.review_dir).resolve()
        review_dir.mkdir(parents=True, exist_ok=True)
    else:
        review_dir = next_round_dir(workspace, policy, review_date_compact)

    impact_dir = Path(args.impact_dir).resolve() if args.impact_dir else find_latest_impact_dir(workspace)
    impact = parse_impact_dir(impact_dir)
    compare = build_compare_context(workspace, args.base_ref, args.changed_file)

    context = {
        "workspace": str(workspace),
        "review_dir": str(review_dir),
        "author_name": args.author_name,
        "review_date": review_date_iso,
        "review_date_compact": review_date_compact,
        "story_id": args.story_id,
        "requirement_source": args.requirement_source,
        "base_ref": args.base_ref,
        "legacy_impact": impact,
        "compare": compare,
    }
    context["review_effort"] = classify_review_effort(context)

    result = seed_review_result(context, policy)

    json_dump(review_dir / "review-context.json", make_serializable(context))
    json_dump(review_dir / "review-result.json", make_serializable(result))
    print(review_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
