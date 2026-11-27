# Training

1. Review `DATASETS.md` and source terms; obtain data yourself through an authorized route.
2. Export supported source records as JSON Lines and keep the raw file private.
3. Stream directly with `uv run interactioncost download SOURCE --profile development --output data/processed/conversations.parquet --accept-source-terms`, or normalize: `uv run interactioncost prepare-jsonl INPUT.jsonl data/processed/conversations.parquet --source SOURCE --revision REVISION`.
4. Fit baseline models: `uv run interactioncost train data/processed/conversations.parquet`.

Training requires at least 20 valid records and both follow-up classes in the training split. It uses a deterministic hash sample capped at 100,000 rows by default (change with `--max-rows`), then writes a joblib artifact and JSON metrics next to the artifact. The holdout is a single grouped split; there is no cross-validation, final-test lifecycle, temporal split, calibration, model registry, resource benchmark, or report generation yet. Do not publish unreviewed metrics or artifacts.
