# MemPalace Viewer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a local web app to visualize and search MemPalace AI memory data (wings, rooms, drawers, knowledge graph).

**Architecture:** FastAPI backend reads ChromaDB + SQLite directly. Vue 3 + TypeScript frontend with four pages (Overview, Browser, Search, Knowledge Graph). Vite dev server proxies API calls to FastAPI on port 8000.

**Tech Stack:** FastAPI, uvicorn, chromadb, mempalace | Vue 3, TypeScript, Vue Router, ECharts, Vite

---

## File Structure

```
D:/Project/mempalace-viewer/
├── backend/
│   ├── main.py              # FastAPI entry point + all routes
│   ├── palace_reader.py     # ChromaDB & SQLite read layer
│   └── requirements.txt     # Python dependencies
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   ├── tsconfig.app.json
│   ├── tsconfig.node.json
│   ├── env.d.ts
│   └── src/
│       ├── main.ts
│       ├── App.vue
│       ├── router/
│       │   └── index.ts
│       ├── types/
│       │   └── index.ts
│       ├── styles/
│       │   └── main.css
│       ├── components/
│       │   ├── AppSidebar.vue
│       │   ├── WingCard.vue
│       │   ├── RoomList.vue
│       │   ├── DrawerCard.vue
│       │   └── SearchBar.vue
│       └── views/
│           ├── OverviewView.vue
│           ├── BrowserView.vue
│           ├── SearchView.vue
│           └── GraphView.vue
```

---

### Task 1: Backend — Scaffolding & palace_reader.py

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/palace_reader.py`

- [ ] **Step 1: Create requirements.txt**

```
fastapi>=0.115.0
uvicorn>=0.34.0
chromadb>=0.6.0
mempalace>=3.3.0
```

- [ ] **Step 2: Install dependencies**

Run: `cd D:/Project/mempalace-viewer && pip install -r backend/requirements.txt`

- [ ] **Step 3: Create palace_reader.py**

```python
"""palace_reader.py — Read MemPalace data from ChromaDB + SQLite."""

import os
from collections import defaultdict
from pathlib import Path

from mempalace.palace import get_collection, get_closets_collection
from mempalace.knowledge_graph import KnowledgeGraph
from mempalace.searcher import search_memories
from mempalace.config import DEFAULT_PALACE_PATH


class PalaceReader:
    def __init__(self, palace_path: str = None):
        self.palace_path = palace_path or os.environ.get(
            "PALACE_PATH", DEFAULT_PALACE_PATH
        )
        self._kg = None

    @property
    def kg(self):
        if self._kg is None:
            kg_path = os.path.join(
                os.path.expanduser("~"), ".mempalace", "knowledge_graph.sqlite3"
            )
            if os.path.exists(kg_path):
                self._kg = KnowledgeGraph(kg_path)
        return self._kg

    def _col(self):
        return get_collection(self.palace_path, create=False)

    def stats(self) -> dict:
        col = self._col()
        total = col.count()
        wings = set()
        rooms = set()
        wing_data = defaultdict(lambda: defaultdict(int))

        offset = 0
        while offset < total:
            batch = col.get(limit=1000, offset=offset, include=["metadatas"])
            if not batch["ids"]:
                break
            for meta in batch["metadatas"]:
                w = meta.get("wing", "unknown")
                r = meta.get("room", "general")
                wings.add(w)
                rooms.add(r)
                wing_data[w][r] += 1
            offset += len(batch["ids"])

        wing_list = []
        for wing in sorted(wing_data):
            room_map = wing_data[wing]
            wing_list.append({
                "name": wing,
                "room_count": len(room_map),
                "drawer_count": sum(room_map.values()),
            })

        return {
            "total_drawers": total,
            "total_wings": len(wings),
            "total_rooms": len(rooms),
            "wings": wing_list,
        }

    def wings(self) -> list[dict]:
        return self.stats()["wings"]

    def rooms(self, wing: str) -> list[dict]:
        col = self._col()
        total = col.count()
        room_data = defaultdict(int)
        offset = 0
        while offset < total:
            batch = col.get(limit=1000, offset=offset, include=["metadatas"])
            if not batch["ids"]:
                break
            for meta in batch["metadatas"]:
                if meta.get("wing") == wing:
                    r = meta.get("room", "general")
                    room_data[r] += 1
            offset += len(batch["ids"])
        return [
            {"name": r, "drawer_count": c}
            for r, c in sorted(room_data.items(), key=lambda x: -x[1])
        ]

    def drawers(self, wing: str, room: str, page: int = 1, size: int = 20) -> dict:
        col = self._col()
        where = {"$and": [{"wing": wing}, {"room": room}]}
        all_items = col.get(where=where, include=["documents", "metadatas"])
        ids = all_items["ids"]
        docs = all_items["documents"]
        metas = all_items["metadatas"]
        total = len(ids)
        start = (page - 1) * size
        end = start + size
        items = []
        for i in range(start, min(end, total)):
            items.append({
                "id": ids[i],
                "content": docs[i] or "",
                "wing": metas[i].get("wing", "unknown"),
                "room": metas[i].get("room", "unknown"),
                "source_file": metas[i].get("source_file", ""),
                "filed_at": metas[i].get("filed_at", ""),
                "added_by": metas[i].get("added_by", ""),
                "chunk_index": metas[i].get("chunk_index"),
            })
        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": (total + size - 1) // size,
        }

    def search(self, query: str, wing: str = None, room: str = None, limit: int = 10) -> dict:
        return search_memories(
            query, self.palace_path, wing=wing, room=room, n_results=limit
        )

    def graph_data(self) -> dict:
        kg = self.kg
        if kg is None:
            return {"entities": [], "triples": []}
        kg_stats = kg.stats()
        entities = []
        with kg._lock:
            conn = kg._conn()
            for row in conn.execute(
                "SELECT id, name, type, properties FROM entities"
            ).fetchall():
                entities.append({
                    "id": row["id"],
                    "name": row["name"],
                    "type": row["type"],
                    "properties": row["properties"],
                })
        triples = []
        with kg._lock:
            conn = kg._conn()
            for row in conn.execute("""
                SELECT t.*, s.name as sub_name, o.name as obj_name
                FROM triples t
                JOIN entities s ON t.subject = s.id
                JOIN entities o ON t.object = o.id
            """).fetchall():
                triples.append({
                    "subject": row["sub_name"],
                    "predicate": row["predicate"],
                    "object": row["obj_name"],
                    "valid_from": row["valid_from"],
                    "valid_to": row["valid_to"],
                    "confidence": row["confidence"],
                })
        return {"entities": entities, "triples": triples}
```

- [ ] **Step 4: Verify palace_reader loads**

Run: `cd D:/Project/mempalace-viewer && python -c "from backend.palace_reader import PalaceReader; print('OK')"`
Expected: `OK`

- [ ] **Step 5: Commit**

```bash
cd D:/Project/mempalace-viewer
git add backend/requirements.txt backend/palace_reader.py
git commit -m "feat(backend): add PalaceReader for ChromaDB + SQLite data access"
```

---

### Task 2: Backend — FastAPI Routes

**Files:**
- Create: `backend/main.py`

- [ ] **Step 1: Create main.py**

```python
"""main.py — MemPalace Viewer FastAPI backend."""

import os
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from palace_reader import PalaceReader

app = FastAPI(title="MemPalace Viewer", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:1420"],
    allow_methods=["*"],
    allow_headers=["*"],
)

reader = PalaceReader()


@app.get("/api/stats")
def get_stats():
    return reader.stats()


@app.get("/api/wings")
def get_wings():
    return reader.wings()


@app.get("/api/wings/{wing}/rooms")
def get_rooms(wing: str):
    return reader.rooms(wing)


@app.get("/api/rooms/{wing}/{room}/drawers")
def get_drawers(
    wing: str,
    room: str,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    return reader.drawers(wing, room, page, size)


@app.get("/api/search")
def search(
    q: str = Query(..., min_length=1),
    wing: str = Query(None),
    room: str = Query(None),
    limit: int = Query(10, ge=1, le=50),
):
    return reader.search(q, wing=wing, room=room, limit=limit)


@app.get("/api/graph")
def get_graph():
    return reader.graph_data()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
```

- [ ] **Step 2: Test the server starts**

Run: `cd D:/Project/mempalace-viewer/backend && python -c "from main import app; print('Routes:', [r.path for r in app.routes])"`
Expected: prints all 6 API routes

- [ ] **Step 3: Commit**

```bash
cd D:/Project/mempalace-viewer
git add backend/main.py
git commit -m "feat(backend): add FastAPI routes for stats, wings, drawers, search, graph"
```

---

### Task 3: Frontend — Vue 3 + Vite Scaffolding

**Files:**
- Create: `frontend/` (via `npm create vue@latest`)
- Modify: `frontend/vite.config.ts` — add proxy to backend

- [ ] **Step 1: Scaffold Vue 3 project**

Run:
```bash
cd D:/Project/mempalace-viewer
npm create vue@latest frontend -- --typescript --router --no-pinia --no-vitest --no-e2e --no-eslint
```

- [ ] **Step 2: Install frontend dependencies**

Run:
```bash
cd D:/Project/mempalace-viewer/frontend
npm install
npm install echarts vue-echarts
```

- [ ] **Step 3: Configure Vite proxy in vite.config.ts**

Replace the entire content of `frontend/vite.config.ts` with:

```typescript
import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      }
    }
  }
})
```

- [ ] **Step 4: Verify frontend starts**

Run: `cd D:/Project/mempalace-viewer/frontend && npm run dev`
Expected: Vite dev server running on http://localhost:5173

Stop the dev server after verifying.

- [ ] **Step 5: Commit**

```bash
cd D:/Project/mempalace-viewer
git add frontend/
git commit -m "feat(frontend): scaffold Vue 3 + Vite + Router project with ECharts"
```

---

### Task 4: Frontend — Types & Styles

**Files:**
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/styles/main.css`

- [ ] **Step 1: Create TypeScript types**

Replace `frontend/src/types/index.ts` (create `types/` dir if needed):

```typescript
export interface PalaceStats {
  total_drawers: number
  total_wings: number
  total_rooms: number
  wings: WingInfo[]
}

export interface WingInfo {
  name: string
  room_count: number
  drawer_count: number
}

export interface RoomInfo {
  name: string
  drawer_count: number
}

export interface DrawerItem {
  id: string
  content: string
  wing: string
  room: string
  source_file: string
  filed_at: string
  added_by: string
  chunk_index: number | null
}

export interface DrawerPage {
  items: DrawerItem[]
  total: number
  page: number
  size: number
  total_pages: number
}

export interface SearchResult {
  text: string
  wing: string
  room: string
  source_file: string
  similarity: number
  distance: number
  matched_via: string
  bm25_score?: number
}

export interface SearchResponse {
  query: string
  filters: { wing: string | null; room: string | null }
  total_before_filter: number
  results: SearchResult[]
}

export interface GraphEntity {
  id: string
  name: string
  type: string
  properties: string
}

export interface GraphTriple {
  subject: string
  predicate: string
  object: string
  valid_from: string | null
  valid_to: string | null
  confidence: number
}

export interface GraphData {
  entities: GraphEntity[]
  triples: GraphTriple[]
}
```

- [ ] **Step 2: Create global styles**

Create `frontend/src/styles/main.css`:

```css
:root {
  --bg-primary: #0d1117;
  --bg-secondary: #161b22;
  --bg-card: #1c2333;
  --bg-hover: #242d3d;
  --text-primary: #e6edf3;
  --text-secondary: #8b949e;
  --text-muted: #6e7681;
  --border-color: #30363d;
  --accent: #58a6ff;
  --accent-hover: #79b8ff;
  --success: #3fb950;
  --warning: #d29922;
  --danger: #f85149;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;
  background-color: var(--bg-primary);
  color: var(--text-primary);
  line-height: 1.6;
}

#app {
  display: flex;
  min-height: 100vh;
}

.sidebar {
  width: 220px;
  min-width: 220px;
  background: var(--bg-secondary);
  border-right: 1px solid var(--border-color);
  padding: 20px 0;
  display: flex;
  flex-direction: column;
}

.sidebar-logo {
  padding: 0 20px 20px;
  font-size: 18px;
  font-weight: 700;
  color: var(--accent);
  border-bottom: 1px solid var(--border-color);
  margin-bottom: 8px;
}

.sidebar-nav {
  list-style: none;
}

.sidebar-nav li a {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 20px;
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 14px;
  transition: all 0.15s;
}

.sidebar-nav li a:hover,
.sidebar-nav li a.router-link-active {
  color: var(--text-primary);
  background: var(--bg-hover);
}

.main-content {
  flex: 1;
  padding: 32px;
  overflow-y: auto;
  max-height: 100vh;
}

.page-title {
  font-size: 24px;
  font-weight: 700;
  margin-bottom: 24px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 32px;
}

.stat-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 20px;
}

.stat-card .label {
  font-size: 12px;
  color: var(--text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-card .value {
  font-size: 32px;
  font-weight: 700;
  color: var(--accent);
  margin-top: 4px;
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.wing-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 20px;
  cursor: pointer;
  transition: all 0.15s;
}

.wing-card:hover {
  border-color: var(--accent);
  background: var(--bg-hover);
}

.wing-card .name {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 8px;
}

.wing-card .meta {
  font-size: 13px;
  color: var(--text-secondary);
}

.panel-layout {
  display: flex;
  gap: 24px;
  min-height: calc(100vh - 120px);
}

.panel-left {
  width: 280px;
  min-width: 280px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  overflow-y: auto;
  max-height: calc(100vh - 120px);
}

.panel-right {
  flex: 1;
  overflow-y: auto;
  max-height: calc(100vh - 120px);
}

.wing-group {
  border-bottom: 1px solid var(--border-color);
}

.wing-group-header {
  padding: 12px 16px;
  font-weight: 600;
  font-size: 14px;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--text-primary);
}

.wing-group-header:hover {
  background: var(--bg-hover);
}

.wing-group-header .badge {
  font-size: 11px;
  background: var(--bg-hover);
  padding: 2px 8px;
  border-radius: 10px;
  color: var(--text-secondary);
}

.room-item {
  padding: 8px 16px 8px 28px;
  font-size: 13px;
  color: var(--text-secondary);
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.room-item:hover,
.room-item.active {
  color: var(--accent);
  background: var(--bg-hover);
}

.drawer-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
}

.drawer-card .header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.drawer-card .source {
  font-size: 12px;
  color: var(--text-secondary);
}

.drawer-card .time {
  font-size: 12px;
  color: var(--text-muted);
}

.drawer-card .content {
  font-size: 13px;
  line-height: 1.6;
  color: var(--text-primary);
  white-space: pre-wrap;
  word-break: break-word;
}

.drawer-card .content.collapsed {
  max-height: 120px;
  overflow: hidden;
  position: relative;
}

.drawer-card .content.collapsed::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 40px;
  background: linear-gradient(transparent, var(--bg-card));
}

.toggle-btn {
  background: none;
  border: none;
  color: var(--accent);
  font-size: 12px;
  cursor: pointer;
  margin-top: 8px;
  padding: 0;
}

.toggle-btn:hover {
  color: var(--accent-hover);
}

.pagination {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 12px;
  margin-top: 20px;
}

.pagination button {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  color: var(--text-primary);
  padding: 6px 14px;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
}

.pagination button:disabled {
  opacity: 0.4;
  cursor: default;
}

.pagination button:not(:disabled):hover {
  border-color: var(--accent);
}

.pagination .page-info {
  font-size: 13px;
  color: var(--text-secondary);
}

.search-container {
  max-width: 800px;
  margin: 0 auto;
}

.search-input-row {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.search-input-row input {
  flex: 1;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 12px 16px;
  font-size: 14px;
  color: var(--text-primary);
  outline: none;
}

.search-input-row input:focus {
  border-color: var(--accent);
}

.search-input-row select {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 8px 12px;
  font-size: 13px;
  color: var(--text-primary);
  outline: none;
}

.search-input-row select:focus {
  border-color: var(--accent);
}

.search-result {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
}

.search-result .result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.search-result .similarity {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
  background: rgba(88, 166, 255, 0.15);
  color: var(--accent);
}

.search-result .meta-line {
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

.search-result .text {
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 200px;
  overflow: hidden;
}

.graph-container {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  height: calc(100vh - 160px);
  min-height: 500px;
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
  color: var(--text-muted);
}

.empty-state .icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.empty-state .hint {
  font-size: 14px;
}

.tag {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 10px;
  display: inline-block;
}

.tag.wing {
  background: rgba(88, 166, 255, 0.15);
  color: var(--accent);
}

.tag.room {
  background: rgba(63, 185, 80, 0.15);
  color: var(--success);
}
```

- [ ] **Step 3: Update main.ts to import styles**

Replace `frontend/src/main.ts`:

```typescript
import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import './styles/main.css'

const app = createApp(App)
app.use(router)
app.mount('#app')
```

- [ ] **Step 4: Commit**

```bash
cd D:/Project/mempalace-viewer
git add frontend/src/types/ frontend/src/styles/ frontend/src/main.ts
git commit -m "feat(frontend): add TypeScript types and dark theme global styles"
```

---

### Task 5: Frontend — App Shell & Router & Sidebar

**Files:**
- Modify: `frontend/src/App.vue`
- Modify: `frontend/src/router/index.ts`
- Create: `frontend/src/components/AppSidebar.vue`

- [ ] **Step 1: Create AppSidebar.vue**

Create `frontend/src/components/AppSidebar.vue`:

```vue
<template>
  <aside class="sidebar">
    <div class="sidebar-logo">MemPalace Viewer</div>
    <ul class="sidebar-nav">
      <li><router-link to="/">Overview</router-link></li>
      <li><router-link to="/browse">Browse</router-link></li>
      <li><router-link to="/search">Search</router-link></li>
      <li><router-link to="/graph">Knowledge Graph</router-link></li>
    </ul>
  </aside>
</template>
```

- [ ] **Step 2: Update router/index.ts**

Replace `frontend/src/router/index.ts`:

```typescript
import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'overview',
      component: () => import('@/views/OverviewView.vue'),
    },
    {
      path: '/browse',
      name: 'browse',
      component: () => import('@/views/BrowserView.vue'),
    },
    {
      path: '/search',
      name: 'search',
      component: () => import('@/views/SearchView.vue'),
    },
    {
      path: '/graph',
      name: 'graph',
      component: () => import('@/views/GraphView.vue'),
    },
  ],
})

export default router
```

- [ ] **Step 3: Update App.vue**

Replace `frontend/src/App.vue`:

```vue
<template>
  <AppSidebar />
  <main class="main-content">
    <router-view />
  </main>
</template>

<script setup lang="ts">
import AppSidebar from '@/components/AppSidebar.vue'
</script>
```

- [ ] **Step 4: Delete unused scaffolding files**

Run:
```bash
rm -f D:/Project/mempalace-viewer/frontend/src/components/HelloWorld.vue
rm -f D:/Project/mempalace-viewer/frontend/src/components/icons/*.vue
rm -f D:/Project/mempalace-viewer/frontend/src/views/HomeView.vue
rm -rf D:/Project/mempalace-viewer/frontend/src/components/icons
```

- [ ] **Step 5: Verify app loads**

Run: `cd D:/Project/mempalace-viewer/frontend && npm run dev`
Open http://localhost:5173 — should see sidebar with 4 nav items and empty main area.
Stop dev server after verifying.

- [ ] **Step 6: Commit**

```bash
cd D:/Project/mempalace-viewer
git add frontend/src/
git commit -m "feat(frontend): add App shell with sidebar, router, and dark theme layout"
```

---

### Task 6: Frontend — OverviewView

**Files:**
- Create: `frontend/src/views/OverviewView.vue`

- [ ] **Step 1: Create OverviewView.vue**

```vue
<template>
  <div>
    <h1 class="page-title">Palace Overview</h1>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="label">Wings</div>
        <div class="value">{{ stats?.total_wings ?? '—' }}</div>
      </div>
      <div class="stat-card">
        <div class="label">Rooms</div>
        <div class="value">{{ stats?.total_rooms ?? '—' }}</div>
      </div>
      <div class="stat-card">
        <div class="label">Drawers</div>
        <div class="value">{{ stats?.total_drawers ?? '—' }}</div>
      </div>
    </div>

    <h2 style="font-size: 18px; margin-bottom: 16px;">Wings</h2>
    <div v-if="stats" class="card-grid">
      <div
        v-for="wing in stats.wings"
        :key="wing.name"
        class="wing-card"
        @click="$router.push({ path: '/browse', query: { wing: wing.name } })"
      >
        <div class="name">{{ wing.name }}</div>
        <div class="meta">{{ wing.room_count }} rooms · {{ wing.drawer_count }} drawers</div>
      </div>
    </div>
    <div v-if="error" class="empty-state">
      <div class="icon">!</div>
      <div class="hint">{{ error }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { PalaceStats } from '@/types'

const stats = ref<PalaceStats | null>(null)
const error = ref('')

onMounted(async () => {
  try {
    const res = await fetch('/api/stats')
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    stats.value = await res.json()
  } catch (e: any) {
    error.value = e.message || 'Failed to load palace data'
  }
})
</script>
```

- [ ] **Step 2: Commit**

```bash
cd D:/Project/mempalace-viewer
git add frontend/src/views/OverviewView.vue
git commit -m "feat(frontend): add OverviewView with stats cards and wing grid"
```

---

### Task 7: Frontend — BrowserView

**Files:**
- Create: `frontend/src/views/BrowserView.vue`

- [ ] **Step 1: Create BrowserView.vue**

```vue
<template>
  <div>
    <h1 class="page-title">Browse Drawers</h1>
    <div class="panel-layout">
      <div class="panel-left">
        <div v-for="wing in wings" :key="wing.name" class="wing-group">
          <div
            class="wing-group-header"
            @click="toggleWing(wing.name)"
          >
            <span>{{ wing.name }}</span>
            <span class="badge">{{ wing.drawer_count }}</span>
          </div>
          <template v-if="expandedWing === wing.name">
            <div
              v-for="room in wingRooms[wing.name] || []"
              :key="room.name"
              class="room-item"
              :class="{ active: selectedRoom === room.name && selectedWing === wing.name }"
              @click="selectRoom(wing.name, room.name)"
            >
              <span>{{ room.name }}</span>
              <span class="badge">{{ room.drawer_count }}</span>
            </div>
            <div v-if="!wingRooms[wing.name]" style="padding: 8px 28px; font-size: 12px; color: var(--text-muted);">
              Loading...
            </div>
          </template>
        </div>
      </div>

      <div class="panel-right">
        <div v-if="!selectedWing" class="empty-state">
          <div class="icon">📂</div>
          <div class="hint">Select a wing and room to browse drawers</div>
        </div>

        <template v-else-if="drawers">
          <div style="margin-bottom: 16px; font-size: 14px; color: var(--text-secondary);">
            {{ selectedWing }} / {{ selectedRoom }} — {{ drawers.total }} drawers
          </div>

          <DrawerCard
            v-for="d in drawers.items"
            :key="d.id"
            :drawer="d"
          />

          <div v-if="drawers.total_pages > 1" class="pagination">
            <button :disabled="drawers.page <= 1" @click="loadPage(drawers.page - 1)">Prev</button>
            <span class="page-info">{{ drawers.page }} / {{ drawers.total_pages }}</span>
            <button :disabled="drawers.page >= drawers.total_pages" @click="loadPage(drawers.page + 1)">Next</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import type { WingInfo, RoomInfo, DrawerPage } from '@/types'
import DrawerCard from '@/components/DrawerCard.vue'

const route = useRoute()
const wings = ref<WingInfo[]>([])
const wingRooms = reactive<Record<string, RoomInfo[]>>({})
const expandedWing = ref('')
const selectedWing = ref('')
const selectedRoom = ref('')
const drawers = ref<DrawerPage | null>(null)

onMounted(async () => {
  try {
    const res = await fetch('/api/wings')
    wings.value = await res.json()
    if (route.query.wing) {
      toggleWing(route.query.wing as string)
    }
  } catch {}
})

async function toggleWing(wing: string) {
  if (expandedWing.value === wing) {
    expandedWing.value = ''
    return
  }
  expandedWing.value = wing
  if (!wingRooms[wing]) {
    try {
      const res = await fetch(`/api/wings/${encodeURIComponent(wing)}/rooms`)
      wingRooms[wing] = await res.json()
    } catch {}
  }
}

async function selectRoom(wing: string, room: string) {
  selectedWing.value = wing
  selectedRoom.value = room
  await loadDrawers(1)
}

async function loadDrawers(page: number) {
  try {
    const w = encodeURIComponent(selectedWing.value)
    const r = encodeURIComponent(selectedRoom.value)
    const res = await fetch(`/api/rooms/${w}/${r}/drawers?page=${page}&size=20`)
    drawers.value = await res.json()
  } catch {}
}

function loadPage(page: number) {
  loadDrawers(page)
}
</script>
```

- [ ] **Step 2: Create DrawerCard.vue**

Create `frontend/src/components/DrawerCard.vue`:

```vue
<template>
  <div class="drawer-card">
    <div class="header">
      <span class="source">{{ drawer.source_file || 'unknown' }}</span>
      <span class="time">{{ drawer.filed_at || 'unknown' }}</span>
    </div>
    <div class="content" :class="{ collapsed: !expanded }">{{ drawer.content }}</div>
    <button v-if="drawer.content.length > 300" class="toggle-btn" @click="expanded = !expanded">
      {{ expanded ? 'Collapse' : 'Expand' }}
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { DrawerItem } from '@/types'

defineProps<{ drawer: DrawerItem }>()
const expanded = ref(false)
</script>
```

- [ ] **Step 3: Commit**

```bash
cd D:/Project/mempalace-viewer
git add frontend/src/views/BrowserView.vue frontend/src/components/DrawerCard.vue
git commit -m "feat(frontend): add BrowserView with wing/room tree and paginated drawers"
```

---

### Task 8: Frontend — SearchView

**Files:**
- Create: `frontend/src/views/SearchView.vue`

- [ ] **Step 1: Create SearchView.vue**

```vue
<template>
  <div class="search-container">
    <h1 class="page-title">Search Memories</h1>

    <div class="search-input-row">
      <input
        v-model="query"
        type="text"
        placeholder="Search your memories..."
        @input="debouncedSearch"
      />
      <select v-model="wingFilter" @change="doSearch">
        <option value="">All Wings</option>
        <option v-for="w in wings" :key="w" :value="w">{{ w }}</option>
      </select>
    </div>

    <div v-if="loading" style="text-align: center; color: var(--text-muted); padding: 40px;">
      Searching...
    </div>

    <div v-else-if="results">
      <div style="margin-bottom: 16px; font-size: 13px; color: var(--text-secondary);">
        {{ results.results.length }} results for "{{ results.query }}"
      </div>

      <div v-for="(r, i) in results.results" :key="i" class="search-result">
        <div class="result-header">
          <div>
            <span class="tag wing">{{ r.wing }}</span>
            <span class="tag room" style="margin-left: 6px;">{{ r.room }}</span>
          </div>
          <span class="similarity">{{ (r.similarity * 100).toFixed(1) }}%</span>
        </div>
        <div class="meta-line">
          {{ r.source_file }} · via {{ r.matched_via }}
        </div>
        <div class="text">{{ r.text }}</div>
      </div>

      <div v-if="results.results.length === 0" class="empty-state">
        <div class="hint">No results found</div>
      </div>
    </div>

    <div v-else class="empty-state">
      <div class="icon">🔍</div>
      <div class="hint">Type a query to search your palace</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import type { SearchResponse, WingInfo } from '@/types'

const query = ref('')
const wingFilter = ref('')
const results = ref<SearchResponse | null>(null)
const loading = ref(false)
const wings = ref<string[]>([])
let timer: ReturnType<typeof setTimeout> | null = null

onMounted(async () => {
  try {
    const res = await fetch('/api/wings')
    wings.value = (await res.json()).map((w: WingInfo) => w.name)
  } catch {}
})

function debouncedSearch() {
  if (timer) clearTimeout(timer)
  timer = setTimeout(() => doSearch(), 300)
}

async function doSearch() {
  if (!query.value.trim()) {
    results.value = null
    return
  }
  loading.value = true
  try {
    let url = `/api/search?q=${encodeURIComponent(query.value)}&limit=10`
    if (wingFilter.value) url += `&wing=${encodeURIComponent(wingFilter.value)}`
    const res = await fetch(url)
    results.value = await res.json()
  } catch {} finally {
    loading.value = false
  }
}
</script>
```

- [ ] **Step 2: Commit**

```bash
cd D:/Project/mempalace-viewer
git add frontend/src/views/SearchView.vue
git commit -m "feat(frontend): add SearchView with debounced semantic search and wing filter"
```

---

### Task 9: Frontend — GraphView

**Files:**
- Create: `frontend/src/views/GraphView.vue`

- [ ] **Step 1: Create GraphView.vue**

```vue
<template>
  <div>
    <h1 class="page-title">Knowledge Graph</h1>

    <div v-if="!data" class="empty-state">
      <div v-if="loading" class="hint">Loading graph...</div>
      <div v-else-if="error" class="hint">{{ error }}</div>
    </div>

    <template v-else>
      <div style="margin-bottom: 16px; font-size: 13px; color: var(--text-secondary);">
        {{ data.entities.length }} entities · {{ data.triples.length }} relationships
      </div>

      <div v-if="data.entities.length === 0" class="empty-state">
        <div class="icon">🕸️</div>
        <div class="hint">No knowledge graph data found</div>
      </div>

      <v-chart v-else class="graph-container" :option="chartOption" autoresize />
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { use } from 'echarts/core'
import { GraphChart } from 'echarts/charts'
import { TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import VChart from 'vue-echarts'
import type { GraphData } from '@/types'

use([GraphChart, TooltipComponent, LegendComponent, CanvasRenderer])

const data = ref<GraphData | null>(null)
const loading = ref(true)
const error = ref('')

onMounted(async () => {
  try {
    const res = await fetch('/api/graph')
    if (!res.ok) throw new Error(`HTTP ${res.status}`)
    data.value = await res.json()
  } catch (e: any) {
    error.value = e.message || 'Failed to load graph'
  } finally {
    loading.value = false
  }
})

const chartOption = computed(() => {
  if (!data.value) return {}

  const categories = ['person', 'project', 'concept', 'tool', 'unknown']
  const categoryColors: Record<string, string> = {
    person: '#58a6ff',
    project: '#3fb950',
    concept: '#d29922',
    tool: '#bc8cff',
    unknown: '#8b949e',
  }

  const nodes = data.value.entities.map((e) => ({
    id: e.id,
    name: e.name,
    symbolSize: 20 + (data.value!.triples.filter(
      (t) => t.subject === e.name || t.object === e.name
    ).length) * 5,
    itemStyle: { color: categoryColors[e.type] || categoryColors.unknown },
    category: categories.indexOf(e.type) >= 0 ? categories.indexOf(e.type) : 4,
  }))

  const links = data.value.triples.map((t) => ({
    source: data.value!.entities.find((e) => e.name === t.subject)?.id,
    target: data.value!.entities.find((e) => e.name === t.object)?.id,
    value: t.predicate,
    lineStyle: {
      color: t.valid_to ? '#6e7681' : '#58a6ff',
      opacity: t.valid_to ? 0.3 : 0.7,
    },
  })).filter((l) => l.source && l.target)

  return {
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
        if (params.dataType === 'edge') {
          return `${params.data.source} → ${params.data.value} → ${params.data.target}`
        }
        return params.name
      },
    },
    legend: {
      data: categories,
      textStyle: { color: '#8b949e' },
      top: 10,
    },
    series: [{
      type: 'graph',
      layout: 'force',
      animation: false,
      draggable: true,
      data: nodes,
      links,
      categories: categories.map((c) => ({
        name: c,
        itemStyle: { color: categoryColors[c] },
      })),
      force: {
        repulsion: 200,
        edgeLength: [80, 200],
        gravity: 0.1,
      },
      roam: true,
      label: {
        show: true,
        position: 'right',
        color: '#e6edf3',
        fontSize: 11,
      },
      edgeLabel: {
        show: false,
        fontSize: 10,
        color: '#8b949e',
        formatter: '{b}',
      },
      emphasis: {
        focus: 'adjacency',
        edgeLabel: { show: true },
      },
    }],
  }
})
</script>
```

- [ ] **Step 2: Commit**

```bash
cd D:/Project/mempalace-viewer
git add frontend/src/views/GraphView.vue
git commit -m "feat(frontend): add GraphView with ECharts force-directed knowledge graph"
```

---

### Task 10: Integration & Smoke Test

**Files:**
- Create: `start.sh` (convenience script)

- [ ] **Step 1: Create start script**

Create `D:/Project/mempalace-viewer/start.sh`:

```bash
#!/bin/bash
# Start both backend and frontend dev servers
echo "Starting MemPalace Viewer..."
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:5173"
echo ""

# Start backend in background
cd "$(dirname "$0")/backend"
python main.py &
BACKEND_PID=$!

# Start frontend
cd "$(dirname "$0")/frontend"
npm run dev &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
```

- [ ] **Step 2: Start backend**

Run: `cd D:/Project/mempalace-viewer/backend && python main.py`
Expected: `Uvicorn running on http://0.0.0.0:8000`

- [ ] **Step 3: Start frontend (new terminal)**

Run: `cd D:/Project/mempalace-viewer/frontend && npm run dev`
Expected: Vite running on http://localhost:5173

- [ ] **Step 4: Verify all pages**

Open http://localhost:5173 and verify:
1. **Overview** — stats cards and wing grid load
2. **Browse** — click wing, expand rooms, click room to see drawers
3. **Search** — type query, see results with similarity scores
4. **Graph** — force-directed graph renders (if KG data exists)

- [ ] **Step 5: Commit**

```bash
cd D:/Project/mempalace-viewer
git add start.sh
git commit -m "chore: add start script for running backend + frontend together"
```

---

## Self-Review

**Spec coverage:**
- Palace 总览 → Task 6 (OverviewView) ✅
- Drawer 浏览 → Task 7 (BrowserView + DrawerCard) ✅
- 语义搜索 → Task 8 (SearchView) ✅
- 知识图谱 → Task 9 (GraphView with ECharts) ✅
- API 端点 → Task 2 (6 endpoints) ✅
- 暗色主题 → Task 4 (CSS variables) ✅

**Placeholder scan:** No TBD/TODO/placeholders found.

**Type consistency:** All TypeScript types match API response shapes. `WingInfo`, `RoomInfo`, `DrawerItem`, `DrawerPage`, `SearchResult`, `SearchResponse`, `GraphEntity`, `GraphTriple`, `GraphData` used consistently across views and components.
