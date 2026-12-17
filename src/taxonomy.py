"""Controlled, reviewable labels for device scope and laptop fault groups."""

from __future__ import annotations

import re


FAULT_CATEGORY_PATTERNS = {
    "Daya / baterai / pengisian": r"\b(baterai|battery|batteries|akku|accu|pengisian|mengisi daya|charging|charger|adaptor daya|adapter|catu daya|power|ladebuchse|netzteil)\b",
    "Layar / engsel / tampilan": r"\b(layar|screen|display|lcd|monitor|engsel|hinge|bildschirm|charni[eè]re|flicker|berkedip|garis pada layar|tampilan)\b",
    "Keyboard / touchpad / input": r"\b(keyboard|tastatur|toetsenbord|papan ketik|tombol|touchpad|trackpad|mouse|kursor|input)\b",
    "Panas / kipas / pendinginan": r"\b(panas|overheat|overheating|terlalu panas|kipas|fan|l[uü]fter|pendinginan|pasta termal|thermal|surchauffe)\b",
    "Penyimpanan / memori": r"\b(hard ?disk|hdd|ssd|penyimpanan|storage|ram|memori|memory|ruang penyimpanan|kapasitas)\b",
    "Boot / performa": r"\b(boot|menyala|dinyalakan|tidak menyala|tidak dapat boot|memulai|start|startup|lambat|lemot|slow|sluggish|macet|hang|performa|berhenti merespons)\b",
    "Jaringan / konektivitas": r"\b(wi.?fi|wlan|internet|jaringan|network|bluetooth|koneksi|konektor|port usb|kabel daya|printer)\b",
    "Audio / kamera": r"\b(audio|suara|sound|speaker|mikrofon|microphone|headphone|kamera|camera|webcam)\b",
    "Perangkat lunak / sistem operasi": r"\b(windows|linux|macos|chromeos|sistem operasi|perangkat lunak|software|aplikasi|program|pembaruan|update|malware|virus|browser|outlook|error|pesan kesalahan)\b",
    "Akun / data / pemulihan": r"\b(kata sandi|password|akun|data|berkas|file|foto|pencadangan|backup|pemulihan|recover|bitlocker)\b",
    "Kerusakan fisik / cairan": r"\b(retak|pecah|terjatuh|jatuh|tumpah|air|cairan|casing|rangka|rusak secara fisik|broken|cracked|liquid)\b",
}

COMPILED_FAULT_PATTERNS = {
    label: re.compile(pattern, flags=re.IGNORECASE)
    for label, pattern in FAULT_CATEGORY_PATTERNS.items()
}
EXPLICIT_NON_LAPTOP = re.compile(
    r"^\s*(samsung galaxy|iphone|ipad|smartphone|personal dvd player|dvd player|oven\b|laminator\b|urn\b)",
    flags=re.IGNORECASE,
)


def classify_device_scope(problem: str, notes: str = "") -> str:
    """Suggest scope from explicit annotation notes or an explicit device lead."""
    note_text = str(notes).casefold()
    problem_text = str(problem)
    if "mencampur laptop" in note_text or "campuran perangkat" in note_text:
        return "unclear"
    if "bukan laptop" in note_text or EXPLICIT_NON_LAPTOP.search(problem_text):
        return "non_laptop"
    return "laptop"


def classify_fault(
    symptom: str,
    text_type: str = "",
    device_scope: str = "laptop",
) -> tuple[str, str]:
    """Return a multi-label fault suggestion and an explicit review status."""
    if device_scope == "non_laptop":
        return "Di luar ruang lingkup", "perlu_tinjau_scope"
    if device_scope == "unclear":
        return "Tidak dapat ditentukan", "perlu_tinjau_scope"
    if text_type == "action_only" or not str(symptom).strip():
        return "Tidak dapat ditentukan", "tidak_ada_gejala_terstruktur"

    labels = [
        label
        for label, pattern in COMPILED_FAULT_PATTERNS.items()
        if pattern.search(str(symptom))
    ]
    if not labels:
        return "Lainnya / perlu ditinjau", "perlu_tinjau_kategori"
    if text_type == "unclear":
        return "; ".join(labels), "perlu_tinjau_anotasi"
    return "; ".join(labels), "saran_otomatis_perlu_validasi"


def suggest_grouping(row: dict[str, str]) -> dict[str, str]:
    scope = classify_device_scope(row.get("problem", ""), row.get("notes", ""))
    category, status = classify_fault(
        row.get("extracted_symptom", ""),
        row.get("text_type", ""),
        scope,
    )
    return {
        "device_scope": scope,
        "fault_category": category,
        "grouping_status": status,
    }
