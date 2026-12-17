#!/usr/bin/env python3
"""Create an additional annotation batch from the English-only laptop set."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
from extract_annotation_sample import (  # noqa: E402
    assign_topic_strata,
    format_annotation_frame,
    proportional_quotas,
    sample_by_strata,
)

INPUT_PATH = ROOT / "dataset" / "processed" / "laptop_records_english.csv"
ANNOTATED_PATH = ROOT / "dataset" / "processed" / "sample_annotation_english.csv"
OUTPUT_PATH = ROOT / "dataset" / "processed" / "annotation_batch_002_english.csv"
NO_TOPIC = "Lain / tidak terdeteksi"


def allocate_quotas(strata_sizes: pd.Series, size: int) -> pd.Series:
    """Allocate batch sample quotas proportionally across strata."""
    return proportional_quotas(strata_sizes, size)


def _load_unannotated_candidates(input_path: Path, annotated_path: Path) -> pd.DataFrame:
    """Load English laptop records excluding IDs already present in the first sample."""
    for path in (input_path, annotated_path):
        if not path.is_file():
            raise FileNotFoundError(f"File tidak ditemukan: {path}")

    data = pd.read_csv(input_path, encoding="utf-8-sig", keep_default_na=False)
    annotations = pd.read_csv(annotated_path, encoding="utf-8-sig", keep_default_na=False)
    if not data["language_status"].eq("english").all():
        raise ValueError("Dataset input bukan English-only.")

    annotated_ids = set(annotations["id"].astype(str))
    records = data.loc[data["problem"].astype(str).str.strip().ne(), ["id", "problem"]].copy()
    records["id"] = records["id"].astype(str)
    records = records.loc[~records["id"].isin(annotated_ids)].copy()
    records["problem"] = records["problem"].astype(str).str.strip()
    return records


def main() -> None:
    """Run the second-batch annotation extractor CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=800)
    parser.add_argument("--seed", type=int, default=43)
    parser.add_argument("--start-number", type=int, default=201)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if OUTPUT_PATH.exists() and not args.overwrite:
        raise FileExistsError(f"{OUTPUT_PATH} sudah ada. Gunakan --overwrite jika memang ingin mengganti.")

    records = _load_unannotated_candidates(INPUT_PATH, ANNOTATED_PATH)
    stratified = assign_topic_strata(records, no_topic=NO_TOPIC)
    sampled, _ = sample_by_strata(stratified, args.size, args.seed)
    batch = format_annotation_frame(sampled, start_number=args.start_number)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    batch.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"Data baru yang tersedia: {len(records):,}")
    print(f"Batch dibuat: {len(batch):,}; seed={args.seed}")
    print(f"File: {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
