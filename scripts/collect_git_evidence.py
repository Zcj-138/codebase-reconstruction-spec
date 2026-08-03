#!/usr/bin/env python3
"""Collect non-sensitive Git history signals without modifying the repository."""
from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List

from common import is_git_repository, json_dump, run_command


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect read-only Git evidence for reconstruction analysis.")
    parser.add_argument("--root", default=".", help="Repository root")
    parser.add_argument("--output", default="docs/reconstruction/evidence/git-evidence.json")
    parser.add_argument("--commits", type=int, default=500, help="Maximum commits to inspect")
    parser.add_argument("--top-files", type=int, default=100)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print("error: --root must be an existing directory", file=sys.stderr)
        return 2
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output
    if not is_git_repository(root):
        json_dump({"schema_version": "1.0", "is_git_repository": False, "files": []}, output)
        print(str(output))
        return 0

    limit = max(1, min(args.commits, 5000))
    code, out, err = run_command(
        ["git", "log", "--no-merges", "--format=COMMIT%x09%H%x09%cs%x09%s", "--name-only", "-n", str(limit)],
        root,
        timeout=120,
    )
    if code != 0:
        print("error: git log failed: %s" % err.strip(), file=sys.stderr)
        return 1

    counts: Counter[str] = Counter()
    recent: Dict[str, Dict[str, str]] = {}
    commits: List[Dict[str, str]] = []
    current = None
    for line in out.splitlines():
        if line.startswith("COMMIT\t"):
            parts = line.split("\t", 3)
            current = {"commit": parts[1], "date": parts[2], "subject": parts[3] if len(parts) > 3 else ""}
            commits.append(current)
            continue
        path = line.strip()
        if not path or current is None:
            continue
        if path.startswith("docs/reconstruction/"):
            continue
        counts[path] += 1
        recent.setdefault(path, current)

    code, branch, _ = run_command(["git", "rev-parse", "--abbrev-ref", "HEAD"], root)
    code, head, _ = run_command(["git", "rev-parse", "HEAD"], root)
    code, status, _ = run_command(["git", "status", "--short"], root)
    report = {
        "schema_version": "1.0",
        "is_git_repository": True,
        "branch": branch.strip(),
        "head": head.strip(),
        "dirty": bool(status.strip()),
        "commit_count_inspected": len(commits),
        "high_change_files": [
            {
                "path": path,
                "change_count": count,
                "last_seen_commit": recent[path]["commit"],
                "last_seen_date": recent[path]["date"],
                "last_seen_subject": recent[path]["subject"],
            }
            for path, count in counts.most_common(max(1, args.top_files))
        ],
        "warnings": [
            "Change frequency is a prioritization signal, not evidence of business importance.",
            "Commit subjects may describe intent but must be separated from source-code reality.",
        ],
    }
    json_dump(report, output)
    print(str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
