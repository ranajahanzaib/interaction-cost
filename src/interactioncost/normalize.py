"""Minimal canonical conversation normalization with privacy-first field allowlisting."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping

EMAIL = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d .()/-]{7,}\d)(?!\w)")


def redact(text: str) -> str:
    return PHONE.sub("[REDACTED PHONE]", EMAIL.sub("[REDACTED EMAIL]", text))


def normalize_record(
    record: Mapping[str, object], source: str, revision: str
) -> dict[str, object] | None:
    raw = record.get("conversation")
    if not isinstance(raw, list):
        return None
    messages: list[dict[str, object]] = []
    for index, item in enumerate(raw):
        if not isinstance(item, Mapping):
            continue
        role = item.get("role")
        content = item.get("content")
        if role not in {"user", "assistant"} or not isinstance(content, str) or not content.strip():
            continue
        messages.append(
            {
                "index": len(messages),
                "role": role,
                "content": redact(content).strip(),
                "char_count": len(content.strip()),
                "word_count": len(content.split()),
            }
        )
    first = next((m for m in messages if m["role"] == "user"), None)
    if first is None:
        return None
    # Stable ID is based on source ID when present; no IP, headers, country, or raw metadata retained.
    source_key = str(
        record.get("conversation_id")
        or record.get("conversation_hash")
        or hashlib.sha256(str(first["content"]).encode()).hexdigest()
    )
    conversation_id = hashlib.sha256(f"{source}:{revision}:{source_key}".encode()).hexdigest()[:24]
    return {
        "conversation_id": conversation_id,
        "source": source,
        "revision": revision,
        "model": str(record.get("model", "unknown")),
        "initial_user_message": first["content"],
        "messages": messages,
        "language": record.get("language")
        if isinstance(record.get("language"), str)
        else "unknown",
        "targets": None,
    }
