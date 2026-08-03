#!/usr/bin/env python3
"""Extract environment variable names and usage evidence without storing values."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional

from common import ENV_NAME_RE, SECRET_NAME_RE, iter_repository_files, json_dump, read_text_limited

PATTERNS = [
    re.compile(r"process\.env\.([A-Z][A-Z0-9_]{1,127})"),
    re.compile(r"process\.env\[['\"]([A-Z][A-Z0-9_]{1,127})['\"]\]"),
    re.compile(r"os\.environ\[['\"]([A-Z][A-Z0-9_]{1,127})['\"]\]"),
    re.compile(r"os\.getenv\(['\"]([A-Z][A-Z0-9_]{1,127})['\"](?:\s*,\s*([^\)]+))?\)"),
    re.compile(r"System\.getenv\(['\"]([A-Z][A-Z0-9_]{1,127})['\"]\)"),
    re.compile(r"\$\{([A-Z][A-Z0-9_]{1,127})(?::[-?]?([^}]*))?\}"),
    re.compile(r"(?:env|config)\(['\"]([A-Z][A-Z0-9_]{1,127})['\"](?:\s*,\s*([^\)]+))?\)"),
]
ENV_FILES = {".env.example", ".env.sample", ".env.template", ".env.dist", "example.env"}
ASSIGNMENT = re.compile(r"^\s*(?:export\s+)?([A-Z][A-Z0-9_]{1,127})\s*=\s*(.*)$")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Extract a redacted environment-variable schema.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--scope", help="Optional relative path scope")
    parser.add_argument("--output", default="docs/reconstruction/evidence/env-schema.json")
    parser.add_argument("--max-files", type=int, default=50000)
    parser.add_argument("--max-file-bytes", type=int, default=1_000_000)
    return parser.parse_args()


def add_reference(items: Dict[str, Dict[str, object]], name: str, path: str, line: int, source: str, default_hint: Optional[str] = None) -> None:
    if not ENV_NAME_RE.match(name):
        return
    item = items.setdefault(name, {
        "name": name,
        "sensitive_name": bool(SECRET_NAME_RE.search(name)),
        "required": "[UNKNOWN]",
        "default_behavior": "[UNKNOWN]",
        "purpose": "[ASK USER] Confirm purpose from call-site behavior.",
        "references": [],
    })
    item["references"].append({"path": path, "line": line, "source": source})
    if default_hint is not None and default_hint.strip() not in {"", "None", "null", "undefined"}:
        item["default_behavior"] = "A default expression exists in source; inspect the cited line. Raw value omitted."
        item["required"] = False


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print("error: --root must be an existing directory", file=sys.stderr)
        return 2
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output
    items: Dict[str, Dict[str, object]] = {}
    for abs_path, rel_path in iter_repository_files(root, Path(args.scope) if args.scope else None, max_files=args.max_files):
        text = read_text_limited(abs_path, args.max_file_bytes)
        if text is None:
            continue
        rel = rel_path.as_posix()
        for pattern in PATTERNS:
            for match in pattern.finditer(text):
                default_hint = match.group(2) if match.lastindex and match.lastindex >= 2 else None
                add_reference(items, match.group(1), rel, text.count("\n", 0, match.start()) + 1, "source-reference", default_hint)
        if abs_path.name in ENV_FILES:
            for line_no, line in enumerate(text.splitlines(), 1):
                match = ASSIGNMENT.match(line)
                if not match:
                    continue
                name, raw = match.group(1), match.group(2).strip()
                add_reference(items, name, rel, line_no, "example-env")
                item = items[name]
                if raw:
                    item["required"] = False
                    item["default_behavior"] = "An example/default placeholder is present; value intentionally omitted."
                else:
                    item["required"] = "[UNKNOWN]"
    report = {
        "schema_version": "1.0",
        "secret_values_recorded": False,
        "variables": [items[name] for name in sorted(items)],
        "notes": [
            "Required/optional status must be confirmed from validation and startup behavior.",
            "No environment-variable value is copied into this report.",
        ],
    }
    json_dump(report, output)
    print(str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
