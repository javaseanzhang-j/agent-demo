from __future__ import annotations

import os

from enterprise_kb_agent.config import Settings


def configure_langsmith(settings: Settings) -> None:
    if not settings.langsmith_enabled:
        return

    os.environ.setdefault("LANGSMITH_TRACING", "true")
    os.environ.setdefault("LANGSMITH_PROJECT", settings.langsmith_project)
    if settings.langsmith_endpoint:
        os.environ.setdefault("LANGSMITH_ENDPOINT", settings.langsmith_endpoint)
