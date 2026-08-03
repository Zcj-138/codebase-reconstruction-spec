#!/usr/bin/env python3
"""Shared, read-only helpers for reconstruction scanners."""
from __future__ import annotations

import fnmatch
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional, Sequence, Tuple

DEFAULT_EXCLUDED_DIRS = {
    ".git", ".hg", ".svn", ".idea", ".vscode", ".cache", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", ".tox", ".venv", "venv", "env",
    "node_modules", "dist", "build", "target", "coverage", ".next", "out",
    "vendor", "__pycache__", "bin", "obj", ".gradle", ".terraform",
}
BINARY_EXTENSIONS = {
    ".7z", ".a", ".avi", ".bin", ".bmp", ".class", ".dll", ".dmg", ".doc",
    ".docx", ".eot", ".exe", ".gif", ".gz", ".ico", ".jar", ".jpeg", ".jpg",
    ".lockb", ".mov", ".mp3", ".mp4", ".o", ".pdf", ".png", ".pyc", ".so",
    ".svgz", ".tar", ".tiff", ".ttf", ".wasm", ".webm", ".webp", ".woff",
    ".woff2", ".xls", ".xlsx", ".zip",
}
SECRET_NAME_RE = re.compile(
    r"(?:secret|token|password|passwd|pwd|api[_-]?key|private[_-]?key|client[_-]?secret|cookie|session)",
    re.IGNORECASE,
)
ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,127}$")


def json_dump(data: object, path: Optional[Path] = None) -> str:
    text = json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return text


def run_command(args: Sequence[str], cwd: Path, timeout: int = 20) -> Tuple[int, str, str]:
    try:
        completed = subprocess.run(
            list(args), cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", timeout=timeout, check=False,
        )
        return completed.returncode, completed.stdout, completed.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 127, "", str(exc)


def is_git_repository(root: Path) -> bool:
    code, out, _ = run_command(["git", "rev-parse", "--is-inside-work-tree"], root)
    return code == 0 and out.strip() == "true"


def git_relative_files(root: Path) -> Optional[List[Path]]:
    if not is_git_repository(root):
        return None
    # Tracked + untracked while honoring .gitignore. NUL separators support unusual names.
    code1, tracked, _ = run_command(["git", "ls-files", "-z"], root, timeout=60)
    code2, untracked, _ = run_command(
        ["git", "ls-files", "-z", "--others", "--exclude-standard"], root, timeout=60
    )
    if code1 != 0 or code2 != 0:
        return None
    names = {name for name in (tracked + untracked).split("\0") if name}
    return [Path(name) for name in sorted(names)]


def parse_simple_gitignore(root: Path) -> List[str]:
    patterns: List[str] = []
    path = root / ".gitignore"
    if not path.is_file():
        return patterns
    try:
        for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or line.startswith("!"):
                continue
            patterns.append(line.lstrip("/"))
    except OSError:
        pass
    return patterns


def ignored_by_fallback(rel: Path, patterns: Sequence[str], excluded_dirs: Sequence[str]) -> bool:
    parts = rel.parts
    if any(part in excluded_dirs for part in parts[:-1]):
        return True
    posix = rel.as_posix()
    for pattern in patterns:
        p = pattern.rstrip("/")
        if fnmatch.fnmatch(posix, p) or fnmatch.fnmatch(posix, "*/" + p):
            return True
        if pattern.endswith("/") and any(fnmatch.fnmatch(part, p) for part in parts[:-1]):
            return True
    return False


def iter_repository_files(
    root: Path,
    scope: Optional[Path] = None,
    excluded_dirs: Optional[Sequence[str]] = None,
    max_files: int = 100000,
) -> Iterator[Tuple[Path, Path]]:
    root = root.resolve()
    scope_abs = (root / scope).resolve() if scope else root
    try:
        scope_abs.relative_to(root)
    except ValueError as exc:
        raise ValueError("scope must stay inside repository root") from exc
    excluded = set(excluded_dirs or DEFAULT_EXCLUDED_DIRS)
    git_files = git_relative_files(root)
    emitted = 0
    if git_files is not None:
        for rel in git_files:
            if any(part in excluded for part in rel.parts[:-1]):
                continue
            abs_path = root / rel
            try:
                abs_path.relative_to(scope_abs)
            except ValueError:
                continue
            if abs_path.is_file():
                yield abs_path, rel
                emitted += 1
                if emitted >= max_files:
                    return
        return
    patterns = parse_simple_gitignore(root)
    for dirpath, dirnames, filenames in os.walk(str(scope_abs)):
        current = Path(dirpath)
        dirnames[:] = [d for d in dirnames if d not in excluded]
        for filename in sorted(filenames):
            abs_path = current / filename
            rel = abs_path.relative_to(root)
            if ignored_by_fallback(rel, patterns, excluded):
                continue
            yield abs_path, rel
            emitted += 1
            if emitted >= max_files:
                return


def looks_binary(path: Path, sample_size: int = 8192) -> bool:
    if path.suffix.lower() in BINARY_EXTENSIONS:
        return True
    try:
        data = path.read_bytes()[:sample_size]
    except OSError:
        return True
    if b"\x00" in data:
        return True
    if not data:
        return False
    control = sum(1 for b in data if b < 9 or (13 < b < 32))
    return control / float(len(data)) > 0.08


def read_text_limited(path: Path, max_bytes: int) -> Optional[str]:
    try:
        if path.stat().st_size > max_bytes or looks_binary(path):
            return None
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def redact_value(name: str, value: Optional[str]) -> str:
    if SECRET_NAME_RE.search(name):
        return "[REDACTED]"
    if value is None or value == "":
        return ""
    # Never retain raw environment values in reports, even for non-secret variables.
    return "[PRESENT]"


def safe_preview(text: str, max_chars: int = 160) -> str:
    collapsed = re.sub(r"\s+", " ", text).strip()
    return collapsed[:max_chars]


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def relative_posix(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root.resolve()).as_posix()

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Shared helper module for codebase-reconstruction-spec scripts; not normally invoked directly.")
    parser.parse_args()
    print("This module provides shared read-only helpers. Run one of the task scripts instead.")
