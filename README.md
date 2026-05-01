# VectoGraph

A web-based vector database viewer and knowledge graph visualizer. Connect to any ChromaDB instance, browse documents, run semantic search, and explore knowledge graphs — all from your browser.

## Features

- **Collection Browser** — Auto-detects metadata schema and presents hierarchical navigation (group → category → documents)
- **Semantic Search** — Query documents with natural language using ChromaDB's built-in embedding search
- **Knowledge Graph** — Interactive force-directed graph visualization of entities and relationships
- **Multi-Collection** — Browse and search across all ChromaDB collections
- **Settings UI** — Configure ChromaDB path, knowledge graph path, and language from the browser
- **i18n** — Supports Chinese (default) and English

## Quick Start

```bash
# 1. Install dependencies
cd frontend && npm install
cd ../backend && pip install -r requirements.txt

# 2. Build frontend & start
cd ../frontend && npm run build
cd ../backend && python main.py
```

Open http://localhost:8000

## Development

```bash
# Terminal 1 — backend
cd backend && python main.py

# Terminal 2 — frontend (hot reload)
cd frontend && npm run dev
```

Open http://localhost:5173 (API requests are proxied to backend automatically)

## Configuration

Configuration is stored in `~/.vectograph/config.json` and can be managed from the Settings page in the UI.

| Setting | Environment Variable | Default |
|---------|---------------------|---------|
| ChromaDB Path | `CHROMA_PATH` | `~/.mempalace/palace` |
| ChromaDB Host | `CHROMA_HOST` | — (local mode) |
| ChromaDB Port | `CHROMA_PORT` | `8000` |
| Knowledge Graph | `KG_PATH` | `~/.mempalace/knowledge_graph.sqlite3` |
| Default Collection | `DEFAULT_COLLECTION` | auto-detect |

Environment variables override saved config.

## Architecture

```
VectoGraph/
├── backend/
│   ├── main.py            # FastAPI server + static file hosting
│   ├── config.py          # Connection configuration
│   ├── db_reader.py       # Generic ChromaDB reader
│   ├── kg_reader.py       # Knowledge graph (SQLite) reader
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── views/         # Overview, Browser, Search, Graph, Settings
│   │   ├── components/    # Sidebar, DocumentCard, PathPicker
│   │   ├── i18n/          # zh-CN, en
│   │   └── types/
│   ├── vite.config.ts
│   └── package.json
├── start.bat              # Windows launcher (dev/build/prod modes)
└── start.sh               # Linux/macOS launcher
```

## Tech Stack

- **Backend:** Python 3.12+, FastAPI, ChromaDB, SQLite
- **Frontend:** Vue 3, TypeScript, Vite, ECharts, vue-i18n

## License

MIT
