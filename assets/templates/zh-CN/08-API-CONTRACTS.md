# API 契约

## API 清单

| API ID | 方法 | 路径 | 鉴权 | 处理函数 | 调用方 | OpenAPI operation | 证据 |
|---|---|---|---|---|---|---|---|

### API-001 — `<METHOD /path>`

- Headers：`<名称、类型、是否必填>`
- Path 参数：`<Schema>`
- Query 参数：`<Schema、默认值和分页>`
- Request Body：`<Schema、校验和示例来源>`
- Response Body：`<状态码、Schema 和响应头>`
- 错误格式：`<状态码、错误码、消息和详情>`
- 幂等性和限流：`<已验证行为或 [UNKNOWN]>`
- 处理函数和调用链：`<符号名>`
- 测试：`<路径>`

## OpenAPI 覆盖情况

<说明哪些操作已写入 `openapi.yaml`，并解释未纳入的原因。>

## 证据

证据：
- `<路由注册位置>`
- Symbol: `<处理函数>`
- Lines: `<行号范围>`
- Confidence: `<High/Medium/Low>`
