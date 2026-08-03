#!/usr/bin/env python3
"""Copy localized reconstruction templates into a target repository."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path
from typing import List

SUPPORTED_LANGUAGES = ("zh-CN", "en")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Initialize docs/reconstruction from localized bundled templates."
    )
    parser.add_argument("--root", default=".", help="Target repository root")
    parser.add_argument("--output", default="docs/reconstruction", help="Output path relative to root")
    parser.add_argument(
        "--language",
        choices=SUPPORTED_LANGUAGES,
        default="zh-CN",
        help="Output language: zh-CN (default) or en",
    )
    parser.add_argument("--force", action="store_true", help="Overwrite existing template files")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print("error: --root must be an existing directory", file=sys.stderr)
        return 2
    output = Path(args.output)
    if not output.is_absolute():
        output = (root / output).resolve()
    try:
        output.relative_to(root)
    except ValueError:
        print("error: --output must stay inside --root", file=sys.stderr)
        return 2

    templates = Path(__file__).resolve().parents[1] / "assets" / "templates" / args.language
    if not templates.is_dir():
        print("error: bundled templates directory is missing for language %s" % args.language, file=sys.stderr)
        return 1

    copied: List[str] = []
    skipped: List[str] = []
    for source in sorted(templates.rglob("*")):
        if not source.is_file():
            continue
        rel = source.relative_to(templates)
        destination = output / rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists() and not args.force:
            skipped.append(rel.as_posix())
            continue
        shutil.copyfile(str(source), str(destination))
        copied.append(rel.as_posix())

    print("initialized: %s" % output)
    print("language: %s" % args.language)
    print("copied: %d" % len(copied))
    print("skipped-existing: %d" % len(skipped))
    if skipped:
        print("note: use --force only after confirming that overwriting existing documents is safe")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
