from __future__ import annotations

import json
from dataclasses import dataclass

from enterprise_kb_agent.config import Settings


@dataclass(frozen=True)
class UserContext:
    user_id: str
    roles: tuple[str, ...]
    clearance: str


DEFAULT_CLEARANCE = "internal"
CLEARANCE_LEVELS = {"public": 0, "internal": 1, "confidential": 2, "restricted": 3}


class AuthenticationError(ValueError):
    pass


def default_user(settings: Settings) -> UserContext:
    return UserContext(
        user_id=settings.default_user_id,
        roles=("employee",),
        clearance=DEFAULT_CLEARANCE,
    )


def authenticate_bearer_token(token: str, settings: Settings) -> UserContext:
    users = load_user_store(settings)
    if token not in users:
        raise AuthenticationError("无效或未配置的访问令牌")

    user = users[token]
    roles = user.get("roles") or ["employee"]
    return UserContext(
        user_id=str(user.get("user_id", "unknown")),
        roles=tuple(str(role) for role in roles),
        clearance=str(user.get("clearance", DEFAULT_CLEARANCE)),
    )


def load_user_store(settings: Settings) -> dict[str, dict[str, object]]:
    if not settings.user_store_json:
        return {}

    parsed = json.loads(settings.user_store_json)
    if not isinstance(parsed, dict):
        raise ValueError("KB_USERS_JSON 必须是 JSON object，key 为 token")
    return parsed


def clearance_rank(clearance: str) -> int:
    return CLEARANCE_LEVELS.get(clearance, CLEARANCE_LEVELS[DEFAULT_CLEARANCE])

