#!/usr/bin/env python3
"""Detect the dominant language of ORA laptop problem descriptions.

The country column is retained as metadata but is NOT used as a language label.
Short/ambiguous texts are sent to a review file instead of being guessed.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Any

import pandas as pd
from lingua import Language, LanguageDetectorBuilder
from text_processing import clean_source_text

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "dataset" / "processed" / "laptop_records.csv"
OUTPUT_DIR = ROOT / "dataset" / "processed"

# Screening thresholds calibrated from manual audit (n=200):
# - MIN_WORDS=3 & MIN_ALPHA_CHARS=15 filter out ultra-short rows that lack
#   usable symptom-action context for CBR.
# - MIN_TOP_SCORE=0.30 & MIN_SCORE_MARGIN=0.15 rescue short technical English
#   descriptions (e.g., "NEW SSD WINDOWS 10 INSTALLED CLEANED.") that previously
#   fell into review_uncertain under 0.80/0.20, with 0% false positives in the
#   reviewed sample.
MIN_ALPHA_CHARS = 15
MIN_WORDS = 3
MIN_TOP_SCORE = 0.30
MIN_SCORE_MARGIN = 0.15

WORD_PATTERN = re.compile(r"[^\W_]+", flags=re.UNICODE)
ALPHA_PATTERN = re.compile(r"[A-Za-z]")


def build_detector() -> Any:
    """Build Lingua detector using high-accuracy mode for short descriptions."""
    # Keep Lingua's default high-accuracy mode. Its documentation warns that
    # low-accuracy mode noticeably degrades detection for short texts.
    return LanguageDetectorBuilder.from_all_languages().build()


def _make_language_result(
    language: str,
    score: float,
    margin: float,
    status: str,
) -> dict[str, object]:
    """Construct a standardized language classification payload."""
    return {
        "detected_language": language,
        "language_score": round(score, 4),
        "language_margin": round(margin, 4),
        "language_status": status,
    }


def classify_language(
    text: str,
    detector: Any,
    min_top_score: float = MIN_TOP_SCORE,
    min_score_margin: float = MIN_SCORE_MARGIN,
) -> dict[str, object]:
    """Classify dominant language and screening status for one problem text."""
    value = "" if text is None else str(text).strip()
    if not value:
        return _make_language_result("UNKNOWN", 0.0, 0.0, "empty")

    words = WORD_PATTERN.findall(value)
    alpha_count = len(ALPHA_PATTERN.findall(value))
    if len(words) < MIN_WORDS or alpha_count < MIN_ALPHA_CHARS:
        return _make_language_result("SHORT_OR_AMBIGUOUS", 0.0, 0.0, "review_short")

    confidence_values = detector.compute_language_confidence_values(value)
    if not confidence_values:
        return _make_language_result("UNKNOWN", 0.0, 0.0, "review_uncertain")

    top_confidence = confidence_values[0]
    top_language = top_confidence.language
    top_score = float(top_confidence.value)
    second_score = float(confidence_values[1].value) if len(confidence_values) > 1 else 0.0
    margin = top_score - second_score
    language_name = getattr(top_language, "name", str(top_language))

    if top_score < min_top_score or margin < min_score_margin:
        status = "review_uncertain"
    elif top_language == Language.ENGLISH:
        status = "english"
    else:
        status = "non_english"

    return _make_language_result(language_name, top_score, margin, status)


def _load_laptop_records(input_path: Path) -> pd.DataFrame:
    """Load and validate input CSV, filtering to laptop product category rows."""
    if not input_path.is_file():
        raise FileNotFoundError(f"Input tidak ditemukan: {input_path}")

    data = pd.read_csv(input_path, encoding="utf-8-sig", keep_default_na=False)
    required = {"id", "problem", "product_category"}
    missing = required.difference(data.columns)
    if missing:
        raise ValueError(f"Kolom wajib tidak ditemukan: {sorted(missing)}")

    laptops = data.loc[
        data["product_category"].astype(str).str.strip().str.casefold().eq("laptop")
    ].copy()
    laptops["problem"] = laptops["problem"].astype(str)
    return laptops


def _annotate_languages(
    problems: pd.Series,
    detector: Any,
    min_top_score: float,
    min_score_margin: float,
) -> pd.DataFrame:
    """Run language detection across cleaned problem descriptions."""
    annotations = []
    cleaned_problem = problems.map(clean_source_text)
    total = len(cleaned_problem)
    for index, text in enumerate(cleaned_problem, start=1):
        annotations.append(
            classify_language(
                text,
                detector,
                min_top_score=min_top_score,
                min_score_margin=min_score_margin,
            )
        )
        if index % 500 == 0:
            print(f"Memeriksa bahasa: {index:,}/{total:,}")
    return pd.DataFrame(annotations, index=problems.index)


def _export_audit_sample(
    df: pd.DataFrame,
    output_path: Path,
    sample_size: int,
    seed: int,
) -> None:
    """Sample records for manual language auditing and write to CSV."""
    sample = (
        df.sample(n=min(sample_size, len(df)), random_state=seed).copy()
        if len(df)
        else df.copy()
    )
    sample["manual_language_check"] = ""
    sample.to_csv(output_path, index=False, encoding="utf-8-sig")


def _build_filter_report(
    input_path: Path,
    total_count: int,
    counts: pd.Series,
    min_top_score: float,
    min_score_margin: float,
) -> str:
    """Build markdown summary report for language screening results."""
    report_lines = [
        "# Laporan filter bahasa dataset laptop ORA",
        "",
        f"- Input: `{input_path}`",
        f"- Total catatan laptop yang diperiksa: {total_count:,}",
        f"- Ambang minimum kata: {MIN_WORDS}",
        f"- Ambang minimum huruf alfabet: {MIN_ALPHA_CHARS}",
        f"- Skor bahasa teratas minimum: {min_top_score:.2f}",
        f"- Selisih skor teratas-kedua minimum: {min_score_margin:.2f}",
        "",
        "## Hasil klasifikasi",
        "",
        "| Status | Jumlah |",
        "|---|---:|",
    ]
    for status, count in counts.items():
        report_lines.append(f"| {status} | {count:,} |")

    report_lines += [
        "",
        "## Catatan metodologis",
        "",
        "1. Kolom negara tidak dipakai sebagai pengganti deteksi bahasa. Negara hanya dipertahankan sebagai metadata.",
        "2. Status `english` adalah hasil penyaringan otomatis berbasis Lingua dan ambang terkalibrasi, lalu diaudit lewat sampel acak.",
        "3. Teks pendek atau ambigu masuk ke `laptop_records_language_review.csv`, bukan dipaksa menjadi Inggris/non-Inggris.",
        "4. Periksa `language_review_sample.csv` dan `language_english_audit_sample.csv` secara manual. Isi kolom `manual_language_check` dengan English / Non-English / Mixed / Unclear.",
        "5. Jika pemeriksaan manual menemukan kesalahan, sesuaikan ambang atau buat daftar koreksi manual yang terdokumentasi.",
        "6. Lingua mendeteksi bahasa dominan suatu deskripsi; teks campuran tetap perlu ditinjau.",
        "",
        "## File keluaran",
        "",
        "- `laptop_records_language_audited.csv`: semua catatan laptop dengan hasil deteksi bahasa.",
        "- `laptop_records_english.csv`: hanya catatan berstatus `english`.",
        "- `laptop_records_non_english.csv`: catatan yang terdeteksi non-Inggris.",
        "- `laptop_records_language_review.csv`: teks pendek/ambigu untuk tinjauan manusia.",
        "- `language_review_sample.csv`: sampel acak dari catatan yang perlu ditinjau.",
        "- `language_english_audit_sample.csv`: sampel acak dari catatan yang diterima sebagai bahasa Inggris untuk pemeriksaan false positive.",
        "",
    ]
    return "\n".join(report_lines)


def main() -> None:
    """Run the language screening pipeline CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--sample-size", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--min-top-score", type=float, default=MIN_TOP_SCORE)
    parser.add_argument("--min-score-margin", type=float, default=MIN_SCORE_MARGIN)
    args = parser.parse_args()

    data = _load_laptop_records(args.input)
    detector = build_detector()
    language_info = _annotate_languages(
        data["problem"],
        detector,
        min_top_score=args.min_top_score,
        min_score_margin=args.min_score_margin,
    )
    audited = pd.concat([data, language_info], axis=1)

    english = audited.loc[audited["language_status"].eq("english")].copy()
    review = audited.loc[audited["language_status"].str.startswith("review_")].copy()
    non_english = audited.loc[audited["language_status"].eq("non_english")].copy()

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    audited.to_csv(OUTPUT_DIR / "laptop_records_language_audited.csv", index=False, encoding="utf-8-sig")
    english.to_csv(OUTPUT_DIR / "laptop_records_english.csv", index=False, encoding="utf-8-sig")
    review.to_csv(OUTPUT_DIR / "laptop_records_language_review.csv", index=False, encoding="utf-8-sig")
    non_english.to_csv(OUTPUT_DIR / "laptop_records_non_english.csv", index=False, encoding="utf-8-sig")

    _export_audit_sample(review, OUTPUT_DIR / "language_review_sample.csv", args.sample_size, args.seed)
    _export_audit_sample(english, OUTPUT_DIR / "language_english_audit_sample.csv", args.sample_size, args.seed)

    counts = audited["language_status"].value_counts()
    report_path = OUTPUT_DIR / "language_filter_report.md"
    report_path.write_text(
        _build_filter_report(args.input, len(audited), counts, args.min_top_score, args.min_score_margin),
        encoding="utf-8",
    )

    print("\nRingkasan hasil:")
    print(counts.to_string())
    print(f"\nDataset Inggris: {len(english):,}")
    print(f"Perlu tinjauan: {len(review):,}")
    print(f"Non-Inggris: {len(non_english):,}")
    print(f"Laporan: {report_path}")


if __name__ == "__main__":
    main()
