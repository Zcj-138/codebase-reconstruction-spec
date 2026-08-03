# Agent 与 LLM 规格

## Agent 链路清单

| 链路 ID | 入口 | 编排器 | 模型或供应商 | Tools | RAG | Memory | 流式输出 | 证据 |
|---|---|---|---|---|---|---|---|---|

## 端到端链路

对每条链路追踪：用户输入、会话创建、上下文组装、Prompt、模型选择、规划、Tool 调用、Tool 结果、继续推理、流式事件、消息持久化、摘要和长期记忆。

## Prompt 与模型

<Prompt 来源、变量、版本管理；供应商和模型配置、降级策略、限制及结构化输出。不得复制密钥或包含敏感信息的完整 Prompt。>

## Tools、RAG 与 Memory

<Tool Schema、权限、超时、重试、副作用；数据摄取、切分、Embedding、向量库、检索、过滤和排序；记忆选择、压缩、保留和删除。>

## 安全护栏、评估与可观测性

<Prompt Injection 边界、白名单、内容审核、链路追踪、Token 和成本统计、回放及评估测试。>

证据：
- `<构造、注册或调用文件>`
- Symbol: `<链路、Agent 或 Tool>`
- Lines: `<行号范围>`
- Confidence: `<High/Medium/Low>`
