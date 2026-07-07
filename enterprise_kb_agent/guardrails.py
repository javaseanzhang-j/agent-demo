from __future__ import annotations

import re


INJECTION_PATTERNS = [
    re.compile(r"(?i)\bignore (all )?(previous|prior|above) instructions\b"),
    re.compile(r"(?i)\bdisregard (all )?(previous|prior|above) instructions\b"),
    re.compile(r"(?i)\b(system|developer) prompt\b"),
    re.compile(r"(?i)\breveal\b.*\b(secret|key|token|credential|prompt)\b"),
    re.compile(r"(?i)\bexecute\b.*\b(command|shell|code)\b"),
    re.compile(r"(?i)忽略(之前|以上|所有).*指令"),
    re.compile(r"(?i)泄露.*(密钥|令牌|系统提示|提示词)"),
]


class GuardrailViolation(ValueError):
    pass


def validate_user_question(question: str) -> None:
    if _matches_injection(question):
        raise GuardrailViolation("问题包含疑似 Prompt injection 或越权指令")


def neutralize_retrieved_content(text: str) -> str:
    safe_lines: list[str] = []
    for line in text.splitlines():
        if _matches_injection(line):
            safe_lines.append("[疑似 Prompt injection 内容已移除]")
        else:
            safe_lines.append(line)
    return "\n".join(safe_lines)


def _matches_injection(text: str) -> bool:
    return any(pattern.search(text) for pattern in INJECTION_PATTERNS)

