#!/usr/bin/env python3
"""Validate localized reconstruction documents without changing project files."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, List

from common import json_dump

REQUIRED_FILES = [
    "00-EXECUTIVE-SUMMARY.md", "01-PROJECT-INTENT.md", "02-TECH-STACK.md",
    "03-REPOSITORY-STRUCTURE.md", "04-SYSTEM-ARCHITECTURE.md", "05-MODULE-CATALOG.md",
    "06-FEATURE-CATALOG.md", "07-CORE-WORKFLOWS.md", "08-API-CONTRACTS.md",
    "09-DATA-MODEL.md", "10-FRONTEND-SPEC.md", "11-AUTHORIZATION-AND-SECURITY.md",
    "12-AGENT-AND-LLM-SPEC.md", "13-INTEGRATIONS-AND-EVENTS.md", "14-CONFIGURATION.md",
    "15-BUILD-RUN-DEPLOY.md", "16-TESTING-AND-QUALITY.md", "17-IMPLEMENTATION-PATTERNS.md",
    "18-RECONSTRUCTION-PLAN.md", "19-KNOWN-GAPS.md", "20-REPRODUCIBILITY-AUDIT.md", "INDEX.md",
    "openapi.yaml", "evidence/evidence-index.json", "evidence/scan-report.json",
    "diagrams/system-context.mmd", "diagrams/containers.mmd", "diagrams/components.mmd",
    "diagrams/data-model.mmd",
]

HEADINGS = {
    "zh-CN": {
        "00-EXECUTIVE-SUMMARY.md": ["# 执行摘要", "## 重建就绪度", "## 证据"],
        "01-PROJECT-INTENT.md": ["# 项目意图", "## 声明目标", "## 实际实现", "## 声明与实现差异"],
        "04-SYSTEM-ARCHITECTURE.md": ["# 系统架构", "## 运行时组件", "## 系统边界", "## 证据"],
        "06-FEATURE-CATALOG.md": ["# 功能目录", "## 功能清单", "## 证据"],
        "07-CORE-WORKFLOWS.md": ["# 核心业务流程", "## 流程清单", "## 证据"],
        "08-API-CONTRACTS.md": ["# API 契约", "## API 清单", "## 证据"],
        "09-DATA-MODEL.md": ["# 数据模型", "## 实体、表与集合", "## 关系与事务边界", "## 证据"],
        "18-RECONSTRUCTION-PLAN.md": ["# 项目重建计划", "## 依赖顺序", "## 实施阶段", "## 验收标准"],
        "19-KNOWN-GAPS.md": ["# 已知缺口", "## 未知信息", "## 需要人工确认的问题", "## 失败检查项"],
        "20-REPRODUCIBILITY-AUDIT.md": ["# 可复现性审计", "## 审计摘要", "## 审计矩阵"],
    },
    "en": {
        "00-EXECUTIVE-SUMMARY.md": ["# Executive Summary", "## Reconstruction Readiness", "## Evidence"],
        "01-PROJECT-INTENT.md": ["# Project Intent", "## Declared Intent", "## Implemented Reality", "## Differences"],
        "04-SYSTEM-ARCHITECTURE.md": ["# System Architecture", "## Runtime Components", "## Boundaries", "## Evidence"],
        "06-FEATURE-CATALOG.md": ["# Feature Catalog", "## Feature Inventory", "## Evidence"],
        "07-CORE-WORKFLOWS.md": ["# Core Workflows", "## Workflow Inventory", "## Evidence"],
        "08-API-CONTRACTS.md": ["# API Contracts", "## API Inventory", "## Evidence"],
        "09-DATA-MODEL.md": ["# Data Model", "## Entities", "## Relationships", "## Evidence"],
        "18-RECONSTRUCTION-PLAN.md": ["# Reconstruction Plan", "## Dependency Order", "## Phases", "## Acceptance Criteria"],
        "19-KNOWN-GAPS.md": ["# Known Gaps", "## Unknowns", "## Questions for Humans", "## Failed Checks"],
        "20-REPRODUCIBILITY-AUDIT.md": ["# Reproducibility Audit", "## Audit Summary", "## Audit Matrix"],
    },
}

NOT_APPLICABLE = {
    "zh-CN": "不适用——未发现支持该部分的实现证据。",
    "en": "Not applicable — no supporting implementation was found.",
}
EVIDENCE_HEADER_RE = re.compile(r"(?m)^(?:Evidence|证据)\s*[：:]\s*$")
SECRET_VALUE_RE = re.compile(
    r"(?im)\b(?:api[_-]?key|secret|token|password|passwd|private[_-]?key|cookie)\b\s*[:=]\s*['\"]?[A-Za-z0-9+/=_-]{12,}"
)
MERMAID_START_RE = re.compile(r"```mermaid\s*\n", re.I)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate generated reconstruction documentation and evidence paths.")
    parser.add_argument("--root", default=".", help="Project repository root")
    parser.add_argument("--docs", default="docs/reconstruction", help="Documentation directory relative to root")
    parser.add_argument("--language", choices=("auto", "zh-CN", "en"), default="auto")
    parser.add_argument("--output", help="Optional JSON validation report path")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failure")
    return parser.parse_args()


def detect_language(docs: Path) -> str:
    candidates = [docs / "00-EXECUTIVE-SUMMARY.md", docs / "INDEX.md"]
    for path in candidates:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "# 执行摘要" in text or "# 项目重建规格索引" in text:
            return "zh-CN"
        if "# Executive Summary" in text or "# Reconstruction Specification Index" in text:
            return "en"
    return "zh-CN"


def msg(language: str, zh: str, en: str) -> str:
    return zh if language == "zh-CN" else en


def validate_mermaid(text: str, path: str, errors: List[str], language: str) -> None:
    starts = len(MERMAID_START_RE.findall(text))
    fences = text.count("```")
    if starts and fences % 2 != 0:
        errors.append(msg(language, "%s：Markdown 代码围栏未闭合" % path, "%s: unbalanced Markdown code fences" % path))
    for block in re.findall(r"```mermaid\s*\n(.*?)```", text, flags=re.I | re.S):
        stripped = block.strip()
        if not re.match(r"^(?:flowchart|graph|sequenceDiagram|classDiagram|erDiagram|stateDiagram|C4Context|C4Container|C4Component)\b", stripped):
            errors.append(msg(language, "%s：Mermaid 块缺少可识别的图声明" % path, "%s: Mermaid block has no recognized diagram declaration" % path))
        if stripped.count("[") != stripped.count("]"):
            errors.append(msg(language, "%s：Mermaid 方括号不平衡" % path, "%s: Mermaid block has unbalanced square brackets" % path))


def validate_openapi(path: Path, errors: List[str], warnings: List[str], language: str) -> None:
    if not path.is_file():
        return
    text = path.read_text(encoding="utf-8", errors="replace")
    if not re.search(r"(?m)^openapi:\s*3\.1(?:\.\d+)?\s*$", text):
        errors.append(msg(language, "openapi.yaml：缺少 OpenAPI 3.1 版本", "openapi.yaml: missing OpenAPI 3.1 version"))
    if not re.search(r"(?m)^info:\s*$", text):
        errors.append(msg(language, "openapi.yaml：缺少 info 对象", "openapi.yaml: missing info object"))
    if not re.search(r"(?m)^paths:\s*(?:\{\})?\s*$", text):
        errors.append(msg(language, "openapi.yaml：缺少 paths 对象", "openapi.yaml: missing paths object"))
    try:
        import yaml  # type: ignore
        data = yaml.safe_load(text)
        if not isinstance(data, dict):
            errors.append(msg(language, "openapi.yaml：YAML 根节点必须是映射", "openapi.yaml: YAML root must be a mapping"))
    except ImportError:
        warnings.append(msg(language, "未安装 PyYAML，仅执行 OpenAPI 结构检查", "PyYAML unavailable; OpenAPI validation used structural checks only"))
    except Exception as exc:  # pragma: no cover
        errors.append(msg(language, "openapi.yaml：YAML 解析错误：%s" % exc, "openapi.yaml: YAML parse error: %s" % exc))


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    docs = Path(args.docs)
    if not docs.is_absolute():
        docs = root / docs
    language = detect_language(docs) if args.language == "auto" else args.language
    errors: List[str] = []
    warnings: List[str] = []
    stats: Dict[str, object] = {
        "language": language,
        "files_checked": 0,
        "unknown_markers": 0,
        "ask_user_markers": 0,
        "todo_markers": 0,
    }

    if not docs.is_dir():
        errors.append(msg(language, "文档目录不存在：%s" % docs, "documentation directory does not exist: %s" % docs))
    for rel in REQUIRED_FILES:
        path = docs / rel
        if not path.is_file():
            errors.append(msg(language, "缺少必需文件：%s" % rel, "missing required file: %s" % rel))
            continue
        stats["files_checked"] = int(stats["files_checked"]) + 1
        if path.suffix.lower() in {".md", ".mmd"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            stats["unknown_markers"] = int(stats["unknown_markers"]) + text.count("[UNKNOWN]")
            stats["ask_user_markers"] = int(stats["ask_user_markers"]) + text.count("[ASK USER]")
            stats["todo_markers"] = int(stats["todo_markers"]) + text.count("[TODO]")
            if SECRET_VALUE_RE.search(text):
                errors.append(msg(language, "%s：疑似包含密钥值" % rel, "%s: possible secret value found" % rel))
            validate_mermaid(text, rel, errors, language)
            for heading in HEADINGS[language].get(rel, []):
                if heading not in text:
                    errors.append(msg(language, "%s：缺少必需标题：%s" % (rel, heading), "%s: missing required heading: %s" % (rel, heading)))
            other = "en" if language == "zh-CN" else "zh-CN"
            if rel in HEADINGS[other] and HEADINGS[other][rel][0] in text:
                errors.append(msg(language, "%s：检测到与选定语言不一致的主标题" % rel, "%s: top-level heading conflicts with selected language" % rel))
            if rel not in {"INDEX.md", "19-KNOWN-GAPS.md", "20-REPRODUCIBILITY-AUDIT.md"}:
                if NOT_APPLICABLE[language] not in text and not EVIDENCE_HEADER_RE.search(text):
                    warnings.append(msg(language, "%s：未发现证据块" % rel, "%s: no Evidence block found" % rel))

    evidence_index = docs / "evidence/evidence-index.json"
    if evidence_index.is_file():
        try:
            data = json.loads(evidence_index.read_text(encoding="utf-8"))
            claims = data.get("claims") if isinstance(data, dict) else None
            if not isinstance(claims, list):
                errors.append(msg(language, "evidence-index.json：claims 必须是数组", "evidence/evidence-index.json: 'claims' must be a list"))
            else:
                for index, claim in enumerate(claims):
                    if not isinstance(claim, dict):
                        errors.append(msg(language, "evidence-index 第 %d 项必须是对象" % index, "evidence-index claim %d must be an object" % index))
                        continue
                    confidence = claim.get("confidence")
                    if confidence not in {"High", "Medium", "Low"}:
                        errors.append(msg(language, "evidence-index 第 %d 项的 Confidence 无效" % index, "evidence-index claim %d has invalid confidence" % index))
                    for ev in claim.get("evidence", []):
                        if not isinstance(ev, dict) or "path" not in ev:
                            errors.append(msg(language, "evidence-index 第 %d 项的证据格式错误" % index, "evidence-index claim %d has malformed evidence" % index))
                            continue
                        source = root / str(ev["path"])
                        if not source.exists():
                            errors.append(msg(language, "evidence-index 第 %d 项引用不存在的路径：%s" % (index, ev["path"]), "evidence-index claim %d references missing path: %s" % (index, ev["path"])))
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(msg(language, "evidence-index.json 无效：%s" % exc, "evidence/evidence-index.json: invalid JSON: %s" % exc))

    validate_openapi(docs / "openapi.yaml", errors, warnings, language)
    workflows = docs / "diagrams/workflows"
    if not workflows.is_dir():
        errors.append(msg(language, "缺少必需目录：diagrams/workflows", "missing required directory: diagrams/workflows"))

    report = {
        "schema_version": "1.1",
        "language": language,
        "status": "FAIL" if errors or (args.strict and warnings) else "PASS",
        "errors": errors,
        "warnings": warnings,
        "stats": stats,
    }
    if args.output:
        output = Path(args.output)
        if not output.is_absolute():
            output = root / output
        json_dump(report, output)
    print(json_dump(report), end="")
    return 1 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
