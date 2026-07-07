from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from enterprise_kb_agent.auth import UserContext
from enterprise_kb_agent.config import Settings


def new_request_id() -> str:
    return str(uuid4())


def log_event(
    settings: Settings,
    event_type: str,
    user: UserContext,
    request_id: str,
    payload: dict[str, Any],
) -> None:
    settings.audit_log_path.parent.mkdir(parents=True, exist_ok=True)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_type": event_type,
        "request_id": request_id,
        "user_id": user.user_id,
        "roles": list(user.roles),
        "clearance": user.clearance,
        "payload": payload,
    }
    with settings.audit_log_path.open("a", encoding="utf-8") as log_file:
        log_file.write(json.dumps(event, ensure_ascii=False) + "\n")


def content_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

