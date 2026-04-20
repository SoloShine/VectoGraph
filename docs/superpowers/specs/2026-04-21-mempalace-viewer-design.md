# MemPalace Viewer — Design Spec

## 概述

MemPalace Viewer 是一个本地 Web 应用，用于可视化浏览和搜索 MemPalace 中存储的 AI 记忆数据。后端 FastAPI 直接读取 ChromaDB，前端 Vue 3 + TypeScript 提供四个核心页面。

## 技术栈

- **后端**：FastAPI + uvicorn + chromadb + mempalace
- **前端**：Vue 3 + TypeScript + Vue Router + ECharts + Vite
- **样式**：暗色主题，CSS 变量

## 项目结构

```
D:/Project/mempalace-viewer/
├── backend/
│   ├── main.py              # FastAPI 入口 + 路由
│   ├── palace_reader.py     # ChromaDB 读取层
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── vite.config.ts
│   ├── package.json
│   ├── src/
│   │   ├── App.vue
│   │   ├── main.ts
│   │   ├── router/index.ts
│   │   ├── views/
│   │   │   ├── OverviewView.vue
│   │   │   ├── BrowserView.vue
│   │   │   ├── SearchView.vue
│   │   │   └── GraphView.vue
│   │   ├── components/
│   │   │   ├── Sidebar.vue
│   │   │   ├── WingCard.vue
│   │   │   ├── RoomList.vue
│   │   │   ├── DrawerCard.vue
│   │   │   └── SearchBar.vue
│   │   ├── types/index.ts
│   │   └── styles/main.css
│   └── tsconfig.json
```

## 后端 API

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/stats` | GET | 总览统计：wing/room/drawer 数量 |
| `/api/wings` | GET | 所有 wings 列表及各自 room/drawer 数 |
| `/api/wings/{wing}/rooms` | GET | 某 wing 下所有 rooms 及 drawer 数 |
| `/api/rooms/{wing}/{room}/drawers` | GET | 分页获取 room 内 drawers，`?page=1&size=20` |
| `/api/search` | GET | 语义搜索，`?q=&wing=&room=&limit=10` |
| `/api/graph` | GET | 知识图谱 entities 和 relationships |

Palace 路径默认 `~/.mempalace/palace`，可通过 `PALACE_PATH` 环境变量覆盖。

`palace_reader.py` 封装 ChromaDB 读取逻辑，所有路由通过它获取数据。

## 前端页面

### 1. Palace 总览（OverviewView）

- 顶部三张统计卡片：总 wings / rooms / drawers
- 下方 wing 卡片网格，每个显示 room 数和 drawer 数
- 点击 wing 卡片路由到 `/browse?wing=xxx`

### 2. Drawer 浏览（BrowserView）

- 左侧面板：wing 列表，点击展开 rooms（手风琴）
- 右侧面板：选中 room 后展示 drawers，支持分页（每页 20）
- DrawerCard 显示 source、filed_at、内容摘要，点击展开完整内容

### 3. 语义搜索（SearchView）

- 顶部搜索框 + wing/room 下拉过滤
- 输入防抖 300ms 后调用搜索 API
- 结果列表：相似度百分比、匹配方式、source、内容预览

### 4. 知识图谱（GraphView）

- ECharts 力导向图（force-directed graph）
- 节点 = entities，大小按连接数
- 边 = relationships，显示关系类型
- 支持缩放、拖拽、节点点击弹窗详情

## 关键约定

- FastAPI 启动端口 8000，前端 Vite 开发代理到 8000
- Drawer 内容不做截断，完整展示
- 知识图谱数据来自 MemPalace 的 `knowledge_graph.py` 模块（SQLite）
- 无用户认证，纯本地使用
