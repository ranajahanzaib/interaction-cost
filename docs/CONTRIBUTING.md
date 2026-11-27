# Contributing

Use `uv sync --all-groups` and `cd apps/web && pnpm install --frozen-lockfile`. Run `make lint` and `make test`. Add deterministic tests for data contracts and ensure new features use initial-request-only inputs. Never check in raw data, credentials, generated model artifacts, or private conversations. Document limitations and dataset licensing. Keep observed facts distinct from heuristic weak labels and synthetic demonstration data.
