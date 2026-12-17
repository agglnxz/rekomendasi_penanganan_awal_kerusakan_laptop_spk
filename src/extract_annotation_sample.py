#!/usr/bin/env python3
"""Create a reproducible, deduplicated topic-stratified sample from English-only laptop rows."""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
from analyze_dataset import KEYWORD_GROUPS  # noqa: E402

INPUT_CSV = ROOT / "dataset" / "processed" / "laptop_records_english.csv"
OUTPUT_CSV = ROOT / "dataset" / "processed" / "sample_annotation_english.csv"
SAMPLE_SIZE = 200
RANDOM_STATE = 42
MIN_WORDS = 8
DEFAULT_REPAIR_STATUS = "Fixed"
NO_TOPIC = "Lain / tidak terdeteksi"
ANNOTATION_COLUMNS = (
    "extracted_symptom",
    "extracted_action",
    "text_type",
    "notes",
    "action_status",
    "case_review_status",
)
OUTPUT_COLUMNS = ["sample_id", "id", "problem", "detected_topic", *ANNOTATION_COLUMNS]


def proportional_quotas(strata_sizes: pd.Series, target_size: int) -> pd.Series:
    """Allocate integer sample quotas proportionally via largest-remainder method."""
    population = int(strata_sizes.sum())
    if target_size > population:
        raise ValueError(f"Sampel {target_size} melebihi populasi {population}.")
    exact = strata_sizes.astype(float).mul(target_size / population)
    quotas = exact.apply(int).astype(int)
    remainder = target_size - int(quotas.sum())
    order = sorted(
        strata_sizes.index,
        key=lambda label: (-(exact[label] - quotas[label]), str(label)),
    )
    for label in order[:remainder]:
        quotas.loc[label] += 1
    return quotas


def assign_topic_strata(records: pd.DataFrame, no_topic: str = NO_TOPIC) -> pd.DataFrame:
    """Detect keyword topics and assign each row to its rarest matching topic stratum."""
    patterns = {label: re.compile(pattern, re.IGNORECASE) for label, pattern in KEYWORD_GROUPS.items()}
    topic_order = {label: index for index, label in enumerate(KEYWORD_GROUPS)}

    def detect_topics(text: str) -> list[str]:
        return [label for label, pattern in patterns.items() if pattern.search(text)]

    enriched = records.copy()
    enriched["_topics"] = enriched["problem"].map(detect_topics)
    enriched["detected_topic"] = enriched["_topics"].map(
        lambda labels: "; ".join(labels) if labels else no_topic
    )
    # Topic frequencies are calculated on the current candidate pool rather than
    # reusing frequencies from the full multilingual audit.
    topic_counts = {
        label: sum(label in labels for labels in enriched["_topics"])
        for label in KEYWORD_GROUPS
    }

    def primary_topic(labels: list[str]) -> str:
        if not labels:
            return no_topic
        return min(labels, key=lambda label: (topic_counts[label], topic_order[label]))

    enriched["_stratum"] = enriched["_topics"].map(primary_topic)
    return enriched


def sample_by_strata(
    records: pd.DataFrame,
    target_size: int,
    seed: int,
) -> tuple[pd.DataFrame, pd.Series]:
    """Draw a reproducible stratified sample and return it shuffled with its quotas."""
    quotas = proportional_quotas(records["_stratum"].value_counts().sort_index(), target_size)
    sampled = [
        records.loc[records["_stratum"].eq(stratum)].sample(n=int(quotas.loc[stratum]), random_state=seed)
        for stratum in sorted(quotas.index, key=str)
        if int(quotas.loc[stratum]) > 0
    ]
    shuffled = pd.concat(sampled, ignore_index=True).sample(frac=1, random_state=seed).reset_index(drop=True)
    return shuffled, quotas


def format_annotation_frame(sample: pd.DataFrame, start_number: int = 1) -> pd.DataFrame:
    """Format sampled rows into the standard annotation CSV schema."""
    formatted = sample[["id", "problem", "detected_topic"]].copy()
    formatted.insert(
        0,
        "sample_id",
        [f"EN-SMP-{i:03d}" for i in range(start_number, start_number + len(formatted))],
    )
    for column in ANNOTATION_COLUMNS:
        formatted[column] = ""
    return formatted[OUTPUT_COLUMNS]


def _load_clean_candidates(
    input_path: Path,
    repair_status: str,
    min_words: int,
    sample_size: int,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Load English-only records and filter by status, minimum word count, and uniqueness."""
    if not input_path.is_file():
        raise FileNotFoundError(
            f"File {input_path.name} belum tersedia. Jalankan filter_english_laptops.py dahulu."
        )
    data = pd.read_csv(input_path, encoding="utf-8-sig", keep_default_na=False)
    required = {"id", "problem", "language_status", "repair_status"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak tersedia: {sorted(missing)}")
    if not data["language_status"].eq("english").all():
        raise ValueError("Input memuat baris yang tidak berstatus english. Periksa hasil filter bahasa.")

    total_english = len(data)
    records = data.loc[data["problem"].astype(str).str.strip().ne("")].copy()
    records["id"] = records["id"].astype(str)
    records["problem"] = records["problem"].astype(str).str.strip()

    if repair_status.strip().casefold() != "all":
        target_status = repair_status.strip().casefold()
        records = records.loc[
            records["repair_status"].astype(str).str.strip().str.casefold().eq(target_status)
        ].copy()
    after_status = len(records)

    records["_word_count"] = records["problem"].str.split().str.len()
    records = records.loc[records["_word_count"] >= min_words].copy()
    after_min_words = len(records)

    records["_problem_norm"] = records["problem"].str.casefold()
    records = records.drop_duplicates(subset=["_problem_norm"], keep="first").copy()
    after_dedup = len(records)

    if after_dedup < sample_size:
        raise ValueError(f"Hanya ada {after_dedup} kandidat bersih; perlu minimal {sample_size}.")

    counts = {
        "total_english": total_english,
        "after_status": after_status,
        "after_min_words": after_min_words,
        "after_dedup": after_dedup,
    }
    return records, counts


def main() -> None:
    """Run the stratified annotation sample generator CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT_CSV)
    parser.add_argument("--output", type=Path, default=OUTPUT_CSV)
    parser.add_argument("--sample-size", type=int, default=SAMPLE_SIZE)
    parser.add_argument("--seed", type=int, default=RANDOM_STATE)
    parser.add_argument("--min-words", type=int, default=MIN_WORDS)
    parser.add_argument(
        "--repair-status",
        type=str,
        default=DEFAULT_REPAIR_STATUS,
        help="Filter repair_status tertentu (mis. 'Fixed'), atau 'all' untuk semua status.",
    )
    args = parser.parse_args()

    records, counts = _load_clean_candidates(
        args.input,
        repair_status=args.repair_status,
        min_words=args.min_words,
        sample_size=args.sample_size,
    )
    stratified = assign_topic_strata(records)
    sampled, quotas = sample_by_strata(stratified, args.sample_size, args.seed)
    sample = format_annotation_frame(sampled, start_number=1)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    sample.to_csv(args.output, index=False, encoding="utf-8-sig")

    print(f"Total data English: {counts['total_english']:,}")
    print(f"Setelah filter repair_status='{args.repair_status}': {counts['after_status']:,}")
    print(f"Setelah filter min_words>={args.min_words}: {counts['after_min_words']:,}")
    print(f"Setelah deduplikasi teks identik: {counts['after_dedup']:,}")
    print(f"Sampel anotasi: {len(sample)}; random_state={args.seed}")
    print(f"Kuota strata: {quotas.astype(int).to_dict()}")
    print(f"File: {args.output}")


if __name__ == "__main__":
    main()
