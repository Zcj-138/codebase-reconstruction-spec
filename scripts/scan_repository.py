#!/usr/bin/env python3
"""Read-only repository reconnaissance for reconstruction documentation."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from common import (
    DEFAULT_EXCLUDED_DIRS,
    ENV_NAME_RE,
    SECRET_NAME_RE,
    is_git_repository,
    iter_repository_files,
    json_dump,
    read_text_limited,
    relative_posix,
    run_command,
    safe_preview,
    sha256_file,
)

LANGUAGE_BY_SUFFIX = {
    ".py": "Python", ".pyi": "Python", ".js": "JavaScript", ".jsx": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".java": "Java", ".kt": "Kotlin",
    ".kts": "Kotlin", ".go": "Go", ".rs": "Rust", ".cs": "C#", ".cpp": "C++",
    ".cc": "C++", ".c": "C", ".h": "C/C++ Header", ".hpp": "C++ Header",
    ".rb": "Ruby", ".php": "PHP", ".swift": "Swift", ".scala": "Scala",
    ".vue": "Vue", ".svelte": "Svelte", ".html": "HTML", ".css": "CSS",
    ".scss": "SCSS", ".sql": "SQL", ".sh": "Shell", ".ps1": "PowerShell",
    ".yaml": "YAML", ".yml": "YAML", ".json": "JSON", ".toml": "TOML",
    ".xml": "XML", ".md": "Markdown", ".proto": "Protocol Buffers",
}

MANIFESTS = {
    "package.json": ("Node.js", "npm-compatible package manifest"),
    "pnpm-lock.yaml": ("pnpm", "package manager lockfile"),
    "yarn.lock": ("Yarn", "package manager lockfile"),
    "package-lock.json": ("npm", "package manager lockfile"),
    "bun.lockb": ("Bun", "package manager lockfile"),
    "pyproject.toml": ("Python", "Python project manifest"),
    "requirements.txt": ("Python", "Python dependency list"),
    "poetry.lock": ("Poetry", "Python package lockfile"),
    "Pipfile": ("Pipenv", "Python package manifest"),
    "pom.xml": ("Maven/Java", "Maven project manifest"),
    "build.gradle": ("Gradle/Java", "Gradle build file"),
    "build.gradle.kts": ("Gradle/Kotlin", "Gradle Kotlin build file"),
    "settings.gradle": ("Gradle", "Gradle settings"),
    "go.mod": ("Go", "Go module manifest"),
    "Cargo.toml": ("Rust", "Cargo manifest"),
    "composer.json": ("PHP", "Composer manifest"),
    "Gemfile": ("Ruby", "Bundler manifest"),
    "pubspec.yaml": ("Dart/Flutter", "Dart package manifest"),
}

SPECIAL_FILES = {
    "README.md", "README", "AGENTS.md", "CLAUDE.md", "ROADMAP.md", "DESIGN.md",
    "SPEC.md", "PRD.md", "docker-compose.yml", "docker-compose.yaml", "compose.yml",
    "compose.yaml", "Dockerfile", "Makefile", "Taskfile.yml", "Jenkinsfile",
    "copilot-instructions.md", ".env.example", ".env.sample", ".env.template",
}

CATEGORY_PATTERNS: Dict[str, Sequence[re.Pattern[str]]] = {
    "api_routes": [
        re.compile(r"\b(?:app|router)\.(?:get|post|put|patch|delete|options|head)\s*\(", re.I),
        re.compile(r"@(?:app|router)\.(?:get|post|put|patch|delete)\s*\(", re.I),
        re.compile(r"@(Get|Post|Put|Patch|Delete|RequestMapping)Mapping?\b"),
        re.compile(r"\b(?:GET|POST|PUT|PATCH|DELETE)\s+/[A-Za-z0-9_{}:/.-]+"),
    ],
    "page_routes": [
        re.compile(r"\bpath\s*:\s*['\"]/"), re.compile(r"createBrowserRouter\s*\("),
        re.compile(r"<Route\b"), re.compile(r"definePageMeta\s*\("),
    ],
    "scheduled_jobs": [
        re.compile(r"@(?:Scheduled|Cron)\b"), re.compile(r"\bcron\s*\("),
        re.compile(r"\bschedule(?:Job)?\s*\("), re.compile(r"Celery\s*\("),
    ],
    "events_consumers": [
        re.compile(r"@(?:KafkaListener|RabbitListener|EventListener)\b"),
        re.compile(r"\b(?:subscribe|consume|consumer|on_message|addEventListener)\s*\("),
    ],
    "database_orm": [
        re.compile(r"\b(?:PrismaClient|TypeORM|Sequelize|mongoose|SQLAlchemy|EntityManager|JpaRepository|Hibernate)\b", re.I),
    ],
    "agent_llm": [
        re.compile(r"\b(?:Agent|Tool|PromptTemplate|ChatOpenAI|OpenAI|Anthropic|LangChain|LangGraph|LlamaIndex|RAG|retriever|vectorstore|embedding|memory)\b", re.I),
    ],
    "auth_security": [
        re.compile(r"\b(?:JWT|OAuth|OIDC|passport|authorize|authentication|permission|RBAC|CSRF|CORS)\b", re.I),
    ],
    "observability": [
        re.compile(r"\b(?:OpenTelemetry|trace|tracer|span|metrics|Prometheus|Sentry|logger|logging)\b", re.I),
    ],
    "external_integrations": [
        re.compile(r"\b(?:fetch|axios|requests\.|httpx\.|WebClient|RestTemplate|grpc\.|S3Client|Stripe|Twilio)\b"),
    ],
}

ENTRY_FILENAMES = {
    "main.py", "app.py", "manage.py", "server.py", "index.js", "index.ts", "main.js",
    "main.ts", "server.js", "server.ts", "App.tsx", "App.jsx", "main.tsx", "main.jsx",
    "Program.cs", "Application.java", "Main.java", "main.go", "lib.rs", "main.rs",
}

TODO_RE = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b[:\s-]*(.*)", re.I)
ENV_REF_RE = re.compile(
    r"(?:process\.env\.|os\.environ\[['\"]|os\.getenv\(['\"]|System\.getenv\(['\"]|env\(['\"])([A-Z][A-Z0-9_]{1,127})"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Perform a read-only, cross-platform repository scan and emit structured JSON."
    )
    parser.add_argument("--root", default=".", help="Repository root (default: current directory)")
    parser.add_argument("--scope", help="Optional path relative to root to limit analysis")
    parser.add_argument("--output", default="docs/reconstruction/evidence/scan-report.json")
    parser.add_argument("--max-files", type=int, default=50000)
    parser.add_argument("--max-file-bytes", type=int, default=2_000_000)
    parser.add_argument("--max-findings-per-category", type=int, default=500)
    parser.add_argument("--tree-depth", type=int, default=8)
    parser.add_argument("--hash-files", action="store_true", help="Hash scanned text files")
    return parser.parse_args()


def parse_package_json(path: Path) -> Dict[str, object]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return {
        "name": data.get("name"),
        "version": data.get("version"),
        "packageManager": data.get("packageManager"),
        "engines": data.get("engines", {}),
        "scripts": data.get("scripts", {}),
        "dependencies": sorted((data.get("dependencies") or {}).keys()),
        "devDependencies": sorted((data.get("devDependencies") or {}).keys()),
        "workspaces": data.get("workspaces"),
    }


def manifest_details(path: Path, rel: str) -> Dict[str, object]:
    item: Dict[str, object] = {"path": rel, "kind": MANIFESTS[path.name][1], "signal": MANIFESTS[path.name][0]}
    if path.name == "package.json":
        item["parsed"] = parse_package_json(path)
    elif path.name == "pyproject.toml":
        text = read_text_limited(path, 1_000_000) or ""
        item["version_constraints"] = re.findall(r"(?m)^\s*(?:requires-python|python)\s*=\s*['\"]([^'\"]+)", text)[:10]
    elif path.name == "pom.xml":
        text = read_text_limited(path, 1_000_000) or ""
        item["version_constraints"] = re.findall(r"<maven\.compiler\.(?:source|target)>([^<]+)", text)[:10]
    return item


def build_tree(paths: Sequence[Path], depth: int) -> List[str]:
    nodes = set()
    for rel in paths:
        parts = rel.parts[:depth]
        for index in range(1, len(parts) + 1):
            nodes.add(Path(*parts[:index]))
    lines: List[str] = []
    for node in sorted(nodes, key=lambda p: (len(p.parts), p.as_posix())):
        indent = "  " * (len(node.parts) - 1)
        lines.append(indent + node.name + ("/" if any(p != node and node in p.parents for p in nodes) else ""))
    return lines


def git_status(root: Path) -> Dict[str, object]:
    if not is_git_repository(root):
        return {"is_git_repository": False}
    _, branch, _ = run_command(["git", "rev-parse", "--abbrev-ref", "HEAD"], root)
    _, commit, _ = run_command(["git", "rev-parse", "HEAD"], root)
    _, status, _ = run_command(["git", "status", "--short"], root)
    return {
        "is_git_repository": True,
        "branch": branch.strip(),
        "commit": commit.strip(),
        "dirty": bool(status.strip()),
        "status_short": status.splitlines()[:200],
    }


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    if not root.is_dir():
        print("error: --root must be an existing directory", file=sys.stderr)
        return 2
    scope = Path(args.scope) if args.scope else None
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output

    language_files: Counter[str] = Counter()
    language_lines: Counter[str] = Counter()
    suffix_counts: Counter[str] = Counter()
    files: List[Dict[str, object]] = []
    manifests: List[Dict[str, object]] = []
    special_files: List[str] = []
    entries: List[str] = []
    category_findings: Dict[str, List[Dict[str, object]]] = defaultdict(list)
    todo_findings: List[Dict[str, object]] = []
    env_vars: Dict[str, Dict[str, object]] = {}
    skipped_large: List[str] = []
    skipped_binary: List[str] = []
    rel_paths: List[Path] = []

    try:
        iterator = iter_repository_files(root, scope=scope, max_files=args.max_files)
        for abs_path, rel_path in iterator:
            rel = rel_path.as_posix()
            rel_paths.append(rel_path)
            try:
                size = abs_path.stat().st_size
            except OSError:
                continue
            suffix = abs_path.suffix.lower() or "[none]"
            suffix_counts[suffix] += 1
            item: Dict[str, object] = {"path": rel, "size_bytes": size, "suffix": suffix}
            if abs_path.name in MANIFESTS:
                manifests.append(manifest_details(abs_path, rel))
            if abs_path.name in SPECIAL_FILES or any(part.lower() in {"docs", ".github", ".gitlab"} for part in rel_path.parts):
                special_files.append(rel)
            if abs_path.name in ENTRY_FILENAMES:
                entries.append(rel)
            if size > args.max_file_bytes:
                skipped_large.append(rel)
                files.append(item)
                continue
            text = read_text_limited(abs_path, args.max_file_bytes)
            if text is None:
                skipped_binary.append(rel)
                files.append(item)
                continue
            lines = text.count("\n") + (1 if text else 0)
            language = LANGUAGE_BY_SUFFIX.get(abs_path.suffix.lower(), "Other")
            language_files[language] += 1
            language_lines[language] += lines
            item["line_count"] = lines
            item["language"] = language
            if args.hash_files:
                item["sha256"] = sha256_file(abs_path)
            files.append(item)

            for category, patterns in CATEGORY_PATTERNS.items():
                if len(category_findings[category]) >= args.max_findings_per_category:
                    continue
                for line_no, line in enumerate(text.splitlines(), 1):
                    if any(pattern.search(line) for pattern in patterns):
                        category_findings[category].append({
                            "path": rel, "line": line_no, "preview": safe_preview(line),
                        })
                        if len(category_findings[category]) >= args.max_findings_per_category:
                            break

            if len(todo_findings) < args.max_findings_per_category:
                for line_no, line in enumerate(text.splitlines(), 1):
                    match = TODO_RE.search(line)
                    if match:
                        todo_findings.append({
                            "path": rel, "line": line_no, "marker": match.group(1).upper(),
                            "preview": safe_preview(line),
                        })
                        if len(todo_findings) >= args.max_findings_per_category:
                            break

            for match in ENV_REF_RE.finditer(text):
                name = match.group(1)
                if ENV_NAME_RE.match(name):
                    env_vars.setdefault(name, {"name": name, "references": []})["references"].append({
                        "path": rel, "line": text.count("\n", 0, match.start()) + 1
                    })
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2

    files_sorted = sorted(files, key=lambda x: int(x.get("size_bytes", 0)), reverse=True)
    likely_high_complexity = sorted(
        [f for f in files if int(f.get("line_count", 0)) >= 300],
        key=lambda x: int(x.get("line_count", 0)), reverse=True,
    )[:100]
    command_inventory: List[Dict[str, object]] = []
    for manifest in manifests:
        parsed = manifest.get("parsed")
        if isinstance(parsed, dict):
            scripts = parsed.get("scripts")
            if isinstance(scripts, dict):
                for name, command in scripts.items():
                    command_inventory.append({"source": manifest["path"], "name": name, "command": command})

    report = {
        "schema_version": "1.0",
        "generated_by": "scan_repository.py",
        "root": str(root),
        "scope": args.scope or ".",
        "safety": {
            "read_only": True,
            "excluded_directories": sorted(DEFAULT_EXCLUDED_DIRS),
            "max_file_bytes": args.max_file_bytes,
            "max_files": args.max_files,
            "secret_values_recorded": False,
        },
        "git": git_status(root),
        "summary": {
            "scanned_file_count": len(files),
            "skipped_large_count": len(skipped_large),
            "skipped_binary_count": len(skipped_binary),
            "total_text_lines": sum(language_lines.values()),
        },
        "tree": build_tree(rel_paths, args.tree_depth),
        "languages": [
            {"language": name, "files": language_files[name], "lines": language_lines[name]}
            for name in sorted(language_files, key=lambda n: (-language_lines[n], n))
        ],
        "suffix_counts": dict(suffix_counts.most_common()),
        "manifests": manifests,
        "verified_commands": command_inventory,
        "entry_candidates": sorted(set(entries)),
        "intent_document_candidates": sorted(set(special_files)),
        "environment_variable_names": sorted(env_vars.values(), key=lambda x: x["name"]),
        "category_findings": {name: values for name, values in sorted(category_findings.items())},
        "todo_fixme_hack": todo_findings,
        "largest_files": files_sorted[:100],
        "high_line_count_files": likely_high_complexity,
        "skipped_large_files": skipped_large[:500],
        "skipped_binary_files": skipped_binary[:500],
        "files": sorted(files, key=lambda x: str(x["path"])),
        "warnings": [
            "Pattern findings are discovery leads, not proof of runtime behavior.",
            "Entry candidates require call-chain or configuration verification by the Agent.",
            "Line count is only a complexity proxy and must not be presented as measured cyclomatic complexity.",
        ],
    }
    json_dump(report, output)
    print(str(output))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
