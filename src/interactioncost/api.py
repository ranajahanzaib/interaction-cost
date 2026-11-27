from __future__ import annotations

import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import duckdb
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from interactioncost.config import settings
from interactioncost.features import extract_features, feature_registry
from interactioncost.model import predict

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("interactioncost.api")


class PredictionRequest(BaseModel):
    text: str = Field(min_length=1, max_length=settings.max_request_chars)

    @field_validator("text")
    @classmethod
    def nonempty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Request text cannot be blank")
        return value.strip()


class BatchRequest(BaseModel):
    requests: list[PredictionRequest] = Field(min_length=1, max_length=settings.max_batch_size)


class CompareRequest(BaseModel):
    requests: list[PredictionRequest] = Field(min_length=2, max_length=4)


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info("service_started", extra={"demo_mode": settings.demo_mode})
    yield


app = FastAPI(
    title="InteractionCost API",
    version="1.0.0",
    description="Predicts observed conversational patterns from initial requests.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.allowed_origins.split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["content-type"],
    allow_credentials=False,
)


def _processed_path() -> Path:
    return settings.data_dir / "processed" / "conversations.parquet"


@app.middleware("http")
async def request_log(request: Request, call_next: Any):
    started = time.perf_counter()
    response = await call_next(request)
    logger.info(
        "request_complete",
        extra={
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": round((time.perf_counter() - started) * 1000, 2),
        },
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/status")
def status() -> dict[str, Any]:
    return {
        "mode": "demo" if settings.demo_mode else "research",
        "artifact_available": settings.model_path.is_file(),
        "synthetic_demo_available": settings.demo_mode,
        "data_available": settings.data_dir.exists(),
    }


@app.get("/api/v1/capabilities")
def capabilities() -> dict[str, Any]:
    return {
        "prediction_targets": ["observed_user_turns", "followup_probability"],
        "unavailable_targets": [
            "clarification_probability",
            "reformulation_probability",
            "multi_step_probability",
            "complexity_index",
        ],
        "batch_limit": settings.max_batch_size,
        "request_limit_chars": settings.max_request_chars,
    }


@app.post("/api/v1/predict")
def prediction(payload: PredictionRequest) -> dict[str, Any]:
    result = predict(payload.text)
    if not result.get("available"):
        raise HTTPException(
            status_code=503, detail={"code": "model_unavailable", "message": result["reason"]}
        )
    return result


@app.post("/api/v1/predict/batch")
def batch(payload: BatchRequest) -> dict[str, Any]:
    return {"predictions": [predict(item.text) for item in payload.requests]}


@app.post("/api/v1/predict/compare")
def compare(payload: CompareRequest) -> dict[str, Any]:
    return {
        "comparisons": [predict(item.text) for item in payload.requests],
        "causal_note": "Differences are model associations and do not establish that rewording causes an outcome change.",
    }


@app.post("/api/v1/features/extract")
def features(payload: PredictionRequest) -> dict[str, Any]:
    return {
        "features": extract_features(payload.text),
        "language": {"code": "und", "method": "identification unavailable"},
    }


@app.get("/api/v1/features")
def features_list() -> list[dict[str, str]]:
    return feature_registry()


@app.get("/api/v1/analytics/overview")
def overview() -> dict[str, Any]:
    path = _processed_path()
    if not path.is_file():
        return {
            "available": False,
            "reason": "No processed research dataset has been registered.",
            "synthetic": False,
        }
    try:
        with duckdb.connect(":memory:", read_only=False) as connection:
            row = connection.execute(
                "SELECT count(*), quantile_cont(targets.user_turns, 0.5), "
                "avg(CASE WHEN targets.followup THEN 1.0 ELSE 0.0 END), "
                "count(DISTINCT language), count(DISTINCT source) "
                "FROM read_parquet(?)",
                [str(path)],
            ).fetchone()
            languages = connection.execute(
                "SELECT language, count(*) AS n FROM read_parquet(?) "
                "GROUP BY language ORDER BY n DESC LIMIT 12",
                [str(path)],
            ).fetchall()
            distribution = connection.execute(
                "SELECT least(targets.user_turns, 20) AS turns, count(*) AS n "
                "FROM read_parquet(?) GROUP BY turns ORDER BY turns LIMIT 20",
                [str(path)],
            ).fetchall()
    except duckdb.Error:
        logger.exception("analytics_query_failed")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "analytics_unavailable",
                "message": "Processed analytical data could not be read.",
            },
        ) from None
    return {
        "available": True,
        "synthetic": False,
        "source_count": row[4],
        "conversations": row[0],
        "median_observed_user_turns": row[1],
        "observed_followup_rate": row[2],
        "language_count": row[3],
        "language_distribution": [{"language": item[0], "count": item[1]} for item in languages],
        "turn_distribution": [{"turns": item[0], "count": item[1]} for item in distribution],
        "limitations": [
            "Descriptive statistics for the locally registered processed dataset.",
            "No privacy or source-overlap audit is implied by these aggregates.",
        ],
    }


def _query_parquet(sql: str, params: list[Any] | None = None) -> list[tuple[Any, ...]]:
    """Run bounded, read-only analytics against the locally registered Parquet file."""
    path = _processed_path()
    if not path.is_file():
        raise HTTPException(
            status_code=404,
            detail={
                "code": "dataset_unavailable",
                "message": "No processed research dataset is registered.",
            },
        )
    try:
        with duckdb.connect(":memory:") as connection:
            return connection.execute(sql, [str(path), *(params or [])]).fetchall()
    except duckdb.Error:
        logger.exception("research_query_failed")
        raise HTTPException(
            status_code=503,
            detail={
                "code": "analytics_unavailable",
                "message": "Research data could not be queried.",
            },
        ) from None


@app.get("/api/v1/analytics/distributions")
def distributions() -> dict[str, Any]:
    rows = _query_parquet(
        "SELECT least(targets.user_turns, 20), count(*) FROM read_parquet(?) GROUP BY 1 ORDER BY 1"
    )
    return {
        "available": True,
        "unit": "observed user messages",
        "bins": [{"turns": row[0], "count": row[1], "overflow": row[0] == 20} for row in rows],
    }


@app.get("/api/v1/analytics/languages")
def language_analytics(limit: int = Query(default=50, ge=1, le=200)) -> dict[str, Any]:
    rows = _query_parquet(
        "SELECT coalesce(language, 'unknown'), count(*), "
        "avg(targets.user_turns), avg(CASE WHEN targets.followup THEN 1.0 ELSE 0.0 END) "
        "FROM read_parquet(?) GROUP BY 1 ORDER BY 2 DESC LIMIT ?",
        [limit],
    )
    return {
        "available": True,
        "groups": [
            {"language": r[0], "count": r[1], "mean_user_turns": r[2], "followup_rate": r[3]}
            for r in rows
        ],
    }


@app.get("/api/v1/analytics/domains")
def domain_analytics() -> dict[str, Any]:
    # Domain classification is not yet stored in the canonical feature schema.
    return {"available": False, "reason": "Domain labels are not present in the processed dataset."}


@app.get("/api/v1/analytics/correlations")
def correlation_analytics() -> dict[str, Any]:
    rows = _query_parquet(
        "SELECT corr(features.words, targets.user_turns), "
        "corr(features.chars, targets.user_turns), count(*) FROM read_parquet(?)"
    )
    return {
        "available": True,
        "method": "Pearson correlation",
        "n": rows[0][2],
        "associations": [
            {"feature": "words", "outcome": "observed_user_turns", "value": rows[0][0]},
            {"feature": "chars", "outcome": "observed_user_turns", "value": rows[0][1]},
        ],
        "causal_claim": False,
    }


@app.get("/api/v1/analytics/conversation-patterns")
def conversation_patterns() -> dict[str, Any]:
    rows = _query_parquet(
        "SELECT avg(CASE WHEN targets.clarification IS TRUE THEN 1.0 ELSE 0.0 END), "
        "count(*) FILTER (WHERE targets.clarification IS NOT NULL), "
        "avg(CASE WHEN targets.reformulation IS TRUE THEN 1.0 ELSE 0.0 END), "
        "count(*) FILTER (WHERE targets.reformulation IS NOT NULL), "
        "avg(CASE WHEN targets.multi_step IS TRUE THEN 1.0 ELSE 0.0 END), "
        "count(*) FILTER (WHERE targets.multi_step IS NOT NULL) FROM read_parquet(?)"
    )[0]
    return {
        "available": True,
        "label_status": "weak heuristic labels; not verified ground truth",
        "rates": {
            "clarification": {"rate": rows[0], "labeled_n": rows[1]},
            "reformulation": {"rate": rows[2], "labeled_n": rows[3]},
            "multi_step": {"rate": rows[4], "labeled_n": rows[5]},
        },
    }


def _model_metrics() -> dict[str, Any] | None:
    return _json_sidecar(settings.model_path.with_suffix(".metrics.json"))


def _json_sidecar(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


@app.get("/api/v1/models/{model_id}")
def model_detail(model_id: str) -> dict[str, Any]:
    if model_id not in {"interactioncost-local", "synthetic-demo-v1"}:
        raise HTTPException(
            status_code=404, detail={"code": "model_not_found", "message": "Model not found."}
        )
    available = (
        settings.model_path.is_file() if model_id == "interactioncost-local" else settings.demo_mode
    )
    if not available:
        raise HTTPException(
            status_code=404, detail={"code": "model_not_found", "message": "Model not found."}
        )
    return {
        "id": model_id,
        "mode": "trained" if model_id == "interactioncost-local" else "synthetic-demo",
        "validated": model_id == "interactioncost-local",
        "metrics": _model_metrics() if model_id == "interactioncost-local" else None,
        "limitations": [
            "Only observed turn count and follow-up are modeled.",
            "Predictive associations do not imply causation.",
        ],
    }


@app.get("/api/v1/models/{model_id}/metrics")
def model_metrics(model_id: str) -> dict[str, Any]:
    detail = model_detail(model_id)
    return {"available": detail["metrics"] is not None, "metrics": detail["metrics"]}


@app.get("/api/v1/models/{model_id}/calibration")
def model_calibration(model_id: str) -> dict[str, Any]:
    model_detail(model_id)
    return {"available": False, "reason": "Calibration has not been fitted for this model."}


@app.get("/api/v1/models/{model_id}/importance")
def model_importance(model_id: str) -> dict[str, Any]:
    model_detail(model_id)
    return {
        "available": False,
        "reason": "Global feature importance artifacts have not been generated.",
    }


@app.get("/api/v1/models/{model_id}/slices")
def model_slices(model_id: str) -> dict[str, Any]:
    model_detail(model_id)
    return {"available": False, "reason": "Evaluation slice artifacts have not been generated."}


@app.get("/api/v1/features/{feature_id}")
def feature_detail(feature_id: str) -> dict[str, Any]:
    item = next((feature for feature in feature_registry() if feature["name"] == feature_id), None)
    if item is None:
        raise HTTPException(
            status_code=404, detail={"code": "feature_not_found", "message": "Feature not found."}
        )
    return item


@app.get("/api/v1/experiments")
def experiments() -> dict[str, Any]:
    directory = Path("artifacts/experiments")
    runs = []
    if directory.is_dir():
        for path in sorted(directory.glob("*/manifest.json")):
            data = _json_sidecar(path)
            if data:
                runs.append(data)
    return {"available": True, "runs": runs, "count": len(runs)}


@app.get("/api/v1/experiments/{experiment_id}")
def experiment_detail(experiment_id: str) -> dict[str, Any]:
    if not experiment_id.replace("-", "").replace("_", "").isalnum():
        raise HTTPException(
            status_code=404,
            detail={"code": "experiment_not_found", "message": "Experiment not found."},
        )
    path = Path("artifacts/experiments") / experiment_id / "manifest.json"
    data = _json_sidecar(path)
    if data is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "experiment_not_found", "message": "Experiment not found."},
        )
    return data


@app.get("/api/v1/ablation")
def ablation() -> dict[str, Any]:
    return {
        "available": False,
        "runs": [],
        "reason": "No comparable ablation runs have been completed.",
    }


@app.get("/api/v1/reports")
def reports() -> dict[str, Any]:
    directory = Path("artifacts/reports")
    files = (
        sorted(
            p.name
            for p in directory.iterdir()
            if p.is_file() and p.suffix in {".md", ".html", ".json"}
        )
        if directory.is_dir()
        else []
    )
    return {"available": bool(files), "reports": files}


@app.get("/api/v1/conversations")
def conversations(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    language: str | None = Query(default=None, max_length=32),
) -> dict[str, Any]:
    predicate = " WHERE language = ?" if language else ""
    params: list[Any] = [language] if language else []
    rows = _query_parquet(
        "SELECT conversation_id, source, language, targets.user_turns, "
        "targets.followup, features.words, features.constraints "
        "FROM read_parquet(?)" + predicate + " ORDER BY conversation_id LIMIT ? OFFSET ?",
        [*params, limit, offset],
    )
    total = _query_parquet("SELECT count(*) FROM read_parquet(?)" + predicate, params)[0][0]
    return {
        "items": [
            {
                "id": r[0],
                "source": r[1],
                "language": r[2],
                "observed_user_turns": r[3],
                "followup": r[4],
                "initial_word_count": r[5],
                "constraint_signal_count": r[6],
            }
            for r in rows
        ],
        "total": total,
        "offset": offset,
        "limit": limit,
        "privacy_note": "Only sanitized metadata and aggregate features are returned; transcripts are never exposed.",
    }


@app.get("/api/v1/models")
def models() -> dict[str, Any]:
    registered = []
    if settings.model_path.is_file():
        registered.append(
            {"id": "interactioncost-local", "path": "registered local artifact", "mode": "trained"}
        )
    if settings.demo_mode:
        registered.append({"id": "synthetic-demo-v1", "mode": "synthetic-demo", "validated": False})
    return {"models": registered}


@app.get("/api/v1/datasets")
def datasets() -> list[dict[str, str]]:
    return [
        {
            "id": "allenai/WildChat-1M",
            "status": "available",
            "license": "ODC-BY",
            "note": "Public non-toxic release; locally acquire before use.",
        },
        {
            "id": "allenai/WildChat-4.8M",
            "status": "available",
            "license": "ODC-BY",
            "note": "Potentially overlaps earlier WildChat release; not independent validation.",
        },
        {
            "id": "lmsys/lmsys-chat-1m",
            "status": "gated",
            "license": "Dataset License Agreement",
            "note": "Requires accepted access; no gate bypass.",
        },
    ]
