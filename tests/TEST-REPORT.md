# 测试报告

日期：2026-08-03

## 测试结果

执行命令：

```bash
python tests/run_acceptance_tests.py
```

全部通过：

- PASS `test_help`
- PASS `test_web`
- PASS `test_fastapi`
- PASS `test_llm`
- PASS `test_templates_and_gates`
- 总结果：`ALL ACCEPTANCE TESTS PASSED`

## 本轮新增验证

- `initialize_output.py` 默认生成 `zh-CN` 简体中文模板。
- 默认中文输出不包含英文主标题 `# Executive Summary`。
- 中文文档能够通过中文必填章节、双语证据块和 OpenAPI 质量门禁。
- `reproducibility_audit.py` 能生成中文 `20-REPRODUCIBILITY-AUDIT.md`。
- 显式指定 `--language en` 时仍能生成并验证完整英文文档。
- 中文和英文模板都能识别未完成内容为 `PARTIAL` 或 `FAIL`，不会错误声称已经可复现。

## 既有保证

- 所有 Python 脚本能够编译并支持 `--help`。
- Web 前后端、FastAPI 后端和 Agent/RAG 三类一次性仓库均能成功扫描。
- 能识别 Git、路由、入口、环境变量、数据库或 ORM，以及 Agent/LLM 信号。
- 扫描报告中的源码路径都真实存在。
- 测试中的伪密钥值不会写入 JSON 输出。
- 文档模板树可以完整初始化。
- 可复现性审计能够发现模板尚未填充的重建缺口。

## 能力边界

测试套件主要验证确定性提取、语言切换和质量门禁。业务语义、完整调用链及最终重建规格的准确性仍由执行 Skill 的 Agent 基于真实仓库证据完成。
