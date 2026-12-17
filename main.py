"""Simple Streamlit interface for the laptop CBR case retrieval prototype."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import streamlit as st

from src.cbr_core import (
    ALL_CATEGORIES_LABEL,
    DEFAULT_FAULT_CATEGORY,
    EXPECTED_PREPROCESSING_VERSION,
    GENERIC_QUERY_TOKENS,
    CaseRecord,
    ScoredCase,
    SearchResult,
    extract_category_options,
    get_case_tokens,
    get_query_validation_warning,
    is_case_eligible,
    load_model_artifact,
    parse_case_categories,
    search_similar_cases,
)
from src.text_processing import tokenize

APP_DIR = Path(__file__).resolve().parent
MODEL_PATH = APP_DIR / "artifacts" / "cbr_laptop.pkl"
MIN_SIMILARITY = 0.25


@dataclass(frozen=True)
class SearchInputs:
    """User selections collected from the Streamlit search form."""

    selected_category: str
    query: str
    top_k: int
    submitted: bool


@st.cache_resource
def load_model(model_path: str, modified_at: float) -> dict[str, Any]:
    """Load and cache the CBR artifact keyed by path and file modification timestamp."""
    _ = modified_at
    return load_model_artifact(model_path)


def render_header() -> None:
    """Configure the Streamlit page and render the title and disclaimer."""
    st.set_page_config(
        page_title="Pencarian Kasus Laptop",
        page_icon="💻",
        layout="centered",
    )
    st.title("Pencarian Kasus Kerusakan Laptop")
    st.caption(
        "Prototype CBR + Jaccard · basis kasus berbahasa Inggris · input Inggris dan istilah Indonesia terbatas"
    )
    st.info(
        "Hasil menampilkan tindakan historis dari kasus yang mirip sebagai referensi, "
        "bukan diagnosis atau jaminan tindakan yang tepat untuk perangkatmu."
    )


def load_model_with_ui_feedback(model_path: Path) -> dict[str, Any] | None:
    """Load the CBR model for the UI, displaying a Streamlit message on failure."""
    if not model_path.is_file():
        st.warning(
            "File model belum tersedia. Anotasi sampel terlebih dahulu, lalu jalankan "
            "sel ekspor `.pkl` di `notebooks/analisis_cbr_laptop_english.ipynb`."
        )
        return None
    try:
        return load_model(str(model_path), model_path.stat().st_mtime)
    except Exception as error:
        st.error(f"Model gagal dimuat: {error}")
        return None


def render_model_metadata(case_count: int, similarity_threshold: float) -> None:
    """Display summary captions about the loaded case base and threshold."""
    st.caption(f"Basis kasus tersedia: {case_count} kasus beranotasi")
    st.caption(f"Ambang kemiripan minimum: {similarity_threshold:.0%}")
    st.caption("Kategori adalah saran pengelompokan otomatis dan perlu ditinjau.")


def render_search_inputs(category_options: list[str]) -> SearchInputs:
    """Render search controls and return the user inputs and submit state."""
    selected_category = st.selectbox(
        "Kelompok masalah (opsional)",
        [ALL_CATEGORIES_LABEL, *category_options],
    )
    query = st.text_area(
        "Tuliskan gejala laptop",
        placeholder="Contoh: baterai tidak bisa mengisi daya",
        height=120,
    )
    top_k = st.slider("Jumlah kasus serupa", min_value=1, max_value=10, value=5)
    submitted = st.button("Cari kasus serupa", type="primary", use_container_width=True)
    return SearchInputs(
        selected_category=selected_category,
        query=query,
        top_k=top_k,
        submitted=submitted,
    )


def render_case_card(rank: int, score: float, case: CaseRecord) -> None:
    """Render a single matched case card."""
    with st.container(border=True):
        st.markdown(f"**Kasus {rank} · Kemiripan {score:.1%}**")
        if case.get("id"):
            st.caption(f"ID kasus: {case['id']}")
        st.caption(f"Kelompok: {case.get('fault_category', 'Tidak ditentukan')}")
        st.markdown("**Gejala pada kasus:**")
        st.write(case.get("symptom", ""))
        st.markdown("**Tindakan yang tercatat:**")
        st.write(case.get("action", ""))
        st.caption(f"Status tindakan: {case.get('action_status', 'belum dicatat')}")


def render_search_results(search_result: SearchResult, similarity_threshold: float) -> None:
    """Render matched case cards or an informative message when nothing meets threshold."""
    if not search_result.matches:
        st.info(
            f"Tidak ada kasus yang mencapai ambang kemiripan {similarity_threshold:.0%}. "
            f"Skor tertinggi {search_result.best_score:.1%}; hasil berkemiripan rendah tidak ditampilkan sebagai saran."
        )
        return

    st.subheader("Kasus serupa")
    for rank, (score, case) in enumerate(search_result.matches, start=1):
        render_case_card(rank, score, case)


def handle_search(
    cases: list[CaseRecord],
    query: str,
    selected_category: str,
    similarity_threshold: float,
    top_k: int,
) -> None:
    """Validate the user query, execute CBR search, and render the results."""
    query_tokens = tokenize(query)
    warning = get_query_validation_warning(query_tokens)
    if warning is not None:
        st.warning(warning)
        return

    search_result = search_similar_cases(
        cases=cases,
        query_tokens=query_tokens,
        selected_category=selected_category,
        similarity_threshold=similarity_threshold,
        top_k=top_k,
    )
    render_search_results(search_result, similarity_threshold)


def render_footer() -> None:
    """Render the safety notice footer."""
    st.divider()
    st.caption(
        "Untuk tindakan yang melibatkan baterai, listrik, atau pembongkaran komponen, "
        "minta bantuan orang dewasa atau teknisi."
    )


def main() -> None:
    """Entry point for the Streamlit laptop CBR prototype."""
    render_header()

    model = load_model_with_ui_feedback(MODEL_PATH)
    if model is None:
        st.stop()

    cases: list[CaseRecord] = model["cases"]
    similarity_threshold = float(model.get("min_similarity", MIN_SIMILARITY))
    render_model_metadata(len(cases), similarity_threshold)

    category_options = extract_category_options(cases)
    inputs = render_search_inputs(category_options)
    if inputs.submitted:
        handle_search(
            cases=cases,
            query=inputs.query,
            selected_category=inputs.selected_category,
            similarity_threshold=similarity_threshold,
            top_k=inputs.top_k,
        )

    render_footer()


if __name__ == "__main__":
    main()
