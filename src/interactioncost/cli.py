from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path
from uuid import uuid4

import polars as pl

from interactioncost.features import extract_features
from interactioncost.ingestion import PROFILES, acquire
from interactioncost.labels import label_conversation
from interactioncost.normalize import normalize_record
from interactioncost.training import train


def prepare(input_path: Path, output_path: Path, source: str, revision: str) -> None:
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite existing dataset: {output_path}")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    parts_dir = output_path.with_name(f".{output_path.name}.parts-{uuid4().hex}")
    parts_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    accepted = malformed = part = 0

    def flush() -> None:
        nonlocal rows, part
        if rows:
            pl.DataFrame(rows).write_parquet(
                parts_dir / f"part-{part:06d}.parquet", compression="zstd"
            )
            rows, part = [], part + 1

    for line_number, line in enumerate(input_path.open(encoding="utf-8"), start=1):
        try:
            record = normalize_record(json.loads(line), source, revision)
            if record is None:
                malformed += 1
                continue
            record["targets"] = label_conversation(record["messages"])
            record["features"] = extract_features(str(record["initial_user_message"]))
            rows.append(record)
            accepted += 1
            if len(rows) >= 2_000:
                flush()
        except (json.JSONDecodeError, TypeError, ValueError) as exc:
            malformed += 1
            print(f"Skipping malformed line {line_number}: {type(exc).__name__}")
    flush()
    if part:
        pl.scan_parquet(str(parts_dir / "*.parquet")).sink_parquet(output_path, compression="zstd")
    digest = hashlib.sha256()
    if output_path.exists():
        with output_path.open("rb") as output_file:
            for chunk in iter(lambda: output_file.read(1_048_576), b""):
                digest.update(chunk)
    manifest = {
        "source": source,
        "revision": revision,
        "accepted_conversations": accepted,
        "malformed_or_empty": malformed,
        "parquet_sha256": digest.hexdigest() if output_path.exists() else None,
    }
    output_path.with_suffix(".manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    shutil.rmtree(parts_dir)
    print(f"Wrote {accepted} normalized conversations to {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(prog="interactioncost")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("prepare-jsonl", help="Normalize exported source records to private Parquet")
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--source", required=True)
    p.add_argument("--revision", required=True)
    t = sub.add_parser(
        "train", help="Fit baseline models and write metrics from normalized Parquet"
    )
    t.add_argument("input", type=Path)
    t.add_argument("--output", type=Path, default=Path("artifacts/models/interactioncost.joblib"))
    t.add_argument("--seed", type=int, default=42)
    t.add_argument("--max-rows", type=int, default=100_000)
    d = sub.add_parser("download", help="Stream a supported Hub dataset to private local Parquet")
    d.add_argument(
        "source", choices=("allenai/WildChat-1M", "allenai/WildChat-4.8M", "lmsys/lmsys-chat-1m")
    )
    d.add_argument("--profile", choices=tuple(PROFILES), default="development")
    d.add_argument("--output", type=Path, required=True)
    d.add_argument("--seed", type=int, default=42)
    d.add_argument("--revision", default="main")
    d.add_argument(
        "--accept-source-terms",
        action="store_true",
        help="Confirm you reviewed and accepted the dataset terms",
    )
    args = parser.parse_args()
    if args.command == "prepare-jsonl":
        prepare(args.input, args.output, args.source, args.revision)
    elif args.command == "train":
        metrics = train(args.input, args.output, args.seed, args.max_rows)
        print(json.dumps(metrics, indent=2))
    elif args.command == "download":
        manifest = acquire(
            args.source,
            args.profile,
            args.output,
            args.seed,
            args.accept_source_terms,
            args.revision,
        )
        print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
