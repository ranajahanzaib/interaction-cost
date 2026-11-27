.PHONY: setup dev demo test lint format build docker-up download-data prepare-data label-data extract-features train evaluate

PROFILE ?= development
OUTPUT ?= data/processed/conversations.parquet
MODEL ?= artifacts/models/interactioncost.joblib
MAX_ROWS ?= 100000
REVISION ?= main
SOURCE ?= allenai/WildChat-1M
INPUT ?= data/processed/conversations.parquet
RAW_INPUT ?= data/raw/export.jsonl
ACCEPT_TERMS_FLAG ?=

setup:
	uv sync --all-groups
	cd apps/web && pnpm install --frozen-lockfile

dev:
	uv run uvicorn interactioncost.api:app --reload --app-dir src & cd apps/web && pnpm dev

demo:
	INTERACTIONCOST_DEMO_MODE=true uv run uvicorn interactioncost.api:app --reload --app-dir src

test:
	uv run pytest
	cd apps/web && pnpm build

lint:
	uv run ruff check src tests
	cd apps/web && pnpm lint && pnpm exec tsc --noEmit

format:
	uv run ruff format src tests

build:
	cd apps/web && pnpm build

prepare-data:
	uv run interactioncost prepare-jsonl $(RAW_INPUT) $(OUTPUT) --source $(SOURCE) --revision $(REVISION)

label-data: prepare-data

extract-features: prepare-data

train:
	uv run interactioncost train $(INPUT) --output $(MODEL) --max-rows $(MAX_ROWS)

evaluate: train
	@echo 'Holdout metrics are written beside the model artifact.'

docker-up:
	docker compose up --build

download-data:
	uv run interactioncost download $(SOURCE) --profile $(PROFILE) --output $(OUTPUT) --revision $(REVISION) $(ACCEPT_TERMS_FLAG)
