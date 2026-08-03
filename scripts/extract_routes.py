#!/usr/bin/env python3
"""Extract route declarations as evidence candidates across common frameworks."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Pattern, Tuple

from common import iter_repository_files, json_dump, read_text_limited, safe_preview

HTTP_PATTERNS: List[Tuple[str, Pattern[str]]] = [
    ("express-like", re.compile(r"\b(?:app|router)\.(get|post|put|patch|delete|options|head)\s*\(\s*['\"]([^'\"]+)['\"]", re.I)),
    ("fastapi-flask", re.compile(r"@(?:app|router|blueprint)\.(get|post|put|patch|delete|options|head|route)\s*\(\s*['\"]([^'\"]+)['\"]", re.I)),
    ("spring-short", re.compile(r"@(Get|Post|Put|Patch|Delete)Mapping\s*\(\s*(?:value\s*=\s*)?['\"]([^'\"]+)['\"]", re.I)),
    ("nestjs", re.compile(r"@(Get|Post|Put|Patch|Delete|Options|Head)\s*\(\s*['\"]?([^'\")}]*)", re.I)),
    ("aspnet", re.compile(r"\bMap(Get|Post|Put|Patch|Delete)\s*\(\s*['\"]([^'\"]+)['\"]", re.I)),
]
GENERIC_ROUTE = re.compile(r"\b(GET|POST|PUT|PATCH|DELETE|OPTIONS|HEAD)\s+(/[A-Za-z0-9_{}:/?&=.+-]*)")
FRONTEND_PATTERNS: List[Tuple[str, Pattern[str]]] = [
    ("react-router-jsx", re.compile(r"<Route\b[^>]*\bpath\s*=\s*['\"]([^'\"]+)['\"]", re.I)),
    ("route-object", re.compile(r"\bpath\s*:\s*['\"]([^'\"]+)['\"]")),
    ("angular", re.compile(r"\bpath\s*:\s*['\"]([^'\"]*)['\"]\s*,\s*(?:component|loadComponent|loadChildren)\s*:", re.S)),
]
SYMBOL_PATTERNS = [
    re.compile(r"\b(?:async\s+)?function\s+([A-Za-z_$][\w$]*)"),
    re.compile(r"\b(?:async\s+)?def\s+([A-Za-z_]\w*)"),
    re.compile(r"\b(?:public|private|protected|static|async|final|synchronized|suspend|fun|void|[A-Z]\w*(?:<[^>]+>)?)\s+([A-Za-z_]\w*)\s*\("),
    re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?\("),
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract backend and frontend route declaration candidates.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--scope", help="Optional relative path scope")
    parser.add_argument("--output", default="docs/reconstruction/evidence/routes.json")
    parser.add_argument("--max-files", type=int, default=50000)
    parser.add_argument("--max-file-bytes", type=int, default=2_000_000)
    return parser.parse_args()


def nearest_symbol(lines: List[str], index: int) -> Optional[str]:
    start = max(0, index - 12)
    for candidate in range(index, start - 1, -1):
        line = lines[candidate]
        for pattern in SYMBOL_PATTERNS:
            match = pattern.search(line)
            if match:
                return match.group(1)
    return None


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print("error: --root must be an existing directory", file=sys.stderr)
        return 2
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output
    backend: List[Dict[str, object]] = []
    frontend: List[Dict[str, object]] = []

    for abs_path, rel_path in iter_repository_files(root, Path(args.scope) if args.scope else None, max_files=args.max_files):
        text = read_text_limited(abs_path, args.max_file_bytes)
        if text is None:
            continue
        rel = rel_path.as_posix()
        lines = text.splitlines()
        for framework, pattern in HTTP_PATTERNS:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                method = match.group(1).upper()
                if method == "ROUTE":
                    method = "[UNKNOWN]"
                route = match.group(2) or "/"
                backend.append({
                    "method": method,
                    "path": route,
                    "framework_signal": framework,
                    "handler_symbol": nearest_symbol(lines, line - 1),
                    "evidence": {"path": rel, "line": line, "preview": safe_preview(lines[line - 1] if line <= len(lines) else "")},
                    "confidence": "High" if route.startswith("/") else "Medium",
                    "verification_needed": "Trace framework prefixes, middleware, controller base paths, and handler registration.",
                })
        for match in GENERIC_ROUTE.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            backend.append({
                "method": match.group(1).upper(), "path": match.group(2), "framework_signal": "generic-text",
                "handler_symbol": nearest_symbol(lines, line - 1),
                "evidence": {"path": rel, "line": line, "preview": safe_preview(lines[line - 1] if line <= len(lines) else "")},
                "confidence": "Low", "verification_needed": "Confirm this is executable route code, not documentation or test data.",
            })
        for framework, pattern in FRONTEND_PATTERNS:
            for match in pattern.finditer(text):
                line = text.count("\n", 0, match.start()) + 1
                frontend.append({
                    "path": match.group(1) or "/", "framework_signal": framework,
                    "component_symbol": nearest_symbol(lines, line - 1),
                    "evidence": {"path": rel, "line": line, "preview": safe_preview(lines[line - 1] if line <= len(lines) else "")},
                    "confidence": "Medium",
                    "verification_needed": "Confirm nesting, redirects, guards, dynamic segments, and file-system routing.",
                })

    def dedupe(items: List[Dict[str, object]], keys: Tuple[str, ...]) -> List[Dict[str, object]]:
        seen = set()
        result = []
        for item in items:
            identity = tuple(str(item.get(key)) for key in keys) + (str(item.get("evidence")),)
            if identity in seen:
                continue
            seen.add(identity)
            result.append(item)
        return result

    report = {
        "schema_version": "1.0",
        "backend_routes": dedupe(backend, ("method", "path")),
        "frontend_routes": dedupe(frontend, ("path",)),
        "warnings": [
            "This extractor records declarations, not proven reachability or runtime behavior.",
            "Composed route prefixes and file-system routes require Agent verification.",
            "Low-confidence findings must never be stated as confirmed routes.",
        ],
    }
    json_dump(report, output)
    print(str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
