"""Leakage-aware baseline training from normalized local Parquet."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import brier_score_loss, mean_absolute_error, mean_squared_error, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit

from interactioncost.features import FEATURE_NAMES


def train(parquet: Path, output: Path, seed: int = 42, max_rows: int = 100_000) -> dict[str, Any]:
    if max_rows < 20:
        raise ValueError("max_rows must allow at least 20 records for evaluation")
    scan = pl.scan_parquet(parquet).select(
        "conversation_id", "initial_user_message", "features", "targets"
    )
    row_count = scan.select(pl.len()).collect(engine="streaming").item()
    if row_count > max_rows:
        threshold = max(1, round(1_000_000 * max_rows / row_count))
        scan = scan.filter(
            (pl.col("conversation_id").hash(seed=seed) % 1_000_000) < threshold
        ).limit(max_rows)
    frame = scan.collect(engine="streaming")
    records = frame.to_dicts()
    records = [
        r
        for r in records
        if isinstance(r.get("features"), dict) and isinstance(r.get("targets"), dict)
    ]
    if len(records) < 20:
        raise ValueError("At least 20 normalized conversations are required for a train/test split")
    X = np.asarray([[float(r["features"].get(k, 0)) for k in FEATURE_NAMES] for r in records])
    y_count = np.asarray([max(1, int(r["targets"]["user_turns"])) for r in records])
    y_followup = np.asarray([bool(r["targets"]["followup"]) for r in records])
    # Identical initial requests remain together to avoid exact-text duplicate leakage.
    groups = [
        hashlib.sha256(
            " ".join(str(r["initial_user_message"]).lower().split()).encode()
        ).hexdigest()
        for r in records
    ]
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
    train_idx, test_idx = next(splitter.split(X, y_count, groups))
    if len(np.unique(y_followup[train_idx])) < 2:
        raise ValueError(
            "Training split needs both follow-up classes; add more representative data"
        )
    reg = HistGradientBoostingRegressor(
        max_iter=120, max_leaf_nodes=15, l2_regularization=1.0, random_state=seed
    )
    clf = HistGradientBoostingClassifier(
        max_iter=120, max_leaf_nodes=15, l2_regularization=1.0, random_state=seed
    )
    reg.fit(X[train_idx], y_count[train_idx])
    clf.fit(X[train_idx], y_followup[train_idx])
    count_pred = np.maximum(1, reg.predict(X[test_idx]))
    probability = clf.predict_proba(X[test_idx])[:, list(clf.classes_).index(True)]
    metrics = {
        "test_rows": len(test_idx),
        "train_rows": len(train_idx),
        "turn_count_mae": float(mean_absolute_error(y_count[test_idx], count_pred)),
        "turn_count_rmse": float(mean_squared_error(y_count[test_idx], count_pred) ** 0.5),
        "followup_brier": float(brier_score_loss(y_followup[test_idx], probability)),
        "followup_roc_auc": float(roc_auc_score(y_followup[test_idx], probability))
        if len(np.unique(y_followup[test_idx])) > 1
        else None,
        "observed_followup_prevalence": float(np.mean(y_followup[test_idx])),
        "sampled_rows": len(records),
        "note": "Single grouped holdout; bounded deterministic hash sample when needed; no calibration, hyperparameter selection, or external validation.",
    }
    digest = hashlib.sha256()
    with parquet.open("rb") as artifact_file:
        for chunk in iter(lambda: artifact_file.read(1024 * 1024), b""):
            digest.update(chunk)
    fingerprint = digest.hexdigest()
    artifact = {
        "length": reg,
        "followup": clf,
        "feature_names": list(FEATURE_NAMES),
        "metadata": {
            "mode": "trained-model",
            "revision": fingerprint[:12],
            "dataset_fingerprint": fingerprint,
            "feature_schema_version": "1.0.0",
            "trained_at": datetime.now(UTC).isoformat(),
            "row_count": len(records),
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, output)
    metrics_path = output.with_suffix(".metrics.json")
    metrics_path.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    return metrics
