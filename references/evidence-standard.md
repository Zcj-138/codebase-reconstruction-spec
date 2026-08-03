# 证据标准

## Claim 格式

使用稳定的 Claim ID，例如 `ARCH-001`、`FEATURE-014`、`API-008` 或 `AGENT-005`。

```text
证据：
- path/to/file.ts
- Symbol: ClassName.methodName
- Lines: 120-168
- Validation: 静态注册和调用链追踪
- Confidence: High
```

存在多个来源时，将路径、符号和行号作为一组重复记录。路径必须相对于仓库根目录。行号以当前分析版本为准，并在执行摘要中记录 Git Commit。

## Confidence

- **High：** 直接实现、配置、迁移、测试或安全运行结果足以证明结论。
- **Medium：** 多个间接证据相互一致，但注册、结果处理或运行验证不完整。
- **Low：** 只有候选或弱证据，需要人工确认。只能表述为可能性，并集中到已知缺口。

冲突证据不得通过“平均”消除，必须显式记录冲突。

## 机器可读索引

`evidence/evidence-index.json` 使用以下结构：

```json
{
  "schema_version": "1.0",
  "repository_revision": "<git commit or [UNKNOWN]>",
  "claims": [
    {
      "id": "API-001",
      "document": "08-API-CONTRACTS.md",
      "statement": "POST /sessions 创建会话。",
      "confidence": "High",
      "evidence": [
        {"path": "src/routes/session.ts", "symbol": "createSession", "lines": "20-61"}
      ],
      "validation": ["route registration", "handler trace", "test"]
    }
  ]
}
```

校验时，每个索引路径都必须真实存在。不得把目录或猜测路径当作文件证据。

## 声明目标与实际实现

对证据来源进行分类：

- `intent`：README、PRD、Roadmap、ADR、说明文档和 Commit Subject。
- `implementation`：源码、迁移、配置和生成的 Schema。
- `verification`：测试、安全终端命令和运行时 Trace。

意图证据只能证明维护者声称什么，不能证明系统实际做了什么。两者不一致时，应将差异作为重要发现记录。
