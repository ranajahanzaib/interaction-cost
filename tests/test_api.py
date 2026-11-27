import polars as pl
from fastapi.testclient import TestClient

from interactioncost.api import app


def test_health_capabilities_and_feature_extraction():
    client = TestClient(app)
    assert client.get("/api/v1/health").json() == {"status": "ok"}
    caps = client.get("/api/v1/capabilities").json()
    assert "observed_user_turns" in caps["prediction_targets"]
    assert "clarification_probability" in caps["unavailable_targets"]
    features = client.post(
        "/api/v1/features/extract", json={"text": "Write a short report."}
    ).json()
    assert features["features"]["format_requests"] == 1


def test_demo_prediction_is_disclosed_and_not_persisted(tmp_path, monkeypatch):
    monkeypatch.setattr("interactioncost.model.settings.model_path", tmp_path / "absent.joblib")
    monkeypatch.setattr("interactioncost.model.settings.demo_mode", True)
    client = TestClient(app)
    result = client.post("/api/v1/predict", json={"text": "What is the capital of France?"}).json()
    assert result["available"] is True
    assert result["mode"] == "synthetic-demo"
    assert result["predictive_interval"] is None
    assert "unvalidated" in result["probability_status"]
    assert result["domain"][0]["name"] == "General knowledge"
    assert result["language"]["code"] == "und"
    assert set(result["explanations"][0]) == {"feature", "value"}
    assert all("text" not in key.lower() for key in result)


def test_status_reports_mode_and_artifact_presence(tmp_path, monkeypatch):
    monkeypatch.setattr("interactioncost.api.settings.model_path", tmp_path / "model.joblib")
    monkeypatch.setattr("interactioncost.api.settings.demo_mode", True)
    client = TestClient(app)
    st = client.get("/api/v1/status").json()
    assert st["mode"] == "demo"
    assert st["artifact_available"] is False
    assert st["synthetic_demo_available"] is True


def test_validation_rejects_blank_requests_and_large_batches():
    client = TestClient(app)
    assert client.post("/api/v1/features/extract", json={"text": "  "}).status_code == 422
    assert client.post("/api/v1/predict/batch", json={"requests": []}).status_code == 422


def test_analytics_reads_real_local_parquet_aggregates_only(tmp_path, monkeypatch):
    dataset = tmp_path / "processed" / "conversations.parquet"
    dataset.parent.mkdir()
    pl.DataFrame(
        {
            "conversation_id": ["a", "b", "c"],
            "source": ["fixture", "fixture", "fixture"],
            "language": ["en", "en", "es"],
            "targets": [
                {"user_turns": 1, "followup": False},
                {"user_turns": 2, "followup": True},
                {"user_turns": 2, "followup": True},
            ],
        }
    ).write_parquet(dataset)
    monkeypatch.setattr("interactioncost.api.settings.data_dir", tmp_path)
    result = TestClient(app).get("/api/v1/analytics/overview").json()
    assert result["available"] is True
    assert result["conversations"] == 3
    assert result["median_observed_user_turns"] == 2
    assert result["observed_followup_rate"] == 2 / 3
    assert "language_distribution" in result
    assert "conversation_id" not in result


def test_research_endpoints_report_artifact_availability(tmp_path, monkeypatch):
    monkeypatch.setattr("interactioncost.api.settings.data_dir", tmp_path / "empty_data")
    monkeypatch.setattr("interactioncost.api.settings.model_path", tmp_path / "absent.joblib")
    client = TestClient(app)
    assert client.get("/api/v1/analytics/distributions").status_code == 404
    assert client.get("/api/v1/analytics/domains").json()["available"] is False
    assert client.get("/api/v1/ablation").json()["available"] is False
    assert client.get("/api/v1/models/synthetic-demo-v1/calibration").json()["available"] is False
    assert client.get("/api/v1/features/words").json()["name"] == "words"
    assert client.get("/api/v1/features/not-a-feature").status_code == 404
    assert client.get("/api/v1/experiments").json()["runs"] == []


def test_conversation_explorer_only_returns_sanitized_metadata(tmp_path, monkeypatch):
    dataset = tmp_path / "processed" / "conversations.parquet"
    dataset.parent.mkdir()
    pl.DataFrame(
        {
            "conversation_id": ["safe-id"],
            "source": ["fixture"],
            "language": ["en"],
            "initial_user_message": ["private transcript must not be returned"],
            "features": [{"words": 5.0, "constraints": 1.0}],
            "targets": [{"user_turns": 2, "followup": True}],
        }
    ).write_parquet(dataset)
    monkeypatch.setattr("interactioncost.api.settings.data_dir", tmp_path)
    response = TestClient(app).get("/api/v1/conversations?language=en&limit=1")
    assert response.status_code == 200
    result = response.json()
    assert result["total"] == 1
    assert result["items"][0]["observed_user_turns"] == 2
    assert "private transcript" not in response.text


def test_research_aggregates_use_nested_feature_and_weak_label_columns(tmp_path, monkeypatch):
    dataset = tmp_path / "processed" / "conversations.parquet"
    dataset.parent.mkdir()
    pl.DataFrame(
        {
            "conversation_id": ["one", "two"],
            "source": ["fixture", "fixture"],
            "language": ["en", "en"],
            "features": [{"words": 5.0, "chars": 20.0}, {"words": 10.0, "chars": 40.0}],
            "targets": [
                {
                    "user_turns": 1,
                    "followup": False,
                    "clarification": None,
                    "reformulation": None,
                    "multi_step": None,
                },
                {
                    "user_turns": 2,
                    "followup": True,
                    "clarification": True,
                    "reformulation": False,
                    "multi_step": False,
                },
            ],
        }
    ).write_parquet(dataset)
    monkeypatch.setattr("interactioncost.api.settings.data_dir", tmp_path)
    client = TestClient(app)
    assert client.get("/api/v1/analytics/distributions").json()["bins"] == [
        {"turns": 1, "count": 1, "overflow": False},
        {"turns": 2, "count": 1, "overflow": False},
    ]
    languages = client.get("/api/v1/analytics/languages").json()
    assert languages["groups"][0]["language"] == "en"
    correlations = client.get("/api/v1/analytics/correlations").json()
    assert correlations["n"] == 2
    patterns = client.get("/api/v1/analytics/conversation-patterns").json()
    assert patterns["rates"]["clarification"]["labeled_n"] == 1
