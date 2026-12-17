"""Shared text cleaning/tokenization for English-source laptop CBR.

The module keeps polarity-bearing phrases (for example, ``not_power``) as
single tokens so that a positive symptom such as ``power`` does not receive a
large Jaccard overlap with its negated counterpart. It is deterministic and
rule-based; it does not translate arbitrary text or diagnose a device.
"""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Mapping

# Stopwords are removed only when they add little descriptive value. Negations
# are intentionally not listed here.
STOPWORDS = {
    # English function words
    "a", "an", "the", "and", "or", "but", "if", "then", "than", "as",
    "is", "are", "was", "were", "be", "been", "being", "am", "it", "its",
    "this", "that", "these", "those", "i", "we", "you", "he", "she", "they",
    "my", "our", "your", "their", "me", "us", "them", "to", "of", "in",
    "at", "by", "for", "from", "with", "into", "onto", "on", "about", "after",
    "before", "during", "over", "under", "up", "down", "very", "too", "quite",
    "please", "just", "also", "there", "here", "when", "while", "where", "what",
    "which", "who", "how", "why", "can", "could", "would", "should", "will",
    "shall", "may", "might", "must", "do", "does", "did", "doing", "have",
    "has", "had", "having",
    # Device terms add little value in an exclusively laptop dataset.
    "laptop", "laptops", "computer", "computers", "pc", "device", "devices",
    # Common Indonesian function words for limited bilingual queries.
    "saya", "aku", "kamu", "dia", "kami", "kita", "mereka", "yang", "dan",
    "atau", "pada", "dengan", "untuk", "dari", "di", "ke", "ini", "itu",
    "ada", "sangat", "terlalu", "bagaimana", "kenapa", "karena", "sudah",
    "komputer", "perangkat", "saat", "ketika", "tidak_ada_konteks", "bisa", "mau",
}

NEGATION_WORDS = {"not", "no", "never", "without", "neither", "nor"}

CONTRACTIONS = {
    "won't": "will not", "can't": "can not", "cannot": "can not",
    "shan't": "shall not", "ain't": "is not", "don't": "do not",
    "doesn't": "does not", "didn't": "did not", "isn't": "is not",
    "aren't": "are not", "wasn't": "was not", "weren't": "were not",
    "hasn't": "has not", "haven't": "have not", "hadn't": "had not",
    "wouldn't": "would not", "shouldn't": "should not", "couldn't": "could not",
    "mustn't": "must not", "it's": "it is", "that's": "that is",
    "there's": "there is",
}

# Phrase replacements use composite tokens for common negated symptoms. This
# prevents Jaccard from treating "not powering on" as highly similar to
# "powering on" merely because both contain the token "power".
PHRASE_SYNONYMS = {
    # English: power / startup
    "will not turn on": "not_power",
    "does not turn on": "not_power",
    "not turning on": "not_power",
    "not switch on": "not_power",
    "not switching on": "not_power",
    "will not power on": "not_power",
    "does not power on": "not_power",
    "not powering on": "not_power",
    "not start": "not_power",
    "not starting": "not_power",
    "will not start": "not_power",
    "does not start": "not_power",
    "not booting": "not_boot",
    "will not boot": "not_boot",
    "does not boot": "not_boot",
    # English: charging / battery
    "not charging": "not_charge",
    "will not charge": "not_charge",
    "does not charge": "not_charge",
    "not hold charge": "not_hold_charge",
    "not holding charge": "not_hold_charge",
    "will not hold a charge": "not_hold_charge",
    "does not hold a charge": "not_hold_charge",
    # English: component function
    "not working": "not_working",
    "does not work": "not_working",
    "do not work": "not_working",
    "no power": "no_power",
    "no display": "no_screen",
    "no screen": "no_screen",
    "no sound": "no_sound",
    "not detected": "not_detected",
    "not recognized": "not_recognized",
    # Device / storage synonyms
    "hard disk": "hdd",
    "hard drive": "hdd",
    "solid state drive": "ssd",
    "solid-state drive": "ssd",
    "screen flickering": "screen flicker",
    "screen flickers": "screen flicker",
    "blue screen of death": "bsod",
    # Limited Indonesian query phrases mapped to English concepts
    "tidak bisa menyala": "not_power",
    "tidak mau menyala": "not_power",
    "tidak dapat menyala": "not_power",
    "tidak menyala": "not_power",
    "tidak bisa hidup": "not_power",
    "tidak mau hidup": "not_power",
    "tidak bisa boot": "not_boot",
    "tidak dapat boot": "not_boot",
    "tidak mau boot": "not_boot",
    "tidak mengisi daya": "not_charge",
    "tidak bisa mengisi daya": "not_charge",
    "tidak dapat mengisi daya": "not_charge",
    "tidak bisa dicas": "not_charge",
    "tidak mau dicas": "not_charge",
    "baterai cepat habis": "battery drains quickly",
    "mengisi daya": "charge",
    "mengisi baterai": "charge",
    "terlalu panas": "overheat",
    "panas berlebihan": "overheat",
    "cepat panas": "overheat",
    "layar berkedip": "screen flicker",
    "layar blank": "blank screen",
    "layar hitam": "black screen",
    "layar gelap": "black screen",
    "layar biru": "blue screen bsod",
    "layar tidak tampil": "no_screen",
    "layar sentuh": "touchscreen",
    "kipas berisik": "noisy fan",
    "suara kipas berisik": "noisy fan",
    "tidak berfungsi": "not_working",
    "tidak bisa berfungsi": "not_working",
    "tidak ada suara": "no_sound",
    "suara tidak ada": "no_sound",
    "tidak keluar suara": "no_sound",
    "suara tidak keluar": "no_sound",
    "kata sandi": "password",
    "lupa kata sandi": "forgot password",
    "lupa password": "forgot password",
    "tidak bisa konek wifi": "not connect wifi",
    "tidak terhubung ke wifi": "not connect wifi",
    "tidak bisa terhubung wifi": "not connect wifi",
    "tidak ada internet": "no internet",
    "mati sendiri": "shuts down",
    "mati mendadak": "randomly shuts down",
    "port pengisian daya": "charging port",
    "port charger": "charging port",
    "lubang charger": "charging port",
    "ssd rusak": "ssd",
    "hardisk rusak": "hard drive",
    "hard disk rusak": "hard drive",
    "sistem operasi": "operating system",
}

TOKEN_SYNONYMS = {
    # English variants
    "overheating": "overheat", "overheated": "overheat", "overheats": "overheat",
    "hot": "overheat", "sluggish": "slow", "slowness": "slow",
    "display": "screen", "lcd": "screen", "trackpad": "touchpad",
    "harddisk": "hdd", "harddrive": "hdd", "batteries": "battery",
    "fans": "fan", "flickering": "flicker", "flickers": "flicker",
    "powers": "power", "powered": "power", "powering": "power",
    "turns": "power", "starts": "boot", "starting": "boot", "started": "boot",
    "charging": "charge", "recharging": "charge", "charges": "charge",
    "holds": "hold", "works": "work", "worked": "work", "working": "work",
    "quickly": "fast", "rapidly": "fast",
    # Limited single-word Indonesian query terms
    "panas": "overheat", "baterai": "battery", "batre": "battery",
    "layar": "screen", "kipas": "fan", "berisik": "noisy",
    "lemot": "slow", "lambat": "slow", "menyala": "power",
    "mati": "not_power", "tidak": "not", "bukan": "not", "tanpa": "without",
    "pengisian": "charge", "daya": "power", "ngecas": "charge", "dicas": "charge",
    "rusak": "damaged", "patah": "broken", "pecah": "broken", "retak": "cracked",
    "bermasalah": "issue", "berkedip": "flicker", "engsel": "hinge",
    "tombol": "keys", "macet": "stuck", "menggelembung": "swollen", "kembung": "swollen",
    "kotor": "dirty", "debu": "dust", "suara": "audio", "lupa": "forgot",
    "sandi": "password", "terkunci": "locked", "hardisk": "hdd",
    "konek": "connect", "terhubung": "connect", "jaringan": "internet",
    "lemah": "flat", "habis": "flat", "lepas": "loose", "longgar": "loose",
}

def _compile_replacement_patterns(
    mapping: Mapping[str, str],
) -> tuple[tuple[re.Pattern[str], str], ...]:
    """Compile whole-word case-insensitive patterns ordered longest-first."""
    return tuple(
        (re.compile(rf"\b{re.escape(source)}\b", flags=re.IGNORECASE), target)
        for source, target in sorted(mapping.items(), key=lambda item: len(item[0]), reverse=True)
    )


def _apply_patterns(
    text: str,
    patterns: tuple[tuple[re.Pattern[str], str], ...],
) -> str:
    """Apply compiled pattern replacements sequentially."""
    for pattern, replacement in patterns:
        text = pattern.sub(replacement, text)
    return text


_PHRASE_PATTERNS = _compile_replacement_patterns(PHRASE_SYNONYMS)
_CONTRACTION_PATTERNS = _compile_replacement_patterns(CONTRACTIONS)
_HTML_LINE_PATTERN = re.compile(r"_x000d_|[\r\n\t]+", flags=re.IGNORECASE)
_SPACE_PATTERN = re.compile(r"\s+")
# Retain underscores so a polarity marker such as "not_power" stays one token.
_TOKEN_PATTERN = re.compile(r"[^\W_]+(?:_[^\W_]+)*", flags=re.UNICODE)


def clean_source_text(value: object) -> str:
    """Decode HTML entities and normalize Unicode/whitespace without translation."""
    text = html.unescape("" if value is None else str(value))
    text = text.replace("’", "'").replace("‘", "'")
    text = _HTML_LINE_PATTERN.sub(" ", text)
    text = unicodedata.normalize("NFKC", text)
    return _SPACE_PATTERN.sub(" ", text).strip()


def normalize_for_tokens(value: object) -> str:
    """Apply documented contractions and phrase aliases before token extraction."""
    text = clean_source_text(value).casefold()
    text = _apply_patterns(text, _CONTRACTION_PATTERNS)
    return _apply_patterns(text, _PHRASE_PATTERNS)


def tokenize(value: object) -> set[str]:
    """Return a set of canonical tokens; polarity markers remain indivisible."""
    normalized = normalize_for_tokens(value)
    return {
        TOKEN_SYNONYMS.get(token, token)
        for token in _TOKEN_PATTERN.findall(normalized)
        if token not in STOPWORDS
    }


def jaccard_similarity_tokens(left_tokens: set[str], right_tokens: set[str]) -> float:
    """Compute Jaccard similarity from two token sets."""
    union = left_tokens | right_tokens
    return len(left_tokens & right_tokens) / len(union) if union else 0.0


def jaccard_similarity(left: object, right: object) -> float:
    """Compute Jaccard similarity between two texts with the shared tokenizer."""
    return jaccard_similarity_tokens(tokenize(left), tokenize(right))


def _validate_word_lists() -> None:
    """Fail early if an accidental stopword edit removes a negation word."""
    if NEGATION_WORDS & STOPWORDS:
        raise RuntimeError("Negation words must not be removed as stopwords.")


_validate_word_lists()