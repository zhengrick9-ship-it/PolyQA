# Poly Q&A v3

分工与任务管理工具。V3 的核心变化只有一项：后端通过 MiniMax Anthropic 兼容接口调用模型，直接读取整理后的 MD 文档回答，不再依赖预索引、正则拆解或 JSON 中间层。

## 目录

```text
PolyQAv3/
├── 启动区/               # 启动/停止脚本
├── backend/             # FastAPI 后端
├── frontend/            # Next.js 前端
├── v3/
│   ├── data/
│   │   ├── source/      # 源文件区
│   │   └── quick/       # 模型直接读取区
│   └── README.md
└── PROJECT_OVERVIEW.md
```

## 数据目录

- `v3/data/source/`
  - `项目分工表20260421.xlsx`
  - `财务管理部2026年重点工作推进计划表202604201400.xlsx`
- `v3/data/quick/`
  - `项目分工表20260421.md`
  - `财务部2026年工作目标.md`
  - `财务部2026年重点工作_完整版.md`

## 启动

- 后端：`启动区/启动服务.bat`
- 前端地址：`http://192.168.101.218:3000`
- 后端地址：`http://192.168.101.218:8001`

## V3 规则

1. 模型直接读取 `quick` 目录下的完整 MD 文档。
2. 不再生成 `work_allocation_yy.txt`、`tasks_pending_cw.txt`、`*.json` 预索引文件。
3. 若后续更新数据，优先替换 `source` 和 `quick` 中的对应文件，不要先改后端逻辑。
4. 模型调用走 MiniMax Anthropic 兼容接口，配置放在 `backend/.env`。
