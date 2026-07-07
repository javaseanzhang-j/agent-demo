from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from enterprise_kb_agent.agent import answer
from enterprise_kb_agent.audit import new_request_id
from enterprise_kb_agent.auth import (
    AuthenticationError,
    UserContext,
    authenticate_bearer_token,
    default_user,
    load_user_store,
)
from enterprise_kb_agent.config import load_settings
from enterprise_kb_agent.guardrails import GuardrailViolation


app = FastAPI(title="企业知识库问答 Agent", version="0.1.0")
bearer_scheme = HTTPBearer(auto_error=False)


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, description="用户问题")


class QueryResponse(BaseModel):
    answer: str
    request_id: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> UserContext:
    settings = load_settings()
    has_configured_users = bool(load_user_store(settings))
    if credentials is None:
        if has_configured_users:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="缺少 Bearer Token",
            )
        return default_user(settings)

    try:
        return authenticate_bearer_token(credentials.credentials, settings)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


@app.post("/query", response_model=QueryResponse)
def query(request: QueryRequest, user: UserContext = Depends(current_user)) -> QueryResponse:
    settings = load_settings()
    request_id = new_request_id()
    try:
        response = answer(request.question, settings, user, request_id)
    except GuardrailViolation as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return QueryResponse(answer=response, request_id=request_id)
