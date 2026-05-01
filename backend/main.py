"""main.py — VectoGraph FastAPI backend + static frontend hosting."""

import os
from pathlib import Path

from fastapi import FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from config import load_config, save_config
from db_reader import DBReader
from kg_reader import KGReader

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="VectoGraph", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:1420"],
    allow_methods=["*"],
    allow_headers=["*"],
)

cfg = load_config()
db = DBReader(
    chroma_path=cfg["chroma_path"],
    chroma_host=cfg["chroma_host"],
    chroma_port=cfg["chroma_port"],
)
kg = KGReader(kg_path=cfg["kg_path"])


class ConfigPayload(BaseModel):
    chroma_path: str = ""
    chroma_host: str = ""
    chroma_port: int = 8000
    kg_path: str = ""
    default_collection: str = ""


def _default_collection() -> str | None:
    if cfg.get("default_collection"):
        return cfg["default_collection"]
    cols = db.collections()
    return cols[0]["name"] if cols else None


# ── API routes ──

@app.get("/api/config")
def get_config():
    return {
        "chroma_path": cfg["chroma_path"],
        "chroma_host": cfg["chroma_host"],
        "chroma_port": cfg["chroma_port"],
        "kg_path": cfg["kg_path"],
        "default_collection": cfg["default_collection"],
    }


@app.post("/api/config")
def update_config(payload: ConfigPayload):
    global cfg
    cfg = {
        "chroma_path": payload.chroma_path,
        "chroma_host": payload.chroma_host,
        "chroma_port": payload.chroma_port,
        "kg_path": payload.kg_path,
        "default_collection": payload.default_collection,
    }
    save_config(cfg)
    db.reconfigure(cfg["chroma_path"], cfg["chroma_host"], cfg["chroma_port"])
    kg.reconfigure(cfg["kg_path"])
    return {"ok": True}


@app.get("/api/config/status")
def get_config_status():
    try:
        cols = db.collections()
        chroma_ok = True
        chroma_error = None
        collection_count = len(cols)
    except Exception as e:
        chroma_ok = False
        chroma_error = str(e)
        collection_count = 0

    return {
        "chroma_connected": chroma_ok,
        "chroma_error": chroma_error,
        "collection_count": collection_count,
        "kg_available": kg.available,
    }


@app.get("/api/fs/browse")
def browse_filesystem(path: str = Query(""), pick: str = Query("folder")):
    target = path.strip()
    if not target:
        target = str(Path.home())
    target_path = Path(target)
    if not target_path.exists():
        target_path = target_path.parent
    if target_path.is_file():
        target_path = target_path.parent

    dirs = []
    files = []
    try:
        for entry in sorted(target_path.iterdir()):
            name = entry.name
            if entry.is_dir():
                dirs.append({"name": name, "path": str(entry), "type": "folder"})
            elif pick == "file" and entry.is_file():
                files.append({"name": name, "path": str(entry), "type": "file"})
    except PermissionError:
        pass

    items = dirs + files
    parent = str(target_path.parent) if target_path != target_path.parent else None
    return {
        "current": str(target_path),
        "parent": parent,
        "items": items,
    }


@app.get("/api/collections")
def get_collections():
    return db.collections()


@app.get("/api/collections/{name}/schema")
def get_schema(name: str):
    return db.schema(name)


@app.get("/api/collections/{name}/stats")
def get_stats(name: str):
    return db.stats(name)


@app.get("/api/collections/{name}/groups")
def get_groups(name: str):
    return db.groups(name)


@app.get("/api/collections/{name}/categories")
def get_categories(name: str, group: str = Query(...)):
    return db.categories(name, group)


@app.get("/api/collections/{name}/documents")
def get_documents(
    name: str,
    group: str = Query(...),
    category: str = Query(...),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
):
    return db.documents(name, group, category, page, size)


@app.get("/api/search")
def search(
    q: str = Query(..., min_length=1),
    collection: str = Query(None),
    group: str = Query(None),
    category: str = Query(None),
    limit: int = Query(10, ge=1, le=50),
):
    col_name = collection or _default_collection()
    if not col_name:
        return {"query": q, "results": []}
    return db.search(col_name, q, group=group, category=category, limit=limit)


@app.get("/api/graph")
def get_graph(
    entity_type: str = Query(None),
    search: str = Query(None),
    min_confidence: float = Query(None),
):
    return kg.graph_data(entity_type=entity_type, search=search, min_confidence=min_confidence)


@app.get("/api/graph/types")
def get_entity_types():
    return kg.entity_types()


@app.get("/api/stats")
def get_legacy_stats():
    col_name = _default_collection()
    if not col_name:
        return {"total_documents": 0, "total_groups": 0, "total_categories": 0, "groups": []}
    return db.stats(col_name)


# ── Static frontend (must be after API routes) ──

if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = STATIC_DIR / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(STATIC_DIR / "index.html")


if __name__ == "__main__":
    import uvicorn
    print("VectoGraph running at http://localhost:8000")
    uvicorn.run(app, host="0.0.0.0", port=8000)
