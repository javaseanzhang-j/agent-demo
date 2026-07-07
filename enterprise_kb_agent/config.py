from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    raw_dir: Path
    index_dir: Path
    audit_log_path: Path
    chat_model: str
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    top_k: int
    default_user_id: str
    user_store_json: str
    langsmith_enabled: bool
    langsmith_project: str
    langsmith_endpoint: str | None


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.lower() in {"1", "true", "yes", "on"}


def load_settings() -> Settings:
    load_dotenv()
    return Settings(
        raw_dir=Path(os.getenv("KB_RAW_DIR", "data/raw")),
        index_dir=Path(os.getenv("KB_INDEX_DIR", "data/index/faiss")),
        audit_log_path=Path(os.getenv("KB_AUDIT_LOG_PATH", "data/audit/audit.jsonl")),
        chat_model=os.getenv("KB_CHAT_MODEL", "openai:gpt-4.1-mini"),
        embedding_model=os.getenv("KB_EMBEDDING_MODEL", "text-embedding-3-small"),
        chunk_size=_env_int("KB_CHUNK_SIZE", 1000),
        chunk_overlap=_env_int("KB_CHUNK_OVERLAP", 180),
        top_k=_env_int("KB_TOP_K", 4),
        default_user_id=os.getenv("KB_DEFAULT_USER_ID", "demo-user"),
        user_store_json=os.getenv("KB_USERS_JSON", ""),
        langsmith_enabled=_env_bool("KB_LANGSMITH_ENABLED", False),
        langsmith_project=os.getenv("KB_LANGSMITH_PROJECT", "enterprise-kb-agent"),
        langsmith_endpoint=os.getenv("KB_LANGSMITH_ENDPOINT") or None,
    )
