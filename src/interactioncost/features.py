"""Transparent, training/inference shared features from the initial request only."""

from __future__ import annotations

import re

import numpy as np

FEATURE_NAMES = (
    "chars",
    "words",
    "sentences",
    "paragraphs",
    "avg_sentence_words",
    "avg_word_chars",
    "unique_ratio",
    "question_marks",
    "bullets",
    "numbered_items",
    "headings",
    "code_blocks",
    "urls",
    "constraints",
    "prohibitions",
    "format_requests",
    "time_constraints",
    "quantity_constraints",
    "conditional_terms",
    "sequential_terms",
    "pronouns",
    "punctuation_ratio",
)
TOKEN_RE = re.compile(r"[\w]+(?:['’-][\w]+)*", re.UNICODE)
SENTENCE_RE = re.compile(r"[.!?]+(?:\s|$)")


def extract_features(text: str) -> dict[str, float]:
    clean = text.strip()
    words = TOKEN_RE.findall(clean)
    sentences = max(1, len(SENTENCE_RE.findall(clean))) if clean else 0
    lower = clean.lower()
    lines = clean.splitlines()
    return {
        "chars": float(len(clean)),
        "words": float(len(words)),
        "sentences": float(sentences),
        "paragraphs": float(len([p for p in re.split(r"\n\s*\n", clean) if p.strip()])),
        "avg_sentence_words": len(words) / sentences if sentences else 0.0,
        "avg_word_chars": float(np.mean([len(w) for w in words])) if words else 0.0,
        "unique_ratio": len({w.casefold() for w in words}) / len(words) if words else 0.0,
        "question_marks": float(clean.count("?")),
        "bullets": float(sum(bool(re.match(r"^\s*[-*+]\s+", line)) for line in lines)),
        "numbered_items": float(sum(bool(re.match(r"^\s*\d+[.)]\s+", line)) for line in lines)),
        "headings": float(sum(bool(re.match(r"^\s*#{1,6}\s+", line)) for line in lines)),
        "code_blocks": float(clean.count("```")) / 2,
        "urls": float(len(re.findall(r"https?://\S+", clean))),
        "constraints": float(
            len(re.findall(r"\b(?:must|should|required|include|ensure|need)\b", lower))
        ),
        "prohibitions": float(len(re.findall(r"\b(?:don't|do not|never|avoid|without)\b", lower))),
        "format_requests": float(
            len(re.findall(r"\b(?:format|json|csv|table|bullet|markdown|report)\b", lower))
        ),
        "time_constraints": float(
            len(re.findall(r"\b(?:today|tomorrow|deadline|within \d+|by \w+day)\b", lower))
        ),
        "quantity_constraints": float(len(re.findall(r"\b\d+\b", clean))),
        "conditional_terms": float(len(re.findall(r"\b(?:if|unless|provided that|when)\b", lower))),
        "sequential_terms": float(
            len(re.findall(r"\b(?:first|then|next|finally|step|before|after)\b", lower))
        ),
        "pronouns": float(len(re.findall(r"\b(?:it|this|that|they|them|these|those)\b", lower))),
        "punctuation_ratio": sum(not c.isalnum() and not c.isspace() for c in clean)
        / max(1, len(clean)),
    }


def feature_vector(text: str) -> np.ndarray:
    features = extract_features(text)
    return np.asarray([features[name] for name in FEATURE_NAMES], dtype=float)


def feature_registry() -> list[dict[str, str]]:
    return [
        {
            "name": n,
            "group": "initial_request_structure",
            "description": n.replace("_", " ").capitalize(),
            "method": "Deterministic lexical and structural heuristic",
            "limitation": "Language-sensitive proxy; association only",
        }
        for n in FEATURE_NAMES
    ]
