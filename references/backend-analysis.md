# 后端、API 与数据分析

## 接口

解析组合路由前缀、中间件、Interceptor、Filter、鉴权 Guard、校验 Schema 或 DTO、Handler、Service 或领域逻辑、Repository 或 Client、事务、事件发送、响应序列化和错误映射。

对每个接口记录 Method、Path、鉴权、Headers、Path、Query、Body、Response Schema、状态码、错误包络、分页、幂等性、限流、调用方、Handler 和测试。请求响应示例只能来自 Fixture、测试、文档或安全的本地执行，并标明来源。

## 数据

迁移和数据库 Schema 的优先级高于推测的 ORM 行为。记录类型、可空性、默认值、主键、外键、唯一约束、索引、枚举或 Check 约束、级联、软删除、时间字段、读写模块和生命周期。应用层约束与数据库约束分开记录。

## 异步任务与事件

追踪生产者、Broker、Topic、Queue 或 Event、Payload 构造和 Schema、消费者注册、Handler、Ack、Retry、Backoff、DLQ、顺序性、去重或幂等性和失败可观测性。

## 运行与运维

只记录出现在脚本、Manifest、Make 或 Task 文件、容器配置或 CI 中的命令。将“只在配置中发现”与“实际成功执行”分开。启动依赖和健康检查必须来自显式配置。
