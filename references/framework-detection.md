# 框架与拓扑识别

必须同时使用依赖清单和框架启动或注册代码。精确版本优先来自锁文件或解析后的构建元数据；清单中的宽泛版本范围不能当作精确安装版本。

## 强证据

- Node：package manifest、锁文件以及 import 或启动证据。
- Python：pyproject、requirements 或锁文件，加 import 或入口证据。
- Java/Kotlin：Maven 或 Gradle 模块，加 application plugin 或 main class。
- .NET：solution 或 project 文件，加 target framework 和 Program 或 Host 配置。
- Go、Rust、PHP、Ruby：模块或包清单，加可执行入口。
- 前端：Bundler 或框架依赖，加真实的 App 挂载或框架配置。
- 桌面端：Electron、Tauri 或 Native 清单，加 main、preload、renderer 或命令注册。
- Monorepo：workspace 清单、构建图或编排器配置。
- 微服务：独立部署入口和配置，加服务通信或部署证据。

## 架构模式结论

不能仅凭目录名就断定 Clean Architecture、Hexagonal、CQRS、事件驱动、微服务或 MVC。需要多处依赖方向和控制流证据。若项目混合多种模式，应描述实际观察到的边界，而不是强行套用标签。

## 冲突处理

当清单、锁文件、生成文件和运行配置不一致时：

1. 记录每个来源及其版本。
2. 已安装版本优先使用运行解析结果或锁文件证据。
3. 活跃组件优先使用实际注册或启动代码。
4. 旧配置或未使用配置在可达性被证明前只能作为缺口记录。
