# Architecture

The repository separates presentation, API inference, private dataset preparation, and training. The Next.js App Router frontend submits only the initial user request to the versioned FastAPI API. Requests are validated and not persisted. API logs include route, status, and duration, never request bodies.

Offline JSONL normalization and the supported Hugging Face streaming adapter allowlist source, revision, model, language, messages, and a source-derived ID. Country, IP hashes, headers, and source-specific moderation objects are discarded. Processed conversation records are written incrementally to Zstandard-compressed Parquet; features are computed solely from the first nonempty user message. Parameterized DuckDB SELECT queries run in an in-memory connection to provide local aggregates and privacy-safe metadata summaries.

Training fits turn-count and follow-up models with one grouped holdout. The locally serialized artifact includes the feature schema and data fingerprint. Inference caches the configured local artifact by path and modification time; never point it at untrusted model files because joblib uses Python serialization.
