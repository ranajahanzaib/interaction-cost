"""Observed outcome labels; heuristic targets retain confidence and unknown states."""

from __future__ import annotations

from collections.abc import Mapping


def label_conversation(messages: list[Mapping[str, object]]) -> dict[str, object]:
    valid = [
        m
        for m in messages
        if str(m.get("content", "")).strip() and m.get("role") in {"user", "assistant"}
    ]
    users = [m for m in valid if m.get("role") == "user"]
    assistants = [m for m in valid if m.get("role") == "assistant"]
    if not users:
        raise ValueError("Conversation has no nonempty user message")
    followup = len(users) > 1
    clarifications = 0
    reformulations = 0
    for i, message in enumerate(valid[:-1]):
        if message.get("role") == "assistant":
            text = str(message.get("content", "")).strip().lower()
            next_is_user = valid[i + 1].get("role") == "user"
            asks_for_detail = any(
                p in text
                for p in (
                    "could you clarify",
                    "what would you like",
                    "which one",
                    "can you provide",
                    "what is your",
                )
            )
            if next_is_user and asks_for_detail and "?" in text:
                clarifications += 1
    correction_phrases = (
        "i meant",
        "actually",
        "instead",
        "correction",
        "what i meant",
        "please revise",
    )
    for message in users[1:]:
        body = str(message.get("content", "")).strip().lower()
        if any(phrase in body for phrase in correction_phrases):
            reformulations += 1
    return {
        "user_turns": len(users),
        "assistant_messages": len(assistants),
        "total_messages": len(valid),
        "followup": followup,
        "clarification": (clarifications > 0) if followup else None,
        "clarification_confidence": 0.65 if clarifications else (0.3 if followup else 0.0),
        "reformulation": (reformulations > 0) if followup else None,
        "reformulation_confidence": 0.7 if reformulations else (0.25 if followup else 0.0),
        "multi_step": (len(users) >= 4) if followup else None,
        "multi_step_confidence": 0.4 if len(users) >= 4 else 0.2,
        "label_kind": "observed"
        if not (clarifications or reformulations or len(users) >= 4)
        else "weak_heuristic",
    }
