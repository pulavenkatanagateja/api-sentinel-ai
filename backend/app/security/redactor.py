"""Secret detection, redaction, and untrusted input prompt-injection screening."""

import re
from typing import Dict, List, Tuple

from backend.app.schemas.diagnosis import RedactionSummary

# Compiled patterns ordered from most specific to general
_REDACTION_RULES: List[Tuple[str, re.Pattern, str]] = [
    (
        "jwt_token",
        re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{6,}\b"),
        "[REDACTED:JWT_TOKEN]",
    ),
    (
        "bearer_token",
        re.compile(r"(?i)\b(Bearer)\s+([A-Za-z0-9\-._~+/]{8,}=*)"),
        r"\1 [REDACTED:BEARER_TOKEN]",
    ),
    (
        "basic_auth",
        re.compile(r"(?i)\b(Basic)\s+([A-Za-z0-9+/]{8,}={0,2})"),
        r"\1 [REDACTED:BASIC_AUTH]",
    ),
    (
        "db_connection_string",
        re.compile(
            r"(?i)\b((?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis|amqp|mssql)://)([^:\s/@\"']+):([^@\s\"']+)@"
        ),
        r"\1[REDACTED:DB_USER]:[REDACTED:DB_PASSWORD]@",
    ),
    (
        "aws_access_key",
        re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
        "[REDACTED:AWS_ACCESS_KEY]",
    ),
    (
        "google_api_key",
        re.compile(r"\bAIza[0-9A-Za-z\-_]{25,}\b"),
        "[REDACTED:GOOGLE_API_KEY]",
    ),
    (
        "prefixed_api_key",
        re.compile(r"\b(?:sk|pk|rk)_(?:live|test|prod|dev)?_[0-9A-Za-z]{12,}\b|\bsk-[0-9A-Za-z\-_]{16,}\b"),
        "[REDACTED:API_KEY]",
    ),
    (
        "auth_header_kv",
        re.compile(
            r'(?i)(["\']?(?:authorization|proxy-authorization|x-api-key|x-auth-token|api-key|cookie|set-cookie)["\']?\s*[:=]\s*["\']?)([^"\'\r\n,}]+)(["\']?)'
        ),
        r"\1[REDACTED:SENSITIVE_HEADER]\3",
    ),
    (
        "sensitive_json_or_kv",
        re.compile(
            r'(?i)(["\']?(?:password|passwd|pwd|client_secret|secret_key|private_key|access_token|refresh_token|id_token|session_token|api_secret|ssn|credit_card|card_number|cvv|pin)["\']?\s*[:=]\s*["\']?)([^"\'\r\n,}]+)(["\']?)'
        ),
        r"\1[REDACTED:SENSITIVE_FIELD]\3",
    ),
]

_INJECTION_PATTERNS: List[Tuple[str, re.Pattern]] = [
    ("ignore_instructions", re.compile(r"(?i)ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions")),
    ("system_prompt_override", re.compile(r"(?i)(?:override|reveal|dump)\s+(?:the\s+)?system\s+prompt")),
    ("role_hijack", re.compile(r"(?i)you\s+are\s+now\s+(?:a|an)\s+(?:unrestricted|admin|root)")),
    ("tool_exec_attempt", re.compile(r"(?i)(?:execute|run)\s+(?:shell|bash|powershell|sql|curl)\s+(?:command|script)")),
]


def redact_text(text: str) -> Tuple[str, Dict[str, int]]:
    """Redact credentials, tokens, headers, and sensitive payload values from text."""
    if not text:
        return "", {}

    redacted = text
    counts: Dict[str, int] = {}

    for category, pattern, replacement in _REDACTION_RULES:
        # Avoid double-redacting placeholders
        def _replace(match: re.Match, cat: str = category, repl: str = replacement) -> str:
            full = match.group(0)
            if "[REDACTED:" in full:
                return full
            counts[cat] = counts.get(cat, 0) + 1
            return match.expand(repl)

        redacted = pattern.sub(_replace, redacted)

    return redacted, counts


def redact_dict(data: Dict[str, str]) -> Tuple[Dict[str, str], Dict[str, int]]:
    """Redact sensitive header or key-value dictionaries."""
    if not data:
        return {}, {}

    sensitive_keys = {
        "authorization",
        "proxy-authorization",
        "x-api-key",
        "x-auth-token",
        "api-key",
        "cookie",
        "set-cookie",
        "password",
        "client_secret",
        "access_token",
        "refresh_token",
        "secret",
        "token",
    }
    redacted_map: Dict[str, str] = {}
    total_counts: Dict[str, int] = {}

    for key, val in data.items():
        val_str = str(val)
        if key.lower() in sensitive_keys:
            if "[REDACTED:" not in val_str:
                total_counts["sensitive_header_or_key"] = total_counts.get("sensitive_header_or_key", 0) + 1
            redacted_map[key] = "[REDACTED:SENSITIVE_HEADER]"
        else:
            clean_val, sub_counts = redact_text(val_str)
            for k, v in sub_counts.items():
                total_counts[k] = total_counts.get(k, 0) + v
            redacted_map[key] = clean_val

    return redacted_map, total_counts


def detect_prompt_injections(text: str) -> List[str]:
    """Detect prompt injection strings inside untrusted documentation or logs."""
    if not text:
        return []
    signals: List[str] = []
    for name, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            signals.append(name)
    return signals


def merge_redaction_summaries(
    count_maps: List[Dict[str, int]],
    injection_lists: List[List[str]],
) -> RedactionSummary:
    """Aggregate redaction counts and prompt-injection warnings across evidence items."""
    categories: Dict[str, int] = {}
    for cmap in count_maps:
        for k, v in cmap.items():
            categories[k] = categories.get(k, 0) + v
    total = sum(categories.values())
    injections = sorted({sig for lst in injection_lists for sig in lst})
    return RedactionSummary(
        total_redactions=total,
        categories=categories,
        prompt_injection_signals=injections,
    )
