"""Explicitly consented, streamed Hugging Face dataset acquisition."""

from __future__ import annotations

import hashlib
import json
import shutil
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

import polars as pl
from datasets import load_dataset
from huggingface_hub import HfApi

from interactioncost.features import extract_features
from interactioncost.labels import label_conversation
from interactioncost.normalize import normalize_record

PROFILES: dict[str, int | None] = {
    "development": 10_000,
    "research": 100_000,
    "extended": 500_000,
    "full": None,
}


def _is_moderated(record: dict[str, Any]) -> bool:
    if record.get("toxic") is True:
        return True
    messages = record.get("conversation")
    return isinstance(messages, list) and any(
        isinstance(m, dict) and m.get("toxic") is True for m in messages
    )


def acquire(
    source: str,
    profile: str,
    output: Path,
    seed: int = 42,
    accept_source_terms: bool = False,
    revision: str = "main",
) -> dict[str, Any]:
    if not accept_source_terms:
        raise ValueError(
            "Review and accept the selected source terms, then pass --accept-source-terms"
        )
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile {profile!r}; choose one of {', '.join(PROFILES)}")
    if source not in {"allenai/WildChat-1M", "allenai/WildChat-4.8M", "lmsys/lmsys-chat-1m"}:
        raise ValueError("Unsupported dataset source")
    if output.exists():
        raise FileExistsError(f"Refusing to overwrite existing dataset: {output}")

    source_info = HfApi().dataset_info(source, revision=revision, token=True)
    resolved_revision = source_info.sha
    # token=True uses the user's configured Hugging Face credential and honors gated access.
    stream = load_dataset(
        source, split="train", streaming=True, revision=resolved_revision, token=True
    )
    limit = PROFILES[profile]
    if limit is not None:
        stream = stream.shuffle(seed=seed, buffer_size=10_000).take(limit)

    output.parent.mkdir(parents=True, exist_ok=True)
    parts_dir = output.with_name(f".{output.name}.run-{uuid4().hex}")
    parts_dir.mkdir(parents=True, exist_ok=True)
    accepted = excluded_moderation = malformed = duplicates = scanned = 0
    dedupe = sqlite3.connect(parts_dir / "seen.sqlite")
    dedupe.execute("CREATE TABLE seen (id TEXT PRIMARY KEY)")
    buffer: list[dict[str, Any]] = []
    part = 0

    def flush() -> None:
        nonlocal part, buffer
        if not buffer:
            return
        pl.DataFrame(buffer).write_parquet(
            parts_dir / f"part-{part:06d}.parquet", compression="zstd"
        )
        part += 1
        buffer = []

    for record in stream:
        scanned += 1
        if _is_moderated(record):
            excluded_moderation += 1
            continue
        normalized = normalize_record(record, source, resolved_revision)
        if normalized is None:
            malformed += 1
            continue
        identifier = str(normalized["conversation_id"])
        inserted = dedupe.execute("INSERT OR IGNORE INTO seen(id) VALUES (?)", (identifier,))
        if inserted.rowcount == 0:
            duplicates += 1
            continue
        normalized["targets"] = label_conversation(normalized["messages"])
        normalized["features"] = extract_features(str(normalized["initial_user_message"]))
        accepted += 1
        buffer.append(normalized)
        if len(buffer) >= 2_000:
            flush()
            dedupe.commit()
        if scanned % 1_000 == 0:
            print(
                f"Scanned {scanned:,}; retained {accepted:,}; excluded by moderation {excluded_moderation:,}"
            )
    flush()
    dedupe.commit()
    dedupe.close()
    if part:
        pl.scan_parquet(str(parts_dir / "*.parquet")).sink_parquet(output, compression="zstd")
    file_hash = hashlib.sha256()
    if output.exists():
        with output.open("rb") as file:
            for chunk in iter(lambda: file.read(1_048_576), b""):
                file_hash.update(chunk)
    manifest = {
        "source": source,
        "revision": resolved_revision,
        "profile": profile,
        "seed": seed,
        "sampling": "deterministic shuffled stream buffer (10,000)"
        if limit is not None
        else "full stream",
        "records_scanned": scanned,
        "accepted_conversations": accepted,
        "excluded_moderation": excluded_moderation,
        "malformed_or_empty": malformed,
        "duplicate_ids": duplicates,
        "parquet_sha256": file_hash.hexdigest() if output.exists() else None,
        "created_at": datetime.now(UTC).isoformat(),
        "note": "Sensitive metadata fields are not retained; regex PII redaction is incomplete.",
    }
    output.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    shutil.rmtree(parts_dir)
    return manifest
