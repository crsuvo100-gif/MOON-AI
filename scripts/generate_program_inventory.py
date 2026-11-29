#!/usr/bin/env python3
"""Generate a reproducible inventory of every MOON-AI Python class and function."""

from __future__ import annotations

import ast
import json
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "reports" / "moon_ai_function_inventory.json"
OUT_MD = ROOT / "docs" / "PROGRAM_REFERENCE.md"

SKIP_DIRS = {
    "__pycache__",
    "build",
    "data",
    "node_modules",
    ".git",
    ".pytest_cache",
}
SKIP_PREFIXES = (".venv", ".moon", "__pycache__")


def _skip(path: Path) -> bool:
    return any(
        part in SKIP_DIRS or part.startswith(SKIP_PREFIXES)
        for part in path.relative_to(ROOT).parts[:-1]
    )


def _doc(node: Any) -> str:
    text = ast.get_docstring(node) or ""
    return " ".join(text.split())[:160]


def _header(node: ast.AST, source: str) -> str:
    segment = ast.get_source_segment(source, node) or ""
    lines = [line.strip() for line in segment.splitlines() if line.strip()]
    header = lines[0] if lines else type(node).__name__
    if not header.endswith(":"):
        for line in lines[1:]:
            header += " " + line
            if line.endswith(":"):
                break
    return header.replace("|", "\\|")[:240]


class _Visitor(ast.NodeVisitor):
    def __init__(self, module: str, source: str) -> None:
        self.module = module
        self.source = source
        self.stack: list[str] = []
        self.classes: list[dict[str, Any]] = []
        self.functions: list[dict[str, Any]] = []

    def _record(self, node: ast.AST, kind: str) -> dict[str, Any]:
        item = {
            "kind": kind,
            "name": getattr(node, "name", "<unknown>"),
            "qualname": ".".join([*self.stack, getattr(node, "name", "<unknown>")]),
            "line": getattr(node, "lineno", 0),
            "signature": _header(node, self.source),
            "doc": _doc(node),
        }
        return item

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.classes.append(self._record(node, "class"))
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.functions.append(self._record(node, "function"))
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.functions.append(self._record(node, "async_function"))
        self.stack.append(node.name)
        self.generic_visit(node)
        self.stack.pop()


def build_inventory() -> dict[str, Any]:
    files = sorted(p for p in ROOT.rglob("*.py") if not _skip(p))
    modules: list[dict[str, Any]] = []
    area_counts: Counter[str] = Counter()
    total_classes = 0
    total_functions = 0

    for path in files:
        rel = path.relative_to(ROOT)
        area = rel.parts[0] if len(rel.parts) > 1 else "root"
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=str(rel))
        except (SyntaxError, ValueError):
            continue

        module = rel.with_suffix("").as_posix()
        if module.endswith("/__init__"):
            module = module[: -len("/__init__")]

        visitor = _Visitor(module, source)
        visitor.visit(tree)
        total_classes += len(visitor.classes)
        total_functions += len(visitor.functions)
        area_counts[area] += len(visitor.classes) + len(visitor.functions)

        modules.append(
            {
                "module": module,
                "path": rel.as_posix(),
                "area": area,
                "doc": _doc(tree),
                "classes": visitor.classes,
                "functions": visitor.functions,
                "counts": {
                    "classes": len(visitor.classes),
                    "functions": len(visitor.functions),
                },
            }
        )

    return {
        "project": "MOON-AI",
        "generator": "scripts/generate_program_inventory.py",
        "summary": {
            "python_files": len(modules),
            "classes": total_classes,
            "functions": total_functions,
            "by_area": dict(sorted(area_counts.items())),
        },
        "modules": modules,
    }


def _md_escape(text: str) -> str:
    return (text or "—").replace("|", "\\|").replace("\n", " ")[:110]


def write_markdown(data: dict[str, Any]) -> None:
    s = data["summary"]
    lines = [
        "# MOON-AI Program Reference",
        "",
        "This document is generated from the Python AST by "
        "`scripts/generate_program_inventory.py`. The complete searchable "
        "function/class index is in "
        "`reports/moon_ai_function_inventory.json`.",
        "",
        f"**Scope:** {s['python_files']} Python modules, {s['classes']} classes, "
        f"{s['functions']} functions/methods.",
        "",
        "## Runtime databases",
        "",
        "The two first-run warnings came from `main._cmd_doctor` checking for "
        "SQLite files without creating them. The doctor now initializes them "
        "through the real component constructors before reporting:",
        "",
        "- `data/agents/agent_factory.db` → `app.agent_factory.store.AgentStore` → `_ensure_schema()`",
        "- `data/executions.db` → `app.execution.ExecutionManager` → `_init_db()`",
        "",
        "Both files are runtime state and stay ignored by git. They must not be "
        "committed; they are recreated automatically on any machine by `moon doctor` "
        "(which `scripts/setup_repo.py` already runs).",
        "",
        "## Entry points",
        "",
        "| Entry | Purpose |",
        "| --- | --- |",
        "| `main.py` | CLI dispatcher: `doctor`, `serve`, `terminal`, `agents`, `build`, `backup`, `verify` |",
        "| `cli.py` | Legacy/companion CLI surface |",
        "| `moon_terminal.py` | Interactive agent terminal |",
        "| `moon_twin.py` | Digital-twin utilities |",
        "| `app/main.py` | FastAPI HTTP application |",
        "| `scripts/setup_repo.py` | Cross-platform GitHub bootstrap |",
        "| `moon/build.py` | Release/build pipeline |",
        "",
        "## By area",
        "",
        "| Area | Classes + functions |",
        "| --- | ---: |",
    ]
    for area, count in s["by_area"].items():
        lines.append(f"| `{area}` | {count} |")

    lines += [
        "",
        "## Module index",
        "",
        "| Module | Area | Classes | Functions | Summary |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for mod in data["modules"]:
        lines.append(
            f"| `{mod['module']}` | {mod['area']} | "
            f"{mod['counts']['classes']} | {mod['counts']['functions']} | "
            f"{_md_escape(mod['doc'])} |"
        )
    lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    data = build_inventory()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_MD.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_markdown(data)
    print(
        f"Wrote {OUT_JSON.relative_to(ROOT)} and {OUT_MD.relative_to(ROOT)}: "
        f"{data['summary']['python_files']} modules, "
        f"{data['summary']['classes']} classes, "
        f"{data['summary']['functions']} functions"
    )


if __name__ == "__main__":
    main()
