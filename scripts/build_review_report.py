from __future__ import annotations

import argparse
import html
from pathlib import Path

from _review_common import (
    html_page,
    json_dump,
    json_load,
    load_policy,
    make_serializable,
    parse_args_common,
    render_docx,
    render_key_value_table,
    render_list,
    update_completion,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate review-report HTML and DOCX from review JSON artifacts.")
    parse_args_common(parser)
    parser.add_argument("--review-dir", required=True, help="Review round directory containing review JSON artifacts.")
    return parser


def gate_table(result: dict) -> str:
    rows = []
    for gate in result.get("gates", []):
        css = "pass" if gate.get("status") == "PASS" else "block"
        findings = gate.get("findings") or []
        finding_text = "<br/>".join(html.escape(str(item)) for item in findings) if findings else ""
        rows.append(
            "<tr>"
            f"<td>{html.escape(gate.get('label', gate.get('id', '')))}</td>"
            f"<td class=\"{css}\">{html.escape(gate.get('status', 'BLOCK'))}</td>"
            f"<td>{html.escape(gate.get('summary', ''))}</td>"
            f"<td>{finding_text}</td>"
            "</tr>"
        )
    return (
        "<table><tr><th>Gate</th><th>Status</th><th>Summary</th><th>Findings</th></tr>"
        + "".join(rows)
        + "</table>"
    )


def mapping_table(mappings: list[dict]) -> str:
    if not mappings:
        return "<p class=\"muted\">No requirement mapping entries provided yet.</p>"
    rows = []
    for item in mappings:
        rows.append(
            "<tr>"
            f"<td>{html.escape(str(item.get('requirement', '')))}</td>"
            f"<td>{html.escape(', '.join(item.get('files', [])))}</td>"
            f"<td>{html.escape(str(item.get('logical_block', '')))}</td>"
            f"<td>{html.escape(str(item.get('change_summary', '')))}</td>"
            "</tr>"
        )
    return (
        "<table><tr><th>Requirement</th><th>Files</th><th>Logical Block</th><th>Change Summary</th></tr>"
        + "".join(rows)
        + "</table>"
    )


def main() -> int:
    args = build_parser().parse_args()
    workspace = Path(args.workspace).resolve()
    _policy = load_policy(workspace, args.policy)
    review_dir = Path(args.review_dir).resolve()
    context = json_load(review_dir / "review-context.json", {})
    result = json_load(review_dir / "review-result.json", {})
    if not context or not result:
        raise SystemExit("review-context.json and review-result.json are required")

    result = update_completion(result)
    json_dump(review_dir / "review-result.json", make_serializable(result))

    effort = result.get("review_effort") or context.get("review_effort") or {}
    metadata_table = render_key_value_table(
        [
            ("Workspace", context.get("workspace")),
            ("Review directory", context.get("review_dir")),
            ("Author", context.get("author_name")),
            ("Review date", context.get("review_date")),
            ("Story ID", context.get("story_id")),
            ("Requirement source", context.get("requirement_source")),
            ("Base ref", context.get("base_ref")),
            ("Review effort", effort.get("id")),
        ]
    )
    effort_list = render_list([str(item) for item in effort.get("reasons", [])])
    findings = [str(item) for item in result.get("findings", [])]
    similar_refs = [str(item) for item in result.get("similar_references", [])]
    regression_scope = result.get("regression_scope") or {}
    impact = context.get("legacy_impact") or {}
    completion = result.get("completion") or {}
    comment_check = result.get("change_comment_check") or {}

    body = f"""
<h1>Code Review Report</h1>
<h2>Summary</h2>
{metadata_table}
<h2>Review Effort</h2>
<p><strong>{html.escape(str(effort.get('label', 'Unspecified')))}</strong></p>
{effort_list}
<h2>Hard Gates</h2>
{gate_table(result)}
<h2>Requirement Mapping</h2>
{mapping_table(result.get('requirement_mapping', []))}
<h2>Top-Level Findings</h2>
{render_list(findings)}
<h2>Similar References</h2>
{render_list(similar_refs)}
<h2>Regression Scope</h2>
<h3>Tests</h3>
{render_list([str(item) for item in regression_scope.get('tests', [])])}
<h3>Manual Checks</h3>
{render_list([str(item) for item in regression_scope.get('manual_checks', [])])}
<h2>Legacy Impact</h2>
{render_key_value_table([
    ('Impact dir', impact.get('path')),
    ('Gate', impact.get('gate_status')),
    ('Raw matches', impact.get('raw_matches')),
    ('Filtered matches', impact.get('filtered_matches')),
    ('Candidate files', impact.get('candidate_files')),
    ('Cache status', impact.get('cache_status')),
])}
<h2>Change Comment Check</h2>
{render_key_value_table([
    ('Status', comment_check.get('status')),
    ('Details', comment_check.get('details')),
])}
<h2>Completion</h2>
{render_key_value_table([
    ('Allowed', completion.get('allowed')),
    ('Blocked gates', ', '.join(completion.get('blocked_gates', []))),
    ('Reason', completion.get('reason')),
])}
"""

    html_text = html_page("Code Review Report", body)
    (review_dir / "review-report.html").write_text(html_text, encoding="utf-8")

    sections = [
        (
            "Summary",
            [
                f"Workspace: {context.get('workspace')}",
                f"Review directory: {context.get('review_dir')}",
                f"Author: {context.get('author_name')}",
                f"Review date: {context.get('review_date')}",
                f"Story ID: {context.get('story_id')}",
                f"Requirement source: {context.get('requirement_source')}",
                f"Base ref: {context.get('base_ref')}",
            ],
        ),
        ("Review Effort", [f"{effort.get('id')}: {effort.get('label')}"] + [str(item) for item in effort.get("reasons", [])]),
        (
            "Hard Gates",
            [
                f"{gate.get('label')}: {gate.get('status')} | {gate.get('summary')}"
                + (f" | Findings: {', '.join(gate.get('findings', []))}" if gate.get("findings") else "")
                for gate in result.get("gates", [])
            ],
        ),
        (
            "Requirement Mapping",
            [
                f"{item.get('requirement')} | files={', '.join(item.get('files', []))} | block={item.get('logical_block')} | {item.get('change_summary')}"
                for item in result.get("requirement_mapping", [])
            ]
            or ["No requirement mapping entries provided yet."],
        ),
        ("Top-Level Findings", findings or ["None."]),
        ("Similar References", similar_refs or ["None."]),
        (
            "Regression Scope",
            ["Tests:"] + [str(item) for item in regression_scope.get("tests", [])]
            + ["Manual Checks:"]
            + [str(item) for item in regression_scope.get("manual_checks", [])],
        ),
        (
            "Completion",
            [
                f"Allowed: {completion.get('allowed')}",
                f"Blocked gates: {', '.join(completion.get('blocked_gates', []))}",
                f"Reason: {completion.get('reason')}",
            ],
        ),
    ]
    render_docx(review_dir / "review-report.docx", "Code Review Report", sections)
    print(review_dir / "review-report.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
