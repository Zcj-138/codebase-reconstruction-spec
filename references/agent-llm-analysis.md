# Agent、LLM、RAG 与记忆分析

对每条可达链路进行端到端追踪：

`用户输入 → 会话创建 → 上下文组装 → Prompt 或 Messages → 模型或供应商选择 → 规划或编排 → Tool 选择 → Tool 调用 → Tool 结果标准化 → 继续推理 → 流式事件 → 持久化 → 摘要或长期记忆`

每个阶段记录：

- 入口和会话或对话标识。
- System、Developer、User Prompt 来源、模板变量和版本管理。
- Provider 和 Model 配置、降级策略、Temperature、Token 限制和结构化输出。
- 编排图或状态机、停止条件和最大迭代次数。
- Tool Schema、授权、输入校验、超时、重试、副作用和错误转换。
- RAG 摄取、切分、Embedding 模型、Store 或 Index、检索过滤、排序和引用。
- 流式协议和事件类型、取消、部分持久化和恢复行为。
- Message、Trace、Run、Tool Call、Memory、Summary 和 Feedback 存储。
- Memory 选择、压缩、淘汰、隐私和删除。
- Guardrail、内容审核、Prompt Injection 边界、Tool 白名单和密钥边界。
- 可观测性、评估、Token 或成本统计、回放和测试 Fixture。

类名叫 `Agent`、`Tool` 或 `Memory` 并不能证明链路实际启用。必须确认构造或注册，以及至少一个可达调用。不得复制包含密钥或个人信息的私有 Prompt，只能描述结构并引用来源。
