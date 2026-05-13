from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import subprocess
import zipfile
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover - optional dependency
    yaml = None

DEFAULT_POLICY: dict[str, Any] = {
    "policy_name": "code-review-gate",
    "version": 0.1,
    "output": {
        "root_dir": "./CODE_REVIEW",
        "round_dir_pattern": "{YYYYMMDD}_ROUND_{seq:02d}",
        "required_files": [
            "review-report.html",
            "review-report.docx",
            "code-compare.html",
            "code-compare.docx",
            "review-result.json",
            "review-context.json",
        ],
    },
    "inputs": {
        "required": [
            "author_name",
            "review_date",
            "story_id",
            "requirement_source",
            "base_ref",
        ]
    },
    "enforcement": {
        "mode": "skill_only",
        "require_impact_audit_when_available": True,
        "require_change_comments": True,
        "require_requirement_mapping": True,
        "require_compare_report": True,
        "require_review_report": True,
        "allow_mark_done_only_when_all_gates_pass": True,
    },
    "gates": [
        {"id": "functionality", "label": "Functionality", "status_values": ["PASS", "BLOCK"]},
        {"id": "security_design", "label": "Security design issue", "status_values": ["PASS", "BLOCK"]},
        {"id": "side_check", "label": "Side-check", "status_values": ["PASS", "BLOCK"]},
        {"id": "regression_impact", "label": "Regression impact", "status_values": ["PASS", "BLOCK"]},
        {"id": "fallback_quality", "label": "Fallback", "status_values": ["PASS", "BLOCK"]},
        {"id": "hardcode_config", "label": "Hardcode", "status_values": ["PASS", "BLOCK"]},
        {"id": "reuse_redundancy", "label": "Redundant code", "status_values": ["PASS", "BLOCK"]},
        {"id": "traceability_mapping", "label": "Traceability requirement mapping", "status_values": ["PASS", "BLOCK"]},
    ],
}

COMMENTABLE_SUFFIXES = {
    ".java",
    ".kt",
    ".groovy",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".py",
    ".cs",
    ".go",
    ".rb",
    ".php",
    ".scala",
    ".xml",
    ".xsd",
    ".sql",
    ".properties",
    ".yaml",
    ".yml",
}


def json_dump(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def json_load(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_review_date(review_date: str | None) -> tuple[str, str]:
    if not review_date:
        current = dt.date.today()
    else:
        cleaned = review_date.strip()
        for fmt in ("%Y-%m-%d", "%Y%m%d", "%Y/%m/%d"):
            try:
                current = dt.datetime.strptime(cleaned, fmt).date()
                break
            except ValueError:
                continue
        else:
            raise ValueError(f"Unsupported review date format: {review_date}")
    return current.isoformat(), current.strftime("%Y%m%d")


def load_policy(workspace: Path, policy_path: str | None = None) -> dict[str, Any]:
    candidate = Path(policy_path).resolve() if policy_path else workspace / "ai" / "code-review-gate" / "review-policy.yaml"
    if candidate.exists() and yaml is not None:
        with candidate.open("r", encoding="utf-8") as handle:
            loaded = yaml.safe_load(handle)
        if isinstance(loaded, dict):
            return loaded
    return json.loads(json.dumps(DEFAULT_POLICY))


def resolve_output_root(workspace: Path, policy: dict[str, Any]) -> Path:
    root_dir = str(policy.get("output", {}).get("root_dir", "./CODE_REVIEW"))
    root_dir = root_dir[2:] if root_dir.startswith("./") else root_dir
    return (workspace / root_dir).resolve()


def next_round_dir(workspace: Path, policy: dict[str, Any], yyyymmdd: str) -> Path:
    root = resolve_output_root(workspace, policy)
    root.mkdir(parents=True, exist_ok=True)
    existing = []
    pattern = re.compile(rf"^{re.escape(yyyymmdd)}_ROUND_(\d+)$")
    for child in root.iterdir():
        if not child.is_dir():
            continue
        match = pattern.match(child.name)
        if match:
            existing.append(int(match.group(1)))
    seq = (max(existing) if existing else 0) + 1
    round_name = f"{yyyymmdd}_ROUND_{seq:02d}"
    round_dir = root / round_name
    round_dir.mkdir(parents=True, exist_ok=True)
    return round_dir


def run_cmd(args: list[str], cwd: Path) -> tuple[int, str, str]:
    proc = subprocess.run(
        args,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    return proc.returncode, proc.stdout, proc.stderr


def git_context(workspace: Path, base_ref: str, changed_files_override: list[str] | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "available": False,
        "base_ref": base_ref,
        "merge_base": None,
        "head": None,
        "branch": None,
        "compare_range": None,
        "changed_files": changed_files_override or [],
        "diff_stats": [],
        "diff_excerpt_by_file": {},
        "errors": [],
    }
    code, stdout, stderr = run_cmd(["git", "rev-parse", "--is-inside-work-tree"], workspace)
    if code != 0 or "true" not in stdout.lower():
        if stderr.strip():
            result["errors"].append(stderr.strip())
        return result

    result["available"] = True
    result["head"] = run_cmd(["git", "rev-parse", "HEAD"], workspace)[1].strip() or None
    result["branch"] = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], workspace)[1].strip() or None

    merge_base_code, merge_base_stdout, merge_base_stderr = run_cmd(["git", "merge-base", base_ref, "HEAD"], workspace)
    if merge_base_code == 0:
        merge_base = merge_base_stdout.strip()
    else:
        merge_base = base_ref
        if merge_base_stderr.strip():
            result["errors"].append(merge_base_stderr.strip())
    result["merge_base"] = merge_base or None
    result["compare_range"] = f"{merge_base}..HEAD" if merge_base else f"{base_ref}..HEAD"

    if not changed_files_override:
        diff_code, diff_stdout, diff_stderr = run_cmd(["git", "diff", "--name-only", merge_base, "HEAD"], workspace)
        if diff_code == 0:
            result["changed_files"] = [line.strip() for line in diff_stdout.splitlines() if line.strip()]
        elif diff_stderr.strip():
            result["errors"].append(diff_stderr.strip())

    numstat_code, numstat_stdout, numstat_stderr = run_cmd(["git", "diff", "--numstat", merge_base, "HEAD"], workspace)
    if numstat_code == 0:
        stats = []
        for line in numstat_stdout.splitlines():
            parts = line.split("\t")
            if len(parts) != 3:
                continue
            added, deleted, path_text = parts
            stats.append(
                {
                    "file": path_text,
                    "added": 0 if added == "-" else int(added),
                    "deleted": 0 if deleted == "-" else int(deleted),
                }
            )
        result["diff_stats"] = stats
    elif numstat_stderr.strip():
        result["errors"].append(numstat_stderr.strip())

    diff_excerpt_by_file: dict[str, str] = {}
    for file_path in result["changed_files"]:
        diff_code, diff_stdout, _ = run_cmd(
            ["git", "diff", "--unified=1", "--no-color", merge_base, "HEAD", "--", file_path],
            workspace,
        )
        if diff_code == 0 and diff_stdout.strip():
            excerpt = diff_stdout.strip()
            lines = excerpt.splitlines()
            if len(lines) > 120:
                excerpt = "\n".join(lines[:120] + ["... diff truncated ..."])
            diff_excerpt_by_file[file_path] = excerpt
    result["diff_excerpt_by_file"] = diff_excerpt_by_file
    return result


def build_compare_context(workspace: Path, base_ref: str, changed_files_override: list[str] | None = None) -> dict[str, Any]:
    git_info = git_context(workspace, base_ref, changed_files_override)
    changed_files = list(changed_files_override or git_info.get("changed_files") or [])
    provider = "git" if git_info.get("available") else "manual"
    compare_range = git_info.get("compare_range")
    if not compare_range and base_ref:
        compare_range = f"{base_ref}..WORKING"
    return {
        "provider": provider,
        "base_ref": base_ref,
        "available": bool(changed_files or git_info.get("available")),
        "git_available": git_info.get("available", False),
        "merge_base": git_info.get("merge_base"),
        "head": git_info.get("head"),
        "branch": git_info.get("branch"),
        "compare_range": compare_range,
        "changed_files": changed_files,
        "diff_stats": git_info.get("diff_stats") or [],
        "diff_excerpt_by_file": git_info.get("diff_excerpt_by_file") or {},
        "errors": git_info.get("errors") or [],
    }


def find_latest_impact_dir(workspace: Path) -> Path | None:
    root = workspace / "LEGACY_IMPACT_RESULTS"
    if not root.exists():
        return None
    candidates = [item for item in root.iterdir() if item.is_dir()]
    if not candidates:
        return None
    return max(candidates, key=lambda item: item.stat().st_mtime)


def parse_impact_dir(impact_dir: Path | None) -> dict[str, Any] | None:
    if impact_dir is None or not impact_dir.exists():
        return None
    scan_json = impact_dir / "impact-scan.json"
    if scan_json.exists():
        scan = json_load(scan_json, {})
        if isinstance(scan, dict):
            gate = scan.get("gate") or {}
            counts = scan.get("counts") or {}
            cache = scan.get("cache") or {}
            return {
                "path": str(impact_dir),
                "gate_status": gate.get("status") if isinstance(gate, dict) else gate,
                "gate_reasons": gate.get("reasons", []) if isinstance(gate, dict) else [],
                "raw_matches": counts.get("raw_matches"),
                "filtered_matches": counts.get("filtered_matches"),
                "candidate_files": counts.get("candidate_files"),
                "cache_status": cache.get("status"),
            }

    report = impact_dir / "impact-report.md"
    if not report.exists():
        return {"path": str(impact_dir)}
    content = report.read_text(encoding="utf-8", errors="replace")
    def _match(pattern: str) -> str | None:
        found = re.search(pattern, content)
        return found.group(1) if found else None

    return {
        "path": str(impact_dir),
        "gate_status": _match(r"Status:\s+`([^`]+)`"),
        "gate_reasons": [],
        "raw_matches": _as_int(_match(r"Raw matches:\s+`([^`]+)`")),
        "filtered_matches": _as_int(_match(r"Filtered matches:\s+`([^`]+)`")),
        "candidate_files": _as_int(_match(r"Candidate files:\s+`([^`]+)`")),
        "cache_status": _match(r"Cache status:\s+`([^`]+)`"),
    }


def _as_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def classify_review_effort(context: dict[str, Any]) -> dict[str, Any]:
    compare = context.get("compare") or context.get("git", {})
    changed_files = compare.get("changed_files", [])
    diff_stats = compare.get("diff_stats", [])
    impact = context.get("legacy_impact") or {}
    candidate_files = impact.get("candidate_files") or 0
    raw_matches = impact.get("raw_matches") or 0
    total_line_delta = sum((item.get("added", 0) + item.get("deleted", 0)) for item in diff_stats)
    changed_text = " ".join(changed_files).lower()
    reasons: list[str] = []

    shared_keywords = ("service", "api", "dto", "dao", "cache", "workflow", "common", "base")
    critical_keywords = ("security", "auth", "approval", "reconcile", "billing", "finance", "payment")
    has_shared_boundary = any(keyword in changed_text for keyword in shared_keywords)
    has_critical_boundary = any(keyword in changed_text for keyword in critical_keywords)

    if has_critical_boundary:
        reasons.append("changed files suggest a security, approval, or finance boundary")
    if has_shared_boundary:
        reasons.append("changed files suggest a shared boundary or utility path")
    if candidate_files >= 10 or raw_matches >= 20:
        reasons.append("legacy impact audit shows a broad caller or candidate footprint")
    elif candidate_files >= 5:
        reasons.append("legacy impact audit shows a medium caller or candidate footprint")
    if len(changed_files) >= 8 or total_line_delta >= 400:
        reasons.append("file count or line delta is large")
    elif len(changed_files) >= 3 or total_line_delta >= 80:
        reasons.append("file count or line delta is more than trivial")

    if has_critical_boundary or candidate_files >= 10 or raw_matches >= 20 or len(changed_files) >= 8:
        return {"id": "E4_critical", "label": "Critical", "reasons": reasons or ["critical review boundary detected"]}
    if has_shared_boundary or candidate_files >= 5 or len(changed_files) >= 4:
        return {"id": "E3_deep", "label": "Deep", "reasons": reasons or ["shared boundary or medium impact detected"]}
    if len(changed_files) >= 2 or total_line_delta >= 40:
        return {"id": "E2_standard", "label": "Standard", "reasons": reasons or ["normal module behavior change"]}
    return {"id": "E1_quick", "label": "Quick", "reasons": reasons or ["small local change"]}


def seed_review_result(context: dict[str, Any], policy: dict[str, Any]) -> dict[str, Any]:
    gates = []
    for gate in policy.get("gates", []):
        gates.append(
            {
                "id": gate["id"],
                "label": gate["label"],
                "status": "BLOCK",
                "summary": "Pending reviewer assessment.",
                "findings": [],
            }
        )
    blocked = [gate["id"] for gate in gates]
    return {
        "metadata": {
            "workspace": context["workspace"],
            "review_dir": context["review_dir"],
            "story_id": context["story_id"],
            "base_ref": context["base_ref"],
            "author_name": context["author_name"],
            "review_date": context["review_date"],
        },
        "review_effort": context["review_effort"],
        "gates": gates,
        "findings": [],
        "requirement_mapping": [],
        "similar_references": [],
        "regression_scope": {"tests": [], "manual_checks": []},
        "change_comment_check": {
            "status": "BLOCK",
            "details": "Pending validation against changed files.",
            "files_checked": [],
        },
        "completion": {
            "allowed": False,
            "blocked_gates": blocked,
            "reason": "Review not complete until all hard gates pass.",
        },
    }


def update_completion(result: dict[str, Any]) -> dict[str, Any]:
    blocked_gates = [gate["id"] for gate in result.get("gates", []) if gate.get("status") != "PASS"]
    comment_status = result.get("change_comment_check", {}).get("status")
    if comment_status and comment_status != "PASS" and "traceability_mapping" not in blocked_gates:
        blocked_gates.append("traceability_mapping")
    result["completion"] = {
        "allowed": not blocked_gates,
        "blocked_gates": blocked_gates,
        "reason": "All hard gates pass." if not blocked_gates else "One or more hard gates remain blocked.",
    }
    return result


def html_page(title: str, body: str) -> str:
    safe_title = html.escape(title)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <title>{safe_title}</title>
  <style>
    body {{ font-family: Segoe UI, Arial, sans-serif; margin: 32px; color: #1f2937; }}
    h1, h2, h3 {{ color: #111827; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0; }}
    th, td {{ border: 1px solid #d1d5db; padding: 8px; vertical-align: top; text-align: left; }}
    th {{ background: #f3f4f6; }}
    code, pre {{ background: #f9fafb; }}
    pre {{ border: 1px solid #e5e7eb; padding: 12px; white-space: pre-wrap; overflow-wrap: anywhere; }}
    .pass {{ color: #065f46; font-weight: 700; }}
    .block {{ color: #991b1b; font-weight: 700; }}
    .muted {{ color: #6b7280; }}
  </style>
</head>
<body>
{body}
</body>
</html>
"""


def render_key_value_table(items: list[tuple[str, Any]]) -> str:
    rows = []
    for key, value in items:
        rows.append(f"<tr><th>{html.escape(str(key))}</th><td>{html.escape(str(value))}</td></tr>")
    return "<table>" + "".join(rows) + "</table>"


def render_list(items: list[str]) -> str:
    if not items:
        return "<p class=\"muted\">None.</p>"
    return "<ul>" + "".join(f"<li>{html.escape(item)}</li>" for item in items) + "</ul>"


def render_docx(path: Path, title: str, sections: list[tuple[str, list[str]]]) -> None:
    try:
        from docx import Document  # type: ignore

        document = Document()
        document.add_heading(title, level=0)
        for heading, paragraphs in sections:
            document.add_heading(heading, level=1)
            for paragraph in paragraphs:
                document.add_paragraph(paragraph)
        document.save(path)
        return
    except Exception:  # pragma: no cover - fallback path
        pass

    lines = [title, ""]
    for heading, paragraphs in sections:
        lines.append(heading)
        lines.append("=" * len(heading))
        lines.extend(paragraphs)
        lines.append("")
    _write_minimal_docx(path, lines)


def _write_minimal_docx(path: Path, paragraphs: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = "".join(
        f"<w:p><w:r><w:t xml:space=\"preserve\">{xml_escape(line)}</w:t></w:r></w:p>"
        for line in paragraphs
    )
    document_xml = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">"
        f"<w:body>{body}<w:sectPr/></w:body></w:document>"
    )
    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""
    rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("word/document.xml", document_xml)


def parse_args_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace", default=".", help="Workspace root. Defaults to current directory.")
    parser.add_argument("--policy", default=None, help="Optional explicit path to review-policy.yaml")


def make_serializable(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(key): make_serializable(item) for key, item in value.items()}
    if isinstance(value, list):
        return [make_serializable(item) for item in value]
    return value
