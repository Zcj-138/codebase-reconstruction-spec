# 验收测试

执行：

```bash
python tests/run_acceptance_tests.py
```

测试套件会从三类 Fixture 创建一次性 Git 仓库：

1. `web-separated`：React 风格前端和 Express 风格后端。
2. `fastapi-backend`：FastAPI 风格接口、SQLAlchemy 模型和 SQL 迁移。
3. `llm-agent`：Agent、Tool、检索、流式输出和长期记忆信号。

测试会验证确定性扫描、Git 证据、前后端路由、环境变量名称、入口、Agent 和数据库信号、真实路径完整性、密钥值抑制、中文和英文模板初始化、文档门禁以及 clean-room 审计的缺口识别能力。

业务语义和调用链文档由 Agent 完成，而不是由 Python 脚本推测。自动化测试验证证据基础和质量门禁；叙述准确性和重建价值仍需要真实仓库试用。
