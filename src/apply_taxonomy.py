#!/usr/bin/env python3
"""Add reviewable device-scope and fault-category suggestions to project data."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
from taxonomy import classify_device_scope, classify_fault, suggest_grouping  # noqa: E402


ANNOTATION_FILES = (
    ROOT / "dataset" / "processed" / "sample_annotation_english.csv",
    ROOT / "dataset" / "processed" / "annotation_batch_002_english.csv",
)
FULL_INPUT = ROOT / "dataset" / "processed" / "laptop_records_english.csv"
FULL_OUTPUT = ROOT / "dataset" / "processed" / "laptop_records_english_grouped.csv"
GROUP_COLUMNS = ("device_scope", "fault_category", "grouping_status")


def apply_to_annotation_file(path: Path) -> tuple[int, int]:
    if not path.exists():
        return 0, 0
    data = pd.read_csv(path, encoding="utf-8-sig", keep_default_na=False)
    for column in GROUP_COLUMNS:
        if column not in data.columns:
            data[column] = ""

    suggestions = data.apply(lambda row: suggest_grouping(row.to_dict()), axis=1, result_type="expand")
    added_suggestions = 0
    for column in GROUP_COLUMNS:
        blank = data[column].astype(str).str.strip().eq("")
        data.loc[blank, column] = suggestions.loc[blank, column]
        added_suggestions += int(blank.sum()) if column == "grouping_status" else 0

    data.to_csv(path, index=False, encoding="utf-8-sig")
    return len(data), added_suggestions


def build_full_dataset_copy() -> tuple[int, int]:
    if not FULL_INPUT.exists():
        raise FileNotFoundError(f"Dataset laptop tidak ditemukan: {FULL_INPUT}")
    data = pd.read_csv(FULL_INPUT, encoding="utf-8-sig", keep_default_na=False)
    data["device_scope"] = data.apply(
        lambda row: classify_device_scope(row.get("problem", "")), axis=1
    )
    categories = data.apply(
        lambda row: classify_fault(
            row.get("problem", ""),
            text_type="both" if str(row.get("problem", "")).strip() else "action_only",
            device_scope=row["device_scope"],
        ),
        axis=1,
        result_type="expand",
    )
    categories.columns = ["fault_category", "grouping_status"]
    data[["fault_category", "grouping_status"]] = categories
    # Raw source text may combine symptom and action, so mark all inferred
    # categories for human review before treating them as fault labels.
    has_problem = data["problem"].astype(str).str.strip().ne("")
    data.loc[has_problem & data["device_scope"].eq("laptop"), "grouping_status"] = (
        "saran_otomatis_dari_teks_campuran_perlu_validasi"
    )
    data.to_csv(FULL_OUTPUT, index=False, encoding="utf-8-sig")
    return len(data), int(data["device_scope"].eq("non_laptop").sum())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--annotations-only",
        action="store_true",
        help="Tambahkan pengelompokan hanya ke file anotasi; jangan buat salinan seluruh dataset.",
    )
    args = parser.parse_args()

    for path in ANNOTATION_FILES:
        count, assigned = apply_to_annotation_file(path)
        if count:
            print(f"{path.name}: {count:,} baris; saran grouping baru {assigned:,}.")

    if not args.annotations_only:
        count, out_of_scope = build_full_dataset_copy()
        print(f"{FULL_OUTPUT.name}: {count:,} baris; scope non-laptop terdeteksi {out_of_scope:,}.")


if __name__ == "__main__":
    main()
