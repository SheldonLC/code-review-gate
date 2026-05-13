#!/usr/bin/env python3
"""Install code-review-gate for supported coding agents."""

from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path


SKILL_NAME = "code-review-gate"
MARKER_START = "<!-- code-review-gate:start -->"
MARKER_END = "<!-- code-review-gate:end -->"

USER_SKILL_DIRS = {
    "codex": lambda home: Path(os.environ.get("CODEX_HOME", home / ".codex")) / "skills",
    "claude": lambda home: home / ".claude" / "skills",
    "opencode": lambda home: home / ".config" / "opencode" / "skills",
    "copilot": lambda home: home / ".copilot" / "skills",
    "gemini": lambda home: home / ".agents" / "skills",
}

USER_INSTRUCTION_FILES = {
    "codex": lambda home: Path(os.environ.get("CODEX_HOME", home / ".codex")) / "AGENTS.md",
    "claude": lambda home: home / ".claude" / "CLAUDE.md",
    "opencode": lambda home: home / ".config" / "opencode" / "AGENTS.md",
    "copilot": lambda home: home / ".copilot" / "copilot-instructions.md",
    "gemini": lambda home: home / ".gemini" / "GEMINI.md",
}

PROJECT_SKILL_DIRS = {
    "claude": lambda root: root / ".claude" / "skills",
    "opencode": lambda root: root / ".opencode" / "skills",
    "copilot": lambda root: root / ".copilot" / "skills",
    "gemini": lambda root: root / ".ai" / "code-review-gate" / "skills",
}

PROJECT_INSTRUCTION_FILES = {
    "claude": lambda root: root / ".claude" / "CLAUDE.md",
    "opencode": lambda root: root / "AGENTS.md",
    "copilot": lambda root: root / ".copilot" / "copilot-instructions.md",
    "gemini": lambda root: root / "GEMINI.md",
}


def parse_agents(raw: str) -> list[str]:
    if raw == "all":
        return ["codex", "claude", "opencode", "copilot", "gemini"]
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


def copy_skill(source: Path, destination_parent: Path, force: bool) -> Path:
    destination = destination_parent / SKILL_NAME
    if source.resolve() == destination.resolve():
        return destination
    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".DS_Store")
    if destination.exists():
        if not force:
            raise SystemExit(f"Destination exists: {destination}. Re-run with --force to overwrite.")
        shutil.copytree(source, destination, dirs_exist_ok=True, ignore=ignore)
        return destination
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination, ignore=ignore)
    return destination


def adapter_body(agent: str) -> str:
    if agent == "claude":
        return """# Code Review Gate Adapter

When asked to review code, use the installed `code-review-gate` skill when available. If the repository also contains `./ai/code-review-gate/`, prefer the workspace pack so reports and policy stay local to that repo.

Collect:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Completion rule:

- output `review-report.html`, `review-report.docx`, `code-compare.html`, `code-compare.docx`, `review-result.json`, and `review-context.json` under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark the task done until every hard gate in the canonical policy is `PASS`
"""
    if agent == "opencode":
        return """# Code Review Gate Adapter

For review tasks, use the installed `code-review-gate` skill when available. If the repository also contains `./ai/code-review-gate/`, prefer the workspace pack so reports and policy stay local to that repo.

Review rules:

- scale effort by impact
- reuse `legacy-impact-audit` evidence when present
- in legacy projects, prefer existing similar structure and shared utilities
- require requirement mapping and logical-block change comments
- emit review artifacts under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- never mark the review complete while any hard gate is `BLOCK`
"""
    if agent == "gemini":
        return """# Code Review Gate Adapter

When performing code review, use the installed `code-review-gate` skill when available. If the repository also contains `./ai/code-review-gate/`, prefer the workspace pack so reports and policy stay local to that repo.

Required inputs:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Required outputs:

- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-result.json`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-context.json`

Do not mark the task done until all hard gates pass.
"""
    if agent == "codex":
        return """# Code Review Gate Adapter

Use the installed `code-review-gate` skill for code review tasks. If the repository also contains `./ai/code-review-gate/`, prefer the workspace pack so reports and policy stay local to that repo.

Review expectations:

- determine review effort from impact
- reuse `legacy-impact-audit` artifacts when available
- follow legacy project structure and shared utility reuse rules
- require requirement mapping for each code change area
- require logical-block change comments using the canonical format
- write outputs under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark completion while any hard gate remains `BLOCK`
"""
    if agent == "copilot":
        return """# Code Review Gate Adapter

When reviewing a code change, use the installed `code-review-gate` skill when available. If the repository also contains `./ai/code-review-gate/`, prefer the workspace pack so reports and policy stay local to that repo.

Required inputs:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Required behavior:

- determine review effort from impact
- reuse `legacy-impact-audit` results when available
- prefer existing similar code structure and shared utilities in legacy projects
- generate outputs under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark the task done until all 8 hard gates pass
"""
    raise SystemExit(f"Unsupported agent for adapter body: {agent}")


def legacy_adapter_body(agent: str) -> str:
    if agent == "claude":
        return """# Code Review Gate Adapter

When asked to review code, use the workspace review pack at:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Collect:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Completion rule:

- output `review-report.html`, `review-report.docx`, `code-compare.html`, `code-compare.docx`, `review-result.json`, and `review-context.json` under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark the task done until every hard gate in the canonical policy is `PASS`
"""
    if agent == "opencode":
        return """# Code Review Gate Adapter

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
"""
    if agent == "gemini":
        return """# Code Review Gate Adapter

When performing code review, use the workspace review pack:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Required inputs:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Required outputs:

- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-report.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.html`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/code-compare.docx`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-result.json`
- `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/review-context.json`

Do not mark the task done until all hard gates pass.
"""
    if agent == "codex":
        return """# Code Review Gate Adapter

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
"""
    if agent == "copilot":
        return """# Code Review Gate Adapter

When reviewing a code change, load the canonical review policy from the current workspace:

- `./ai/code-review-gate/SKILL.md`
- `./ai/code-review-gate/review-policy.yaml`

Required inputs:

- `author_name`
- `review_date`
- `story_id`
- `requirement_source`
- `base_ref`

Required behavior:

- determine review effort from impact
- reuse `legacy-impact-audit` results when available
- prefer existing similar code structure and shared utilities in legacy projects
- generate outputs under `./CODE_REVIEW/{YYYYMMDD}_ROUND_{seq}/`
- do not mark the task done until all 8 hard gates pass
"""
    raise SystemExit(f"Unsupported agent for legacy adapter body: {agent}")


def marked_block(agent: str) -> str:
    return f"{MARKER_START}\n{adapter_body(agent).strip()}\n{MARKER_END}\n"


def write_marked_block(path: Path, agent: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    block = marked_block(agent)
    existing = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
    plain = adapter_body(agent).strip()
    legacy_plain = legacy_adapter_body(agent).strip()
    stripped = existing.strip()

    if stripped in {plain, legacy_plain}:
        path.write_text(block, encoding="utf-8")
        return

    if stripped in {f"{plain}\n\n{block.strip()}", f"{legacy_plain}\n\n{block.strip()}"}:
        path.write_text(block, encoding="utf-8")
        return

    if stripped in {f"{plain}\n{block.strip()}", f"{legacy_plain}\n{block.strip()}"}:
        path.write_text(block, encoding="utf-8")
        return

    if MARKER_START in existing and MARKER_END in existing:
        before = existing.split(MARKER_START, 1)[0].rstrip()
        after = existing.split(MARKER_END, 1)[1].lstrip()
        content = f"{before}\n\n{block.strip()}\n\n{after}".strip() + "\n"
    else:
        content = (existing.rstrip() + "\n\n" + block.strip() + "\n").lstrip()
    path.write_text(content, encoding="utf-8")


def install_agent(agent: str, source: Path, scope: str, home: Path, project_root: Path, force: bool) -> list[Path]:
    installed: list[Path] = []
    if scope == "user":
        skill_parent_factory = USER_SKILL_DIRS.get(agent)
        instruction_factory = USER_INSTRUCTION_FILES.get(agent)
        if not skill_parent_factory or not instruction_factory:
            raise SystemExit(f"User-scope install is not defined for {agent}")
        skill_dir = copy_skill(source, skill_parent_factory(home), force)
        instruction_file = instruction_factory(home)
        write_marked_block(instruction_file, agent)
        installed.extend([skill_dir, instruction_file])
        return installed

    skill_parent_factory = PROJECT_SKILL_DIRS.get(agent)
    instruction_factory = PROJECT_INSTRUCTION_FILES.get(agent)
    if not skill_parent_factory or not instruction_factory:
        raise SystemExit(f"Project-scope install is not defined for {agent}")
    skill_dir = copy_skill(source, skill_parent_factory(project_root), force)
    instruction_file = instruction_factory(project_root)
    write_marked_block(instruction_file, agent)
    installed.extend([skill_dir, instruction_file])
    return installed


def main() -> int:
    parser = argparse.ArgumentParser(description="Install code-review-gate")
    parser.add_argument(
        "--agent",
        default="claude,opencode,gemini",
        help="Agent target: codex, claude, opencode, copilot, gemini, all, or comma-separated list",
    )
    parser.add_argument("--scope", choices=["user", "project"], default="user")
    parser.add_argument("--project-root", default=".", help="Project root for project-scope installs")
    parser.add_argument(
        "--source",
        default=str(Path(__file__).resolve().parents[1]),
        help="Source code-review-gate directory",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing installed skill directory")
    args = parser.parse_args()

    source = Path(args.source).resolve()
    home = Path.home()
    project_root = Path(args.project_root).resolve()
    if not (source / "SKILL.md").exists():
        raise SystemExit(f"Source skill not found: {source}")

    installed: list[Path] = []
    for agent in parse_agents(args.agent):
        installed.extend(install_agent(agent, source, args.scope, home, project_root, args.force))

    for path in installed:
        print(f"Installed/updated: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
