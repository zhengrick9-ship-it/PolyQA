# PolyQAv2 测试版修复交接说明

本文件用于指导 Kimi Code 继续修改 `G:\AI\Project\PolyQAv2`。

当前阶段定位：
- 这是测试版
- 优先保证主流程可用
- 不处理细枝末节
- 不做大架构重构
- 不引入向量库、embedding 或传统 RAG
- 保持“网页入口 + 中间层转发 + 本地 Agent 回答”的方向

## 修改原则

1. 只修影响当前测试体验和产品主流程的问题。
2. 不要扩大范围，不要顺手重写认证、安全体系或部署方式。
3. 对测试版可暂缓的问题，先不处理。
4. 修改后说明每项变更解决了什么问题，以及如何验证。

## 本轮必须修复的 4 个核心问题

### 1. 打通来源文件追踪

当前问题：
- `backend/app/services/agent_service.py` 的提示词要求不要输出 JSON 代码块
- 但 `_parse_structured_response()` 又优先依赖 ```json``` 来提取 `source_files`
- 前端 `frontend/app/chat/page.tsx` 也没有把来源文件展示出来

修复要求：
- 统一来源输出格式，不要继续依赖 JSON 代码块
- 建议采用固定结尾格式，例如：
  `【来源：文件A；文件B】`
- 后端稳定解析 `source_files`
- `source_files` 以列表形式返回给前端，不要继续把 JSON 字符串直接透传给页面
- 前端聊天页显示来源文件，位置放在助手回答下方即可，不必复杂设计

目标结果：
- 用户能在每条助手回答下看到来源文件
- 后端和前端的数据结构一致

### 2. 不要把内部错误直接暴露给前端

当前问题：
- `backend/app/services/agent_service.py`
- `backend/app/routers/chat.py`
- 会把 stderr、异常文本、本机路径、CLI 细节直接回给用户

修复要求：
- 用户侧只返回通用错误文案，例如：
  `抱歉，当前处理失败，请稍后重试。`
- 详细错误只打印到后端日志即可
- 不要把本地路径、命令行输出、堆栈信息暴露到网页

目标结果：
- 前端不再看到底层 agent 的运行细节
- 排查问题时仍可在后端日志看到真实报错

### 3. 修复聊天上下文重复

当前问题：
- `backend/app/routers/chat.py`
- 现在逻辑是先保存用户消息，再取最近消息，再把 `request.message` 单独传给 agent
- 这样当前问题会同时出现在 `session_context` 和 `question` 中

修复要求：
- 保证 agent 只收到一次当前问题
- 可以任选一种方式：
  - `session_context` 不包含最新用户消息，只把它单独作为 `question`
  - 或者 `question` 为空，只使用统一上下文
- 但最终只能保留一种

目标结果：
- 避免回答重复、冗长或误判

### 4. 收一收会话接口设计

当前问题：
- `backend/app/routers/chat.py`
- `list_sessions` 还要求前端传 `user_id`
- `create_session` 也依赖前端传 `user_id`
- 但后端其实已经有 `current_user`

修复要求：
- `list_sessions` 直接使用当前登录用户，不再接受前端 `user_id`
- `create_session` 后端直接绑定 `current_user.id`
- 前端去掉对 `user_id` 的依赖
- 保持当前测试版体验不变

目标结果：
- 前端调用更简单
- 减少无意义的用户参数透传

## 可以顺手修，但不要扩散的内容

这些可以在不明显增加范围的前提下顺手修掉：

1. `backend/app/routers/auth.py` 中的 DEBUG `print`
2. `backend/app/core/config.py` 和默认知识目录的旧路径引用
3. `schemas.py` 中 `source_files` 的类型定义不一致问题

## 这轮先不要处理的内容

以下问题已经知道，但测试版先不动：

1. 强权限控制
2. agent 真正的沙箱隔离
3. 本地文件系统硬约束
4. 开放注册问题
5. `localStorage` 存 token 的安全问题
6. SQLite 外键级联和更完整的数据清理
7. 更严格的生产级安全要求

## 修改后请输出

请在完成后整理一份简短说明，至少包含：

1. 修改了哪些文件
2. 每项修改解决了什么问题
3. 如何验证
4. 还有哪些已知问题本轮未处理

## 额外提醒

- 不要按旧的向量检索、embedding、RAG 路线继续扩展
- 不要引入新的大模块
- 不要为了“更优雅”重写大量代码
- 当前目标是把测试版核心链路修顺
