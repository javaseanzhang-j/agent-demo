from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from enterprise_kb_agent.auth import UserContext, clearance_rank

if TYPE_CHECKING:
    from langchain_core.documents import Document


CLASSIFICATIONS = {"public", "internal", "confidential", "restricted"}
DEFAULT_CLASSIFICATION = "internal"

SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*([^\s,;]+)"),
    re.compile(r"\b1[3-9]\d{9}\b"),
    re.compile(r"\b[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
    re.compile(r"\b\d{15}|\d{18}\b"),
]


@dataclass(frozen=True)
class RedactionResult:
    text: str
    count: int


def redact_sensitive_text(text: str) -> RedactionResult:
    redacted = text
    total = 0
    for pattern in SECRET_PATTERNS:
        redacted, count = pattern.subn(_replacement, redacted)
        total += count
    return RedactionResult(text=redacted, count=total)


def classify_document(text: str, metadata: dict[str, Any]) -> str:
    declared = str(metadata.get("classification", "")).lower()
    if declared in CLASSIFICATIONS:
        return declared

    lowered = text.lower()
    if any(keyword in lowered for keyword in ["restricted", "绝密", "高度机密"]):
        return "restricted"
    if any(keyword in lowered for keyword in ["confidential", "机密", "合同金额", "客户信息"]):
        return "confidential"
    return DEFAULT_CLASSIFICATION


def read_sidecar_metadata(path: Path) -> dict[str, Any]:
    candidates = [
        path.with_suffix(path.suffix + ".metadata.json"),
        path.with_suffix(".metadata.json"),
    ]
    for candidate in candidates:
        if candidate.exists():
            metadata = json.loads(candidate.read_text(encoding="utf-8"))
            if not isinstance(metadata, dict):
                raise ValueError(f"元数据文件必须是 JSON object: {candidate}")
            return metadata
    return {}


def prepare_metadata(path: Path, text: str, base_metadata: dict[str, Any]) -> dict[str, Any]:
    metadata = {**base_metadata, **read_sidecar_metadata(path)}
    metadata["classification"] = classify_document(text, metadata)
    metadata.setdefault("allowed_roles", ["employee"])
    metadata.setdefault("allowed_users", [])
    return metadata


def has_document_access(document: "Document", user: UserContext) -> bool:
    metadata = document.metadata
    allowed_users = _as_set(metadata.get("allowed_users"))
    allowed_roles = _as_set(metadata.get("allowed_roles"))
    classification = str(metadata.get("classification", DEFAULT_CLASSIFICATION)).lower()

    if allowed_users and user.user_id not in allowed_users:
        return False
    if allowed_roles and not allowed_roles.intersection(user.roles):
        return False
    return clearance_rank(user.clearance) >= clearance_rank(classification)


def filter_documents_for_user(documents: list["Document"], user: UserContext) -> list["Document"]:
    return [document for document in documents if has_document_access(document, user)]


def _replacement(match: re.Match[str]) -> str:
    if match.lastindex and match.lastindex >= 2:
        return f"{match.group(1)}=[REDACTED]"
    return "[REDACTED]"


def _as_set(value: Any) -> set[str]:
    if value is None or value == "":
        return set()
    if isinstance(value, str):
        return {value}
    if isinstance(value, (list, tuple, set)):
        return {str(item) for item in value}
    return {str(value)}
