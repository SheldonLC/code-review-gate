from __future__ import annotations

import argparse
import html
from pathlib import Path

from _review_common import (
    html_page,
    json_load,
    load_policy,
    parse_args_common,
    render_docx,
    render_key_value_table,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate compare HTML and DOCX artifacts from review context.")
    parse_args_common(parser)
    parser.add_argument("--review-dir", required=True, help="Review round directory containing review JSON artifacts.")
    return parser


def build_file_table(diff_stats: list[dict]) -> str:
    if not diff_stats:
        return "<p class=\"muted\">No compare diff stats available.</p>"
    rows = []
    for item in diff_stats:
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(item.get('file')))}</td>"
            f"<td>{html.escape(str(item.get('added')))}</td>"
            f"<td>{html.escape(str(item.get('deleted')))}</td>"
            "</tr>"
        )
    return "<table><tr><th>File</th><th>Added</th><th>Deleted</th></tr>" + "".join(rows) + "</table>"


def build_mapping_by_file(result: dict) -> dict[str, list[str]]:
    mapping_by_file: dict[str, list[str]] = {}
    for item in result.get("requirement_mapping", []):
        requirement = str(item.get("requirement", ""))
        summary = str(item.get("change_summary", ""))
        logical_block = str(item.get("logical_block", ""))
        merged = " | ".join(part for part in [requirement, logical_block, summary] if part)
        for file_path in item.get("files", []):
            mapping_by_file.setdefault(file_path, []).append(merged)
    return mapping_by_file


def main() -> int:
    args = build_parser().parse_args()
    workspace = Path(args.workspace).resolve()
    _policy = load_policy(workspace, args.policy)
    review_dir = Path(args.review_dir).resolve()
    context = json_load(review_dir / "review-context.json", {})
    result = json_load(review_dir / "review-result.json", {})
    if not context:
        raise SystemExit("review-context.json is required")

    compare = context.get("compare") or context.get("git") or {}
    diff_stats = compare.get("diff_stats") or []
    excerpts = compare.get("diff_excerpt_by_file") or {}
    mapping_by_file = build_mapping_by_file(result or {})

    compare_meta = render_key_value_table(
        [
            ("Workspace", context.get("workspace")),
            ("Base ref", context.get("base_ref")),
            ("Compare provider", compare.get("provider")),
            ("Compare range", compare.get("compare_range")),
            ("Branch", compare.get("branch")),
            ("Head", compare.get("head")),
            ("Merge base", compare.get("merge_base")),
        ]
    )

    excerpt_sections = []
    for file_path, excerpt in excerpts.items():
        mappings = mapping_by_file.get(file_path, [])
        mapping_html = "<p class=\"muted\">No requirement mapping recorded for this file yet.</p>"
        if mappings:
            mapping_html = "<ul>" + "".join(f"<li>{html.escape(item)}</li>" for item in mappings) + "</ul>"
        excerpt_sections.append(
            f"<h3>{html.escape(file_path)}</h3>{mapping_html}<pre>{html.escape(excerpt)}</pre>"
        )

    body = f"""
<h1>Code Compare Report</h1>
<h2>Compare Metadata</h2>
{compare_meta}
<h2>Changed Files</h2>
{build_file_table(diff_stats)}
<h2>Requirement Mapping By File</h2>
{"".join(excerpt_sections) if excerpt_sections else '<p class="muted">No diff excerpts available.</p>'}
"""
    html_text = html_page("Code Compare Report", body)
    (review_dir / "code-compare.html").write_text(html_text, encoding="utf-8")

    sections = [
        (
            "Compare Metadata",
            [
                f"Workspace: {context.get('workspace')}",
                f"Base ref: {context.get('base_ref')}",
                f"Compare provider: {compare.get('provider')}",
                f"Compare range: {compare.get('compare_range')}",
                f"Branch: {compare.get('branch')}",
                f"Head: {compare.get('head')}",
                f"Merge base: {compare.get('merge_base')}",
            ],
        ),
        (
            "Changed Files",
            [f"{item.get('file')} | +{item.get('added')} -{item.get('deleted')}" for item in diff_stats] or ["No compare diff stats available."],
        ),
        (
            "Requirement Mapping By File",
            [
                f"{file_path}: {'; '.join(mapping_by_file.get(file_path, [])) or 'No requirement mapping recorded.'}"
                for file_path in excerpts.keys()
            ]
            or ["No diff excerpts available."],
        ),
        (
            "Diff Excerpts",
            [f"{file_path}\n{excerpt}" for file_path, excerpt in excerpts.items()] or ["No diff excerpts available."],
        ),
    ]
    render_docx(review_dir / "code-compare.docx", "Code Compare Report", sections)
    print(review_dir / "code-compare.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
