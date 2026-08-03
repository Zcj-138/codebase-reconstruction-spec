# 前端重建分析

对每个页面路由，必须证明路由注册或文件系统路由、布局嵌套、Guard、Loader 或 Action 行为以及实际渲染组件。

记录：

- URL、路由参数、Query 参数、重定向和权限。
- 页面布局和主要组件层级。
- 会影响状态的用户操作、键盘和指针行为。
- 表单字段、初始值、校验时机和提示、提交状态。
- Loading、Skeleton、Empty、Error、Retry、Optimistic、Success 和 Offline 状态。
- API 或 RPC 调用、请求取消、SSE、WebSocket 和流式处理。
- 全局 Store、服务端缓存、组件本地状态、URL 状态、LocalStorage 和 SessionStorage。
- 只有在样式或配置存在证据时才记录响应式断点。
- 由语义元素、ARIA、焦点管理和测试证明的可访问性行为。
- 重建行为所需的关键资源、图标、文案和视觉 Token。

不能根据组件名称推测视觉设计。只有项目中存在且可安全读取时，才使用截图、快照和资源证据。区分测试强制要求的行为和偶然样式。
