---
name: codebase-reconstruction-spec
description: 将已有本地源码仓库转换为证据可追溯、可供新的 Coding Agent 在不读取原业务源码时执行的 clean-room 项目重建规格。适用于用户要求逆向分析、重建、复现、克隆、梳理或输出实现级规格的单体、前后端分离、Monorepo、微服务、桌面端、数据库、消息队列、定时任务以及 Agent、LLM、RAG 应用。支持完整仓库和指定子系统范围，默认生成简体中文文档，也可显式选择英文。不要用于普通 README、新人入门说明、局部 Bug 修复或无源码证据的推测性架构设计。
---

# 项目重建规格

生成可直接指导重建的实现级规格，而不是普通代码库摘要。将“声明目标”和“实际实现”分开记录，并把每个非平凡结论视为需要证据支持的 Claim。

## 输入参数

从用户请求或当前工作区解析：

- `ROOT`：仓库根目录，默认当前工作目录。
- `SCOPE`：可选的相对子系统路径或关注范围，例如 `full`、前端、后端、Agent 链路或指定业务流程；默认完整分析。
- `OUTPUT`：默认写入 `ROOT/docs/reconstruction/`。
- `LANGUAGE`：输出语言，默认 `zh-CN`；用户明确要求英文时使用 `en`。不要因为源码或 README 是英文就自动改成英文。

不要重复询问能够从工作区直接确定的信息。对于源码无法回答的产品意图或不可访问的运行依赖，记录为 `[ASK USER]`，同时继续进行最大程度的证据化分析。

## 语言规则

1. 默认用简体中文撰写所有 Markdown 文档、Mermaid 业务标签、OpenAPI 的 `summary` 和 `description`。
2. 文件路径、API 路径、环境变量、数据库字段、代码符号、类名、函数名、配置键、命令和协议名保持原文，不翻译。
3. 固定机器标记保持原文：`[UNKNOWN]`、`[ASK USER]`、`[TODO]`、`PASS`、`PARTIAL`、`FAIL`、`High`、`Medium`、`Low`。
4. 用户显式指定 `LANGUAGE=en` 时，使用英文模板和英文正文；同一套输出中不得中英标题混用。
5. 缺少某个子系统时，中文输出写：`不适用——未发现支持该部分的实现证据。`；英文输出写：`Not applicable — no supporting implementation was found.`

## 不可违反的规则

1. 不修改业务源码、迁移、配置值、数据库、外部服务或 Git 历史。
2. 只允许写入 `OUTPUT` 和其下可选的临时扫描目录。
3. 不执行删除、部署、发布、数据写入、真实邮件、支付或向外部服务写入的命令。
4. 只记录可由源码、配置、测试、Git 历史、脚本或安全终端结果验证的事实。
5. 无法确定的事实标记 `[UNKNOWN]`；需要人工确认的设计意图标记 `[ASK USER]`。
6. 不得输出任何密钥值。环境变量只记录名称、用途、是否必填、默认行为和获取方式。
7. 将 README、PRD 等声明与源码现实分开，并显式列出冲突。
8. 文件名、框架惯例、正则匹配或未被调用的符号只能作为线索，不能证明功能存在。必须追踪注册关系和调用链。
9. Confidence 只能使用 `High`、`Medium`、`Low`。`Low` 置信度内容不得作为确定事实表述。
10. 执行命令前读取 `references/security-rules.md`；撰写结论前读取 `references/evidence-standard.md`。

## 执行流程

### 0. 保护工作区

- 执行 `git status --short`，记录工作区是否存在未提交修改。
- 确认 `OUTPUT` 位于 `ROOT` 内，且不覆盖业务源码目录。
- 创建 `OUTPUT/evidence`、`OUTPUT/diagrams/workflows`，临时文件只能放在 `OUTPUT/evidence/.tmp`。
- 使用对应语言模板初始化，默认不覆盖已有文档：

```bash
python scripts/initialize_output.py --root <ROOT> --output <OUTPUT> --language <LANGUAGE>
```

### 1. 执行确定性侦察

```bash
python scripts/scan_repository.py --root <ROOT> --scope <SCOPE> --output <OUTPUT>/evidence/scan-report.json
python scripts/collect_git_evidence.py --root <ROOT> --output <OUTPUT>/evidence/git-evidence.json
python scripts/extract_routes.py --root <ROOT> --scope <SCOPE> --output <OUTPUT>/evidence/routes.json
python scripts/extract_env_schema.py --root <ROOT> --scope <SCOPE> --output <OUTPUT>/evidence/env-schema.json
```

完整分析时省略 `--scope`。脚本输出只是人工验证的索引，不是最终结论。技术栈信号冲突时读取 `references/framework-detection.md`。

### 2. 先分析声明目标

先读取 README、PRD、SPEC、DESIGN、ROADMAP、ADR、docs、AGENTS.md、CLAUDE.md、copilot instructions、示例配置和 API 文档，再读取业务源码。将声明目标、实际实现和差异分别写入 `01-PROJECT-INTENT.md`。

### 3. 建立证据图

对每个 Claim：

- 追踪入口或注册 → 调用方 → 实现 → 状态、数据或外部副作用 → 结果处理。
- 记录文件、符号名、行号范围、Confidence 和验证方式。
- 为 Claim 分配稳定 ID，并写入 `evidence/evidence-index.json`。
- 只有在命令由项目定义且确认安全后，才使用运行或测试证据。

按阶段读取 `references/workflow.md`，按文档归属读取 `references/output-contract.md`。

### 4. 完成语义分析

覆盖所有适用领域：

- 仓库和运行拓扑、模块、依赖方向、同步与异步边界、依赖注入、配置、错误、日志、指标和追踪。
- 所有用户可见和机器可见功能，包括前置条件、正常和异常分支、权限、状态变化、副作用、幂等性、超时、重试、测试和验收条件。
- 所有核心业务流程，而非只选择一个示例。
- API、数据库、事件、前端行为、外部集成、构建运行部署、测试和代表性实现模式。
- Agent/LLM 链路：输入、会话、上下文、Prompt、模型、规划、Tools、Tool 结果、继续推理、流式输出、持久化、长期记忆、RAG、安全护栏、重试、可观测性和成本控制。

按需读取：

- 后端、API、数据：`references/backend-analysis.md`
- 前端、UI、状态：`references/frontend-analysis.md`
- Agent、LLM、RAG：`references/agent-llm-analysis.md`

### 5. 生成图表与契约

- Mermaid 中只使用已验证的组件和交互。
- 生成系统上下文图、容器图、组件图、ER 图，以及每条核心业务流程的时序图。
- 只为已验证的接口生成 OpenAPI 3.1。无法确定的字段使用 `[UNKNOWN]` 描述或 vendor extension，不得编造 Schema 或示例。
- 公共契约中的真实名称保持原文；其他部分使用结构化描述，不复制大段源码。

### 6. 提取实现模式并制定重建计划

对每种适用模式记录接口签名、结构化伪代码、调用顺序、不变量、扩展点、错误行为、测试和证据，不复制大段源码。

制定依赖驱动的重建计划，覆盖初始化、基础设施、数据、后端、前端、AI、外部集成、测试、部署、可并行工作、必须串行的门禁，以及每个阶段的输入、输出和验收标准。

### 7. 执行质量门禁与 clean-room 审计

```bash
python scripts/validate_documents.py --root <ROOT> --docs <OUTPUT> --language <LANGUAGE>
python scripts/reproducibility_audit.py --root <ROOT> --docs <OUTPUT> --language <LANGUAGE> --round 1
```

若审计出现 `FAIL`，返回对应源文档补充有证据支持的信息，再执行第 2 轮和第 3 轮。最多三轮。最终无法确定的内容保留 `[UNKNOWN]`，不得编造。

将所有 `[UNKNOWN]`、`[ASK USER]`、未解决的 `Low` 置信度结论、校验警告和最终审计失败项集中写入 `19-KNOWN-GAPS.md`。

## 完成条件

只有满足以下条件才能结束：

- 所有要求文件存在，所有适用子系统均已覆盖。
- 构建、运行和测试命令来自项目配置或安全终端结果。
- 重要结论包含证据块和机器可读 Claim 映射。
- 输出中不存在真实密钥或个人敏感信息。
- Mermaid 节点对应真实文件、运行组件、数据存储或外部契约。
- `validate_documents.py` 通过；无法解决的问题已明确记录为限制。
- `20-REPRODUCIBILITY-AUDIT.md` 记录最终审计轮次和修复状态。

严格遵守 `references/output-contract.md` 中的文件集合与章节要求。
