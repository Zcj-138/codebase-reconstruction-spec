#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SCRIPTS = SKILL / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures"


def run(args, cwd=None, expect=0):
    completed = subprocess.run(
        [sys.executable] + [str(a) for a in args],
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if completed.returncode != expect:
        raise AssertionError(
            "command failed (%s != %s): %s\nstdout:\n%s\nstderr:\n%s"
            % (completed.returncode, expect, args, completed.stdout, completed.stderr)
        )
    return completed


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def init_git(repo: Path):
    subprocess.run(["git", "init", "-q"], cwd=str(repo), check=True)
    subprocess.run(["git", "config", "user.email", "fixture@example.invalid"], cwd=str(repo), check=True)
    subprocess.run(["git", "config", "user.name", "Fixture"], cwd=str(repo), check=True)
    subprocess.run(["git", "add", "."], cwd=str(repo), check=True)
    subprocess.run(["git", "commit", "-qm", "initial fixture"], cwd=str(repo), check=True)


def assert_real_paths(report, repo: Path):
    for item in report.get("files", []):
        assert (repo / item["path"]).exists(), item["path"]
    for findings in report.get("category_findings", {}).values():
        for finding in findings:
            assert (repo / finding["path"]).exists(), finding["path"]


def exercise_fixture(name: str):
    with tempfile.TemporaryDirectory(prefix="reconstruction-test-") as tmp:
        repo = Path(tmp) / name
        shutil.copytree(FIXTURES / name, repo)
        init_git(repo)
        out = repo / "docs" / "reconstruction" / "evidence"
        out.mkdir(parents=True)
        run([SCRIPTS / "scan_repository.py", "--root", repo, "--output", out / "scan-report.json", "--hash-files"])
        run([SCRIPTS / "collect_git_evidence.py", "--root", repo, "--output", out / "git-evidence.json"])
        run([SCRIPTS / "extract_routes.py", "--root", repo, "--output", out / "routes.json"])
        run([SCRIPTS / "extract_env_schema.py", "--root", repo, "--output", out / "env-schema.json"])
        scan = load(out / "scan-report.json")
        routes = load(out / "routes.json")
        env = load(out / "env-schema.json")
        git = load(out / "git-evidence.json")
        assert scan["summary"]["scanned_file_count"] > 0
        assert git["is_git_repository"] is True
        assert_real_paths(scan, repo)
        serialized = json.dumps({"scan": scan, "routes": routes, "env": env})
        assert "sk-test-secret-must-not-appear" not in serialized
        return scan, routes, env


def test_web():
    scan, routes, env = exercise_fixture("web-separated")
    assert any(m["path"] == "package.json" for m in scan["manifests"])
    assert any(r["path"] == "/api/users" for r in routes["backend_routes"])
    assert any(r["path"] == "/login" for r in routes["frontend_routes"])
    names = {v["name"] for v in env["variables"]}
    assert {"PORT", "DATABASE_URL", "API_BASE_URL"}.issubset(names)


def test_fastapi():
    scan, routes, env = exercise_fixture("fastapi-backend")
    assert "app/main.py" in scan["entry_candidates"]
    assert any(r["path"] == "/items/{item_id}" for r in routes["backend_routes"])
    assert scan["category_findings"]["database_orm"]


def test_llm():
    scan, routes, env = exercise_fixture("llm-agent")
    assert scan["category_findings"]["agent_llm"]
    assert any(r["path"] == "/chat" for r in routes["backend_routes"])
    names = {v["name"] for v in env["variables"]}
    assert {"OPENAI_API_KEY", "LLM_MODEL", "VECTOR_STORE_URL"}.issubset(names)
    api = next(v for v in env["variables"] if v["name"] == "OPENAI_API_KEY")
    assert api["sensitive_name"] is True


def test_templates_and_gates():
    with tempfile.TemporaryDirectory(prefix="reconstruction-docs-") as tmp:
        repo = Path(tmp) / "repo"
        repo.mkdir()

        # Simplified Chinese is the default and must pass localized gates.
        run([SCRIPTS / "initialize_output.py", "--root", repo])
        zh_docs = repo / "docs/reconstruction"
        zh_summary = (zh_docs / "00-EXECUTIVE-SUMMARY.md").read_text(encoding="utf-8")
        assert "# 执行摘要" in zh_summary
        assert "# Executive Summary" not in zh_summary
        scan_path = zh_docs / "evidence/scan-report.json"
        run([SCRIPTS / "scan_repository.py", "--root", repo, "--output", scan_path])
        validated = run([SCRIPTS / "validate_documents.py", "--root", repo, "--language", "zh-CN"])
        validation = json.loads(validated.stdout)
        assert validation["status"] == "PASS", validation
        assert validation["language"] == "zh-CN"
        run([SCRIPTS / "reproducibility_audit.py", "--root", repo, "--language", "zh-CN", "--round", "1"])
        zh_audit_md = (zh_docs / "20-REPRODUCIBILITY-AUDIT.md").read_text(encoding="utf-8")
        assert "# 可复现性审计" in zh_audit_md
        zh_audit = load(zh_docs / "evidence/reproducibility-audit.json")
        assert zh_audit["language"] == "zh-CN"
        assert zh_audit["counts"]["PARTIAL"] > 0 or zh_audit["counts"]["FAIL"] > 0

        # English remains available only when explicitly requested.
        en_docs = repo / "docs/reconstruction-en"
        run([SCRIPTS / "initialize_output.py", "--root", repo, "--output", "docs/reconstruction-en", "--language", "en"])
        en_summary = (en_docs / "00-EXECUTIVE-SUMMARY.md").read_text(encoding="utf-8")
        assert "# Executive Summary" in en_summary
        en_scan = en_docs / "evidence/scan-report.json"
        run([SCRIPTS / "scan_repository.py", "--root", repo, "--output", en_scan])
        validated_en = run([SCRIPTS / "validate_documents.py", "--root", repo, "--docs", "docs/reconstruction-en", "--language", "en"])
        validation_en = json.loads(validated_en.stdout)
        assert validation_en["status"] == "PASS", validation_en
        assert validation_en["language"] == "en"
        run([
            SCRIPTS / "reproducibility_audit.py", "--root", repo,
            "--docs", "docs/reconstruction-en", "--language", "en", "--round", "1",
            "--output", "docs/reconstruction-en/20-REPRODUCIBILITY-AUDIT.md",
            "--json-output", "docs/reconstruction-en/evidence/reproducibility-audit.json",
        ])
        en_audit_md = (en_docs / "20-REPRODUCIBILITY-AUDIT.md").read_text(encoding="utf-8")
        assert "# Reproducibility Audit" in en_audit_md


def test_help():
    for script in sorted(SCRIPTS.glob("*.py")):
        result = subprocess.run([sys.executable, str(script), "--help"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        assert result.returncode == 0, (script, result.stderr)
        assert "usage:" in result.stdout.lower(), script


def main():
    tests = [test_help, test_web, test_fastapi, test_llm, test_templates_and_gates]
    for test in tests:
        test()
        print("PASS", test.__name__)
    print("ALL ACCEPTANCE TESTS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
