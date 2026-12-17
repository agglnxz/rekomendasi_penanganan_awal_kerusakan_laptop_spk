#!/usr/bin/env python3
"""Evaluate CBR + Jaccard Similarity retrieval across similarity thresholds.

Uses 20 unseen bilingual test queries (10 Indonesian, 10 English) spanning
major laptop fault categories and verifies threshold trade-offs (0.20, 0.25, 0.35).
"""
from __future__ import annotations

import argparse
import pickle
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))
from text_processing import jaccard_similarity_tokens, tokenize  # noqa: E402

DEFAULT_MODEL = ROOT / "artifacts" / "cbr_laptop.pkl"
DEFAULT_REPORT = ROOT / "dataset" / "processed" / "cbr_evaluation_report.md"
DETAIL_COLUMNS = ["qid", "lang", "query", "hits", "top1_score", "top1_id", "p_at_1", "p_at_3", "mrr"]

CaseRecord = dict[str, Any]
ScoredHit = tuple[float, CaseRecord]

# 20 unseen test queries with expected fault_category substring(s) for relevance
TEST_QUERIES: list[tuple[str, str, str, list[str]]] = [
    # Indonesian queries (10)
    ("Q01", "id", "laptop tidak mau menyala sama sekali", ["Baterai / daya / pengisian", "Software / sistem operasi"]),
    ("Q02", "id", "baterai tidak bisa mengisi daya", ["Baterai / daya / pengisian"]),
    ("Q03", "id", "port charger rusak dan longgar", ["Baterai / daya / pengisian"]),
    ("Q04", "id", "engsel layar patah dan casing retak", ["Layar / engsel / fisik"]),
    ("Q05", "id", "layar berkedip saat laptop digunakan", ["Layar / engsel / fisik"]),
    ("Q06", "id", "layar hitam ketika dinyalakan", ["Layar / engsel / fisik", "Baterai / daya / pengisian"]),
    ("Q07", "id", "keyboard tidak berfungsi beberapa tombol", ["Keyboard / touchpad"]),
    ("Q08", "id", "kipas berisik dan laptop cepat panas", ["Panas / kipas"]),
    ("Q09", "id", "tidak bisa konek wifi setelah update", ["Jaringan / Wi-Fi", "Software / sistem operasi"]),
    ("Q10", "id", "lupa password untuk login windows", ["Akses / kata sandi", "Software / sistem operasi"]),
    # English queries (10)
    ("Q11", "en", "laptop will not power on", ["Baterai / daya / pengisian", "Software / sistem operasi"]),
    ("Q12", "en", "battery swollen and touchpad stuck", ["Baterai / daya / pengisian", "Keyboard / touchpad"]),
    ("Q13", "en", "broken hinge on laptop lid", ["Layar / engsel / fisik"]),
    ("Q14", "en", "flickering display screen issue", ["Layar / engsel / fisik"]),
    ("Q15", "en", "touchpad not working properly", ["Keyboard / touchpad"]),
    ("Q16", "en", "fan overheating and shuts down", ["Panas / kipas"]),
    ("Q17", "en", "wifi not connecting to internet", ["Jaringan / Wi-Fi"]),
    ("Q18", "en", "windows running very slow", ["Software / sistem operasi"]),
    ("Q19", "en", "no audio sound output", ["Audio"]),
    ("Q20", "en", "corrupt operating system will not boot", ["Software / sistem operasi"]),
]


def is_relevant(case: CaseRecord, expected_categories: list[str]) -> bool:
    """Return True if the case belongs to at least one expected fault category."""
    case_cats = str(case.get("fault_category", ""))
    return any(cat in case_cats for cat in expected_categories)


def score_query(
    cases: list[CaseRecord],
    query: str,
    threshold: float,
    top_k: int,
) -> list[ScoredHit]:
    """Return top-k matching cases at or above the Jaccard similarity threshold."""
    q_tokens = tokenize(query)
    scored: list[ScoredHit] = []
    for case in cases:
        c_tokens = set(case.get("symptom_tokens") or tokenize(case.get("symptom", "")))
        sim = jaccard_similarity_tokens(q_tokens, c_tokens)
        if sim >= threshold:
            scored.append((sim, case))
    scored.sort(key=lambda item: (-item[0], str(item[1].get("id", ""))))
    return scored[:top_k]


def compute_query_metrics(
    qid: str,
    lang: str,
    query: str,
    expected_cats: list[str],
    top_hits: list[ScoredHit],
) -> dict[str, Any]:
    """Compute hit, P@1, P@3, and reciprocal rank metrics for a single query."""
    hit = len(top_hits) > 0
    p1 = 1.0 if (top_hits and is_relevant(top_hits[0][1], expected_cats)) else 0.0
    top3 = top_hits[:3]
    p3 = (sum(1 for _, case in top3 if is_relevant(case, expected_cats)) / len(top3)) if top3 else 0.0
    rr = next(
        (1.0 / rank for rank, (_, case) in enumerate(top_hits, start=1) if is_relevant(case, expected_cats)),
        0.0,
    )
    return {
        "qid": qid,
        "lang": lang,
        "query": query,
        "hits": len(top_hits),
        "top1_score": round(top_hits[0][0], 4) if top_hits else 0.0,
        "top1_id": top_hits[0][1].get("id", "") if top_hits else "-",
        "p_at_1": p1,
        "p_at_3": round(p3, 4),
        "mrr": round(rr, 4),
        "hit": int(hit),
    }


def summarize_threshold_results(df: pd.DataFrame, threshold: float) -> dict[str, Any]:
    """Aggregate per-query evaluation rows into threshold-level metrics."""
    has_hits = bool(df["hit"].sum())
    return {
        "threshold": threshold,
        "queries": len(df),
        "hit_rate": round(df["hit"].mean(), 4),
        "precision_at_1": round(df["p_at_1"].mean(), 4),
        "precision_at_3": round(df["p_at_3"].mean(), 4),
        "mrr": round(df["mrr"].mean(), 4),
        "avg_top1_score": round(df.loc[df["hit"] == 1, "top1_score"].mean(), 4) if has_hits else 0.0,
    }


def evaluate_threshold(
    cases: list[CaseRecord],
    threshold: float,
    top_k: int = 5,
) -> tuple[dict[str, Any], pd.DataFrame]:
    """Evaluate all benchmark queries at a given Jaccard similarity threshold."""
    rows = [
        compute_query_metrics(
            qid=qid,
            lang=lang,
            query=query,
            expected_cats=expected_cats,
            top_hits=score_query(cases, query, threshold, top_k),
        )
        for qid, lang, query, expected_cats in TEST_QUERIES
    ]
    df = pd.DataFrame(rows)
    return summarize_threshold_results(df, threshold), df


def load_cases(model_path: Path) -> list[CaseRecord]:
    """Load validated case records from an exported CBR pickle file."""
    if not model_path.is_file():
        raise FileNotFoundError(f"Model tidak ditemukan: {model_path}")
    with model_path.open("rb") as model_file:
        artifact = pickle.load(model_file)
    return artifact["cases"]


def build_evaluation_report(
    case_count: int,
    summary_df: pd.DataFrame,
    detail_df: pd.DataFrame,
) -> str:
    """Format the markdown evaluation report comparing similarity thresholds."""
    lines = [
        "# Laporan Evaluasi Performa CBR + Jaccard Similarity",
        "",
        f"- Jumlah basis kasus tervalidasi: {case_count}",
        f"- Jumlah kueri uji (unseen): {len(TEST_QUERIES)} (10 Bahasa Indonesia, 10 Bahasa Inggris)",
        "",
        "## Perbandingan Ambang Kemiripan",
        "",
        summary_df.to_markdown(index=False),
        "",
        "## Detail Hasil Kueri Uji (Threshold = 0.25)",
        "",
        detail_df[DETAIL_COLUMNS].to_markdown(index=False),
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    """Run threshold evaluation and save the markdown report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT)
    args = parser.parse_args()

    cases = load_cases(args.model)
    thresholds = [0.20, 0.25, 0.35]
    summaries: list[dict[str, Any]] = []
    detail_025: pd.DataFrame | None = None

    for threshold in thresholds:
        summary, detail = evaluate_threshold(cases, threshold)
        summaries.append(summary)
        if threshold == 0.25:
            detail_025 = detail

    if detail_025 is None:
        raise RuntimeError("Detail evaluasi untuk threshold 0.25 tidak tersedia.")

    summary_df = pd.DataFrame(summaries)
    print("=== Ringkasan Evaluasi Ambang Jaccard ===")
    print(summary_df.to_string(index=False))

    print("\n=== Detail Per Kueri (Threshold = 0.25) ===")
    print(detail_025[DETAIL_COLUMNS].to_string(index=False))

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(build_evaluation_report(len(cases), summary_df, detail_025), encoding="utf-8")
    print(f"\nLaporan tersimpan: {args.report}")


if __name__ == "__main__":
    main()
