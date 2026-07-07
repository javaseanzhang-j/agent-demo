from __future__ import annotations

import argparse

from enterprise_kb_agent.agent import answer
from enterprise_kb_agent.audit import new_request_id
from enterprise_kb_agent.auth import UserContext, default_user
from enterprise_kb_agent.config import Settings, load_settings
from enterprise_kb_agent.guardrails import GuardrailViolation
from enterprise_kb_agent.vector_store import build_index


def _cli_user(
    user_id: str | None,
    roles: str,
    clearance: str | None,
    settings: Settings,
) -> UserContext:
    fallback = default_user(settings)
    parsed_roles = tuple(role.strip() for role in roles.split(",") if role.strip())
    return UserContext(
        user_id=user_id or fallback.user_id,
        roles=parsed_roles or fallback.roles,
        clearance=clearance or fallback.clearance,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="企业知识库问答 Agent")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("ingest", help="读取 data/raw 中的文档并构建向量索引")

    ask_parser = subparsers.add_parser("ask", help="向企业知识库提问")
    ask_parser.add_argument("question", help="要提问的问题")
    ask_parser.add_argument("--user-id", help="用户 ID，默认使用 KB_DEFAULT_USER_ID")
    ask_parser.add_argument("--roles", default="employee", help="逗号分隔的角色列表")
    ask_parser.add_argument("--clearance", default=None, help="用户密级: public/internal/confidential/restricted")

    args = parser.parse_args()
    settings = load_settings()

    if args.command == "ingest":
        chunk_count = build_index(settings)
        print(f"索引构建完成，共写入 {chunk_count} 个文本片段。")
        return

    if args.command == "ask":
        user = _cli_user(args.user_id, args.roles, args.clearance, settings)
        request_id = new_request_id()
        try:
            print(answer(args.question, settings, user, request_id))
            print(f"\nrequest_id: {request_id}")
        except GuardrailViolation as exc:
            print(f"请求被安全策略拦截: {exc}")
        return

    parser.error(f"未知命令: {args.command}")


if __name__ == "__main__":
    main()
