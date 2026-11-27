# Reproducibility

Python packages are resolved by `uv` into `uv.lock`; JavaScript packages are resolved by pnpm into `apps/web/pnpm-lock.yaml`. Commit both lockfiles when dependencies change. Record source and revision on every normalized record, retain raw data only locally, and retain the resulting metrics JSON and model fingerprint with each run.

Resolved in this implementation: Node.js 22.22.2, pnpm 12.23.0, Next.js 16.4.6, React/React DOM 19.3.1, Tailwind CSS/PostCSS 4.3.5, TypeScript 5.9.3, ESLint 9.39.5 (the current Next.js ESLint plugins support through ESLint 9), Python 3.12.11 in the local uv environment, and Python 3.12.16 in the verified container build. The Python lock resolves FastAPI 0.165.0, scikit-learn 1.9.1, Polars 2.2.0, DuckDB 2.0.1, Hugging Face Datasets 5.2.0, PyArrow 26.0.1, NumPy 2.5.5, and SciPy 1.18.1. uv 0.10.9 created the Python lock. See the lockfiles for the full dependency graph.

The current training command accepts a random seed but only guarantees deterministic splitting and model seeds subject to platform/library behavior. It does not store a complete experiment manifest or source commit. Synthetic demo training uses a fixed random seed. Never compare metrics from incompatible data versions as if they were a controlled experiment.
