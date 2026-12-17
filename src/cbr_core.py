"""Shared Case-Based Reasoning (CBR) retrieval and validation helpers."""

from __future__ import annotations

import pickle
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    from src.text_processing import jaccard_similarity_tokens, tokenize
except ImportError:
    from text_processing import jaccard_similarity_tokens, tokenize

EXPECTED_PREPROCESSING_VERSION = "english_bilingual_query_v1"
ALL_CATEGORIES_LABEL = "Semua kelompok"
DEFAULT_FAULT_CATEGORY = "Lainnya / perlu ditinjau"
GENERIC_QUERY_TOKENS = frozenset(
    {"slow", "performance", "problem", "fault", "faulty", "error", "not", "rusak"}
)

CaseRecord = dict[str, Any]
ScoredCase = tuple[float, CaseRecord]


@dataclass(frozen=True)
class SearchResult:
    """Container for ranked CBR matches and the highest score among eligible cases."""

    matches: list[ScoredCase]
    best_score: float


def load_model_artifact(model_path: str | Path) -> dict[str, Any]:
    """Load and validate the exported CBR pickle artifact."""
    with Path(model_path).open("rb") as model_file:
        artifact = pickle.load(model_file)
    if not isinstance(artifact, dict) or not isinstance(artifact.get("cases"), list):
        raise ValueError("Format file model tidak sesuai. Ekspor ulang dari notebook.")
    if artifact.get("preprocessing_version") != EXPECTED_PREPROCESSING_VERSION:
        raise ValueError(
            "Model dibuat dengan preprocessing lama. Jalankan notebook English-only dan ekspor ulang cbr_laptop.pkl."
        )
    return artifact


def parse_case_categories(case: CaseRecord, fallback_category: str = "") -> set[str]:
    """Extract non-empty fault categories from a semicolon-delimited case record."""
    raw_categories = str(case.get("fault_category", fallback_category))
    return {
        category.strip()
        for category in raw_categories.split(";")
        if category.strip()
    }


def extract_category_options(cases: list[CaseRecord]) -> list[str]:
    """Return sorted unique fault categories across the case base."""
    return sorted(
        {
            category
            for case in cases
            for category in parse_case_categories(case, fallback_category=DEFAULT_FAULT_CATEGORY)
        }
    )


def get_query_validation_warning(query_tokens: set[str]) -> str | None:
    """Return a warning message if query tokens are empty or too generic, else None."""
    if not query_tokens:
        return "Masukkan deskripsi gejala terlebih dahulu."
    if query_tokens.issubset(GENERIC_QUERY_TOKENS):
        return (
            "Gejalanya masih terlalu umum untuk mencari kasus. Tambahkan detail yang terlihat, "
            "misalnya apakah laptop tidak mengisi daya, kipas berisik, atau layar berkedip."
        )
    return None


def is_case_eligible(case: CaseRecord, selected_category: str) -> bool:
    """Return True if the case is in laptop scope and matches the selected category."""
    if case.get("device_scope", "laptop") != "laptop":
        return False
    if selected_category == ALL_CATEGORIES_LABEL:
        return True
    return selected_category in parse_case_categories(case)


def get_case_tokens(case: CaseRecord) -> set[str]:
    """Return stored symptom tokens for a case, tokenizing raw symptom text if absent."""
    return set(case.get("symptom_tokens") or tokenize(case.get("symptom", "")))


def search_similar_cases(
    cases: list[CaseRecord],
    query_tokens: set[str],
    selected_category: str,
    similarity_threshold: float,
    top_k: int,
) -> SearchResult:
    """Score eligible cases with Jaccard similarity and return top matches above threshold."""
    scored_cases: list[ScoredCase] = [
        (jaccard_similarity_tokens(query_tokens, get_case_tokens(case)), case)
        for case in cases
        if is_case_eligible(case, selected_category)
    ]
    best_score = max((score for score, _ in scored_cases), default=0.0)
    matches = [
        (score, case)
        for score, case in scored_cases
        if score >= similarity_threshold
    ]
    matches.sort(key=lambda item: (-item[0], str(item[1].get("id", ""))))
    return SearchResult(matches=matches[:top_k], best_score=best_score)
