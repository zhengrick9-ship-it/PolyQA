# Poly Q&A v3 - 项目概览

**版本**: 3.0  
**最后更新**: 2026-04-21  
**当前状态**: V3 结构已创建，查询逻辑切换为“MiniMax 直接读取文档”

## 目标

在保留现有 Web 产品形态的前提下，把问答链路简化为：

1. 后端读取 `v3/data/quick/` 中的整理后 MD 文档
2. 将完整文档内容提供给 Kimi
3. MiniMax 模型直接根据文档回答用户问题

## V3 与 V2 的差异

- 保留：前端页面、登录认证、会话管理、消息存储
- 变更：知识查询逻辑
- 删除依赖：本地 Kimi CLI、预索引 JSON、规则拆解、查询前正则提取

## 数据文件

### source
- [项目分工表20260421.xlsx](G:\AI\Project\PolyQAv3\v3\data\source\项目分工表20260421.xlsx)
- [财务管理部2026年重点工作推进计划表202604201400.xlsx](G:\AI\Project\PolyQAv3\v3\data\source\财务管理部2026年重点工作推进计划表202604201400.xlsx)

### quick
- [项目分工表20260421.md](G:\AI\Project\PolyQAv3\v3\data\quick\项目分工表20260421.md)
- [财务部2026年工作目标.md](G:\AI\Project\PolyQAv3\v3\data\quick\财务部2026年工作目标.md)
- [财务部2026年重点工作_完整版.md](G:\AI\Project\PolyQAv3\v3\data\quick\财务部2026年重点工作_完整版.md)
