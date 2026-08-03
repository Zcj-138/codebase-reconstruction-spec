#!/usr/bin/env python3
"""Audit whether localized documentation supports clean-room reconstruction."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

from common import json_dump

CHECKS = [
    ("technical_stack", {"zh-CN": "确定完整技术栈", "en": "Determine complete technical stack"}, ["02-TECH-STACK.md", "15-BUILD-RUN-DEPLOY.md"], [["运行时", "runtime"], ["版本", "version"], ["包管理", "package manager"]]),
    ("directory_structure", {"zh-CN": "创建目录结构", "en": "Create directory structure"}, ["03-REPOSITORY-STRUCTURE.md", "18-RECONSTRUCTION-PLAN.md"], [["目录", "directory"], ["模块", "module"]]),
    ("database", {"zh-CN": "创建数据库或 Schema", "en": "Create database/schema"}, ["09-DATA-MODEL.md"], [["实体", "entity", "表"], ["字段", "field"], ["关系", "relationship"]]),
    ("interfaces", {"zh-CN": "定义全部接口", "en": "Define all interfaces"}, ["08-API-CONTRACTS.md", "13-INTEGRATIONS-AND-EVENTS.md"], [["方法", "method"], ["路径", "path"], ["request", "请求"], ["response", "响应"]]),
    ("business_flows", {"zh-CN": "实现核心业务流程", "en": "Implement core business flows"}, ["06-FEATURE-CATALOG.md", "07-CORE-WORKFLOWS.md"], [["正常流程", "normal flow"], ["失败", "failure"], ["状态", "state"]]),
    ("frontend", {"zh-CN": "还原关键页面行为", "en": "Reproduce key page behavior"}, ["10-FRONTEND-SPEC.md"], [["路由", "route"], ["loading"], ["error"], ["success"]]),
    ("configuration", {"zh-CN": "配置运行环境", "en": "Configure environments"}, ["14-CONFIGURATION.md"], [["环境变量", "variable"], ["必填", "required"], ["默认", "default"]]),
    ("run_project", {"zh-CN": "构建并运行项目", "en": "Build and run project"}, ["15-BUILD-RUN-DEPLOY.md"], [["初始化", "install"], ["构建", "build"], ["运行", "run"], ["端口", "port"]]),
    ("acceptance_tests", {"zh-CN": "编写验收测试", "en": "Write acceptance tests"}, ["16-TESTING-AND-QUALITY.md", "18-RECONSTRUCTION-PLAN.md"], [["验收", "acceptance"], ["测试", "test"]]),
    ("agent_llm", {"zh-CN": "在适用时重建 Agent/LLM 链路", "en": "Reconstruct Agent/LLM chain when applicable"}, ["12-AGENT-AND-LLM-SPEC.md"], [["prompt"], ["model", "模型"], ["tool"], ["memory", "记忆"]]),
]
UNKNOWN_RE = re.compile(r"\[(UNKNOWN|ASK USER|TODO)\]")
EVIDENCE_RE = re.compile(r"(?m)^(?:Evidence|证据)\s*[：:]\s*$")
NOT_APPLICABLE = {
    "zh-CN": "不适用——未发现支持该部分的实现证据。",
    "en": "Not applicable — no supporting implementation was found.",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a localized clean-room reproducibility audit.")
    parser.add_argument("--root", default=".")
    parser.add_argument("--docs", default="docs/reconstruction")
    parser.add_argument("--language", choices=("auto", "zh-CN", "en"), default="auto")
    parser.add_argument("--output", default="docs/reconstruction/20-REPRODUCIBILITY-AUDIT.md")
    parser.add_argument("--json-output", default="docs/reconstruction/evidence/reproducibility-audit.json")
    parser.add_argument("--round", type=int, default=1, choices=(1, 2, 3))
    return parser.parse_args()


def detect_language(docs: Path) -> str:
    summary = docs / "00-EXECUTIVE-SUMMARY.md"
    if summary.is_file():
        text = summary.read_text(encoding="utf-8", errors="replace")
        if "# Executive Summary" in text:
            return "en"
    return "zh-CN"


def has_group(combined: str, alternatives: Sequence[str]) -> bool:
    lower = combined.lower()
    return any(item.lower() in lower for item in alternatives)


def status_for(texts: List[str], groups: Sequence[Sequence[str]], not_applicable: bool) -> Tuple[str, List[str]]:
    combined = "\n".join(texts)
    if not_applicable:
        return "PASS", []
    missing = ["/".join(group) for group in groups if not has_group(combined, group)]
    placeholders = UNKNOWN_RE.findall(combined)
    has_evidence = bool(EVIDENCE_RE.search(combined))
    if not combined.strip() or len(missing) == len(groups):
        return "FAIL", missing
    if missing or placeholders or not has_evidence:
        return "PARTIAL", missing
    return "PASS", []


def main() -> int:
    args = parse_args()
    root = Path(args.root).expanduser().resolve()
    docs = Path(args.docs)
    if not docs.is_absolute():
        docs = root / docs
    language = detect_language(docs) if args.language == "auto" else args.language
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output
    json_output = Path(args.json_output)
    if not json_output.is_absolute():
        json_output = root / json_output
    if not docs.is_dir():
        print("error: documentation directory does not exist", file=sys.stderr)
        return 2

    results: List[Dict[str, object]] = []
    for check_id, titles, files, groups in CHECKS:
        texts: List[str] = []
        missing_files: List[str] = []
        na = False
        for rel in files:
            path = docs / rel
            if not path.is_file():
                missing_files.append(rel)
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            texts.append(text)
            if NOT_APPLICABLE[language] in text:
                na = True
        status, missing_terms = status_for(texts, groups, na and len(files) == 1)
        if missing_files:
            status = "FAIL"
        gaps: List[str] = []
        if missing_files:
            gaps.append(("缺少文档：" if language == "zh-CN" else "Missing documents: ") + ", ".join(missing_files))
        if missing_terms:
            gaps.append(("缺少明确覆盖：" if language == "zh-CN" else "Insufficient explicit coverage for: ") + ", ".join(missing_terms))
        if any(UNKNOWN_RE.search(text) for text in texts):
            gaps.append("包含尚未解决的 [UNKNOWN]、[ASK USER] 或 [TODO]。" if language == "zh-CN" else "Contains unresolved [UNKNOWN], [ASK USER], or [TODO] markers.")
        results.append({
            "id": check_id,
            "check": titles[language],
            "status": status,
            "missing_information": gaps or (["结构审计未发现缺口。"] if language == "zh-CN" else ["None detected by structural audit."]),
            "supplement_target": files,
            "evidence": files,
        })

    counts = {status: sum(1 for item in results if item["status"] == status) for status in ("PASS", "PARTIAL", "FAIL")}
    if language == "zh-CN":
        lines = [
            "# 可复现性审计", "", "## 审计摘要", "",
            "- 轮次：%d / 3" % args.round,
            "- PASS：%d" % counts["PASS"],
            "- PARTIAL：%d" % counts["PARTIAL"],
            "- FAIL：%d" % counts["FAIL"],
            "- 规则：每个 FAIL 都必须在下一轮审计前返回对应文档补充。", "",
            "## 审计矩阵", "",
            "| 检查项 | 状态 | 缺失信息 | 应补充文档 | 证据 |",
            "|---|---|---|---|---|",
        ]
    else:
        lines = [
            "# Reproducibility Audit", "", "## Audit Summary", "",
            "- Round: %d of 3" % args.round,
            "- PASS: %d" % counts["PASS"],
            "- PARTIAL: %d" % counts["PARTIAL"],
            "- FAIL: %d" % counts["FAIL"],
            "- Rule: FAIL items require returning to the named source document before the next audit round.", "",
            "## Audit Matrix", "",
            "| Check | Status | Missing information | Supplement target | Evidence |",
            "|---|---|---|---|---|",
        ]
    for item in results:
        lines.append("| %s | %s | %s | %s | %s |" % (
            item["check"], item["status"], "<br>".join(item["missing_information"]),
            "<br>".join(item["supplement_target"]), "<br>".join(item["evidence"]),
        ))
    if language == "zh-CN":
        lines.extend(["", "## 只能从源码获知的信息风险", "", "列出仅凭文档仍无法确定的行为。不得编造，使用 `[UNKNOWN]`。", "", "## 必需修复项", ""])
        for item in results:
            if item["status"] != "PASS":
                lines.append("- **%s（%s）：** 补充 %s。" % (item["check"], item["status"], ", ".join(item["supplement_target"])))
        if counts["PARTIAL"] == 0 and counts["FAIL"] == 0:
            lines.append("- 无。结构化 clean-room 检查通过；语义正确性仍取决于证据质量。")
        lines.extend(["", "证据：", "- docs/reconstruction/evidence/reproducibility-audit.json", "- Confidence: High", ""])
    else:
        lines.extend(["", "## Source-code-only Knowledge Risks", "", "List behavior that still requires original business source. Use `[UNKNOWN]` rather than inventing details.", "", "## Required Remediation", ""])
        for item in results:
            if item["status"] != "PASS":
                lines.append("- **%s (%s):** supplement %s." % (item["check"], item["status"], ", ".join(item["supplement_target"])))
        if counts["PARTIAL"] == 0 and counts["FAIL"] == 0:
            lines.append("- None. Structural clean-room checks passed; semantic correctness still depends on cited evidence quality.")
        lines.extend(["", "Evidence:", "- docs/reconstruction/evidence/reproducibility-audit.json", "- Confidence: High", ""])

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    report = {"schema_version": "1.1", "language": language, "round": args.round, "counts": counts, "results": results}
    json_dump(report, json_output)
    print(str(output))
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
