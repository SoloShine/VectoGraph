"""config.py — VectoGraph connection configuration."""

import json
import os
from pathlib import Path

CONFIG_PATH = Path(os.environ.get("CONFIG_PATH", str(Path.home() / ".vectograph" / "config.json")))

DEFAULTS = {
    "chroma_path": str(Path.home() / ".mempalace" / "palace"),
    "chroma_host": "",
    "chroma_port": 8000,
    "kg_path": str(Path.home() / ".mempalace" / "knowledge_graph.sqlite3"),
    "default_collection": "",
}


def load_config() -> dict:
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH) as f:
            saved = json.load(f)
        merged = {**DEFAULTS, **saved}
    else:
        merged = {**DEFAULTS}
    env_overrides: dict = {}
    if os.environ.get("CHROMA_PATH"):
        env_overrides["chroma_path"] = os.environ["CHROMA_PATH"]
    if os.environ.get("CHROMA_HOST"):
        env_overrides["chroma_host"] = os.environ["CHROMA_HOST"]
    if os.environ.get("CHROMA_PORT"):
        env_overrides["chroma_port"] = int(os.environ["CHROMA_PORT"])
    if os.environ.get("KG_PATH"):
        env_overrides["kg_path"] = os.environ["KG_PATH"]
    if os.environ.get("DEFAULT_COLLECTION"):
        env_overrides["default_collection"] = os.environ["DEFAULT_COLLECTION"]
    return {**merged, **env_overrides}


def save_config(config: dict):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
