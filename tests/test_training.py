import json

import polars as pl

from interactioncost.features import extract_features
from interactioncost.model import predict
from interactioncost.training import train


def test_training_writes_artifact_fingerprint_and_holdout_metrics(tmp_path, monkeypatch):
    rows = []
    for index in range(80):
        text = f"Write a numbered summary item {index} with format and detail {index % 7}."
        followup = index % 2 == 0
        rows.append(
            {
                "conversation_id": str(index),
                "initial_user_message": text,
                "features": extract_features(text),
                "targets": {"user_turns": 2 if followup else 1, "followup": followup},
            }
        )
    parquet = tmp_path / "fixture.parquet"
    output = tmp_path / "model.joblib"
    pl.DataFrame(rows).write_parquet(parquet)

    metrics = train(parquet, output, seed=13, max_rows=60)

    assert output.is_file()
    assert output.with_suffix(".metrics.json").is_file()
    assert metrics["sampled_rows"] <= 60
    assert 0 <= metrics["followup_brier"] <= 1
    assert len(json.loads(output.with_suffix(".metrics.json").read_text())["note"]) > 10
    monkeypatch.setattr("interactioncost.model.settings.model_path", output)
    monkeypatch.setattr("interactioncost.model.settings.demo_mode", False)
    result = predict("Write a concise report and include the analysis.")
    assert result["available"] is True
    assert result["mode"] == "trained-model"
    assert result["predictive_interval"] is None
