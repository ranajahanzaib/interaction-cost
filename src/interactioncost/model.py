"""Local inference. Demo models are explicitly synthetic and never treated as research results."""

from __future__ import annotations

import re
import time
from functools import lru_cache
from pathlib import Path
from typing import Any
from uuid import uuid4

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

from interactioncost.config import settings
from interactioncost.features import FEATURE_NAMES, extract_features, feature_vector


@lru_cache(maxsize=4)
def _load_artifact(path: Path, modified_ns: int) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    # Model artifacts must be locally produced and trusted. Never accept user supplied paths/files.
    artifact = joblib.load(path)
    if not isinstance(artifact, dict) or artifact.get("feature_names") != list(FEATURE_NAMES):
        return None
    return artifact


@lru_cache(maxsize=1)
def _demo_artifact() -> dict[str, Any]:
    # Synthetic examples solely exercise the interface; outputs are never research findings.
    examples = [
        "What is the capital of France?",
        "Translate hello to Spanish.",
        "Explain photosynthesis in one paragraph.",
        "Write a short poem about rain.",
        "Help me debug this Python error.",
        "Plan a two-week trip with a budget, daily itinerary, transit options, and restaurant choices. Include alternatives for rainy days.",
        "Compare these three database architectures for a regulated analytics platform. Analyze privacy, cost, latency, scaling, failure modes, and migration steps in a report with a recommendation.",
        "Build a responsive website with a homepage, projects, accessible contact form, dark mode, tests, and deployment documentation. Use Next.js and TypeScript; avoid external paid services.",
        "I need help.",
        "Create a detailed research plan: first define hypotheses, then identify datasets, next provide an analysis strategy, and finally list limitations.",
        "Summarize this article in five bullets.",
        "Can you explain the result?",
        "Analyze the attached CSV and return a table and two charts.",
    ]
    X = np.asarray([feature_vector(t) for t in examples])
    # Repeat deterministic perturbations to fit a small illustrative model from synthetic labels.
    rng = np.random.default_rng(20261127)
    expanded_x, lengths, followups = [], [], []
    for row in X:
        for _ in range(18):
            noisy = np.maximum(0, row + rng.normal(0, np.maximum(row * 0.08, 0.15)))
            score = (
                noisy[1] * 0.025
                + noisy[8] * 0.3
                + noisy[9] * 0.35
                + noisy[12] * 0.25
                + noisy[13] * 0.4
            )
            expanded_x.append(noisy)
            lengths.append(max(1.0, 1.0 + score + rng.normal(0, 0.45)))
            followups.append(int(score > 1.1 + rng.normal(0, 0.55)))
    regressor = HistGradientBoostingRegressor(
        max_iter=50, max_leaf_nodes=7, l2_regularization=1.0, random_state=7
    )
    classifier = HistGradientBoostingClassifier(
        max_iter=50, max_leaf_nodes=7, l2_regularization=1.0, random_state=7
    )
    regressor.fit(expanded_x, lengths)
    classifier.fit(expanded_x, followups)
    return {
        "length": regressor,
        "followup": classifier,
        "feature_names": list(FEATURE_NAMES),
        "metadata": {"mode": "synthetic-demo", "revision": "demo-synthetic-v1"},
    }


def _domain(text: str) -> str:
    t = text.lower()
    patterns = {
        "Programming": ("code", "python", "typescript", "debug", "api", "website", "software"),
        "Research": ("research", "study", "paper", "hypothesis", "dataset", "citation"),
        "Planning": ("plan", "itinerary", "schedule", "organize", "budget"),
        "Writing": ("write", "poem", "story", "draft", "rewrite", "essay"),
        "Data analysis": ("analyze", "csv", "chart", "statistics", "data"),
        "Education": ("explain", "teach", "learn", "tutorial", "why"),
        "Translation": ("translate", "translation", "spanish", "french", "arabic"),
    }
    return next(
        (
            name
            for name, terms in patterns.items()
            if any(re.search(rf"(?<!\w){re.escape(term)}(?!\w)", t) for term in terms)
        ),
        "General knowledge",
    )


def predict(text: str, artifact: dict[str, Any] | None = None) -> dict[str, Any]:
    start = time.perf_counter()
    trained = artifact or _load_artifact(
        settings.model_path,
        settings.model_path.stat().st_mtime_ns if settings.model_path.is_file() else -1,
    )
    synthetic = False
    if trained is None and settings.demo_mode:
        trained, synthetic = _demo_artifact(), True
    if trained is None:
        return {
            "available": False,
            "reason": "No trained model artifact is registered.",
            "model": None,
            "limitations": ["Predictions require a locally trained model artifact."],
        }
    row = feature_vector(text).reshape(1, -1)
    turns = max(1.0, float(trained["length"].predict(row)[0]))
    probability = float(trained["followup"].predict_proba(row)[0][-1])
    features = extract_features(text)
    language = "und"
    contributions = [
        {"feature": key, "value": value}
        for key, value in sorted(features.items(), key=lambda item: item[1], reverse=True)[:5]
        if value > 0
    ]
    return {
        "available": True,
        "request_id": str(uuid4()),
        "expected_user_turns": round(turns, 2),
        "quantiles": None,
        "predictive_interval": None,
        "followup_probability": round(probability, 4),
        "clarification_probability": None,
        "reformulation_probability": None,
        "multi_step_probability": None,
        "long_interaction_probabilities": {
            "at_least_2": round(probability, 4),
            "at_least_5": None,
            "at_least_10": None,
            "at_least_20": None,
        },
        "complexity_index": None,
        "features": features,
        "explanations": contributions,
        "language": {"code": language, "method": "identification unavailable"},
        "domain": [{"name": _domain(text), "method": "transparent keyword heuristic"}],
        "warnings": ["Input-text heuristics are approximate and language-sensitive."],
        "model": trained["metadata"],
        "feature_schema_version": "1.0.0",
        "inference_ms": round((time.perf_counter() - start) * 1000, 2),
        "mode": "synthetic-demo" if synthetic else "trained-model",
        "probability_status": "synthetic illustration; unvalidated"
        if synthetic
        else "uncalibrated model score",
        "limitations": [
            "Predicts observed conversation patterns, not task completion, quality, satisfaction, or human effort.",
            "Associations are predictive and do not establish causality.",
            "Weak targets and distribution shift may affect reliability.",
        ]
        + (
            ["Synthetic demonstration model; not validated on real conversations."]
            if synthetic
            else []
        ),
    }
