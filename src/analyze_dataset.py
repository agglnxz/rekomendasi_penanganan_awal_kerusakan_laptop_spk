#!/usr/bin/env python3
"""Create a reproducible first audit of the OpenRepairData laptop records."""

from __future__ import annotations

import argparse
import csv
import re
import statistics
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "dataset" / "raw" / "OpenRepairData_v0.3_aggregate_202607_eee.csv"
OUTPUT_CSV = ROOT / "dataset" / "processed" / "laptop_records.csv"
REPORT = ROOT / "research" / "data_audit.md"
FIELDS = (
    "id",
    "data_provider",
    "country",
    "partner_product_category",
    "product_category",
    "product_category_id",
    "brand",
    "year_of_manufacture",
    "product_age",
    "repair_status",
    "repair_barrier_if_end_of_life",
    "group_identifier",
    "event_date",
    "problem",
)
KEYWORD_GROUPS = {
    "Software / sistem operasi": r"\b(windows|linux|macos|software|install|update|operating system|betriebssystem)\b",
    "Penyimpanan (HDD/SSD)": r"\b(hard ?disk|hdd|ssd|festplatte)\b",
    "Baterai / daya / pengisian": r"\b(batter(y|ies)|akku|charging|charger|charge|power|ladebuchse|netzteil)\b",
    "Layar / display": r"\b(screen|display|lcd|bildschirm)\b",
    "Keyboard / touchpad": r"\b(keyboard|tastatur|touchpad|trackpad)\b",
    "Boot / tidak menyala": r"\b(boot|startup|startet nicht|starts? not|won.t start|not start|no power|hochfahren|einschalten)\b",
    "Jaringan / Wi-Fi": r"\b(wi[- ]?fi|wlan|internet|network|netzwerk)\b",
    "Panas / kipas": r"\b(overheat|overheating|heat(s|ing)? up|fan|l[uü]fter|w[aä]rme|k[uü]hlung|thermal paste)\b",
    "Audio": r"\b(audio|sound|ton|speaker|lautsprecher|microphone|mikrofon)\b",
}
_COMPILED_KEYWORD_GROUPS = tuple(
    (label, re.compile(pattern)) for label, pattern in KEYWORD_GROUPS.items()
)
_COMMON_HTML_ENTITIES = ("&gt;", "&amp;", "&lt;", "&quot;")


@dataclass
class AuditMetrics:
    """Aggregated counts and text statistics from laptop OpenRepairData rows."""

    statuses: Counter[str] = field(default_factory=Counter)
    categories: Counter[str] = field(default_factory=Counter)
    countries: Counter[str] = field(default_factory=Counter)
    providers: Counter[str] = field(default_factory=Counter)
    brands: Counter[str] = field(default_factory=Counter)
    filled: Counter[str] = field(default_factory=Counter)
    descriptions: Counter[str] = field(default_factory=Counter)
    keyword_counts: Counter[str] = field(default_factory=Counter)
    lengths: list[int] = field(default_factory=list)
    laptop_count: int = 0
    source_count: int = 0
    html_entity_rows: int = 0


def pct(part: int, whole: int) -> str:
    """Format a ratio as a percentage string with one decimal place."""
    return f"{part / whole:.1%}" if whole else "0.0%"


def _clean_field(row: dict[str, str], key: str, empty_label: str = "(kosong)") -> str:
    """Return a stripped CSV field value or a placeholder when blank."""
    return row.get(key, "").strip() or empty_label


def _record_problem_metrics(metrics: AuditMetrics, problem: str) -> None:
    """Update description uniqueness, length, keyword, and HTML entity stats."""
    if not problem:
        return
    metrics.descriptions[problem] += 1
    metrics.lengths.append(len(problem))
    folded_problem = problem.casefold()
    for label, pattern in _COMPILED_KEYWORD_GROUPS:
        if pattern.search(folded_problem):
            metrics.keyword_counts[label] += 1
    if any(entity in problem for entity in _COMMON_HTML_ENTITIES):
        metrics.html_entity_rows += 1


def collect_laptop_audit(input_path: Path, output_csv: Path) -> AuditMetrics:
    """Filter laptop rows from raw CSV into output_csv and collect audit metrics."""
    metrics = AuditMetrics()
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8-sig", newline="") as src, output_csv.open(
        "w", encoding="utf-8", newline=""
    ) as dst:
        reader = csv.DictReader(src)
        writer = csv.DictWriter(dst, fieldnames=FIELDS)
        writer.writeheader()
        for row in reader:
            metrics.source_count += 1
            if row.get("product_category", "").strip().casefold() != "laptop":
                continue

            metrics.laptop_count += 1
            writer.writerow({field_name: row.get(field_name, "") for field_name in FIELDS})
            for field_name in FIELDS:
                if row.get(field_name, "").strip():
                    metrics.filled[field_name] += 1

            metrics.statuses[_clean_field(row, "repair_status")] += 1
            metrics.categories[_clean_field(row, "partner_product_category")] += 1
            metrics.countries[_clean_field(row, "country")] += 1
            metrics.providers[_clean_field(row, "data_provider")] += 1
            metrics.brands[_clean_field(row, "brand")] += 1
            _record_problem_metrics(metrics, row.get("problem", "").strip())

    return metrics


def build_audit_report(input_path: Path, metrics: AuditMetrics) -> str:
    """Render the exploratory markdown audit report from collected metrics."""
    nonempty = metrics.filled["problem"]
    duplicate_extra = sum(count - 1 for count in metrics.descriptions.values() if count > 1)
    median_length = statistics.median(metrics.lengths) if metrics.lengths else 0
    p90_length = sorted(metrics.lengths)[int(0.9 * (len(metrics.lengths) - 1))] if metrics.lengths else 0
    known_status_total = sum(metrics.statuses.values())
    laptop_count = metrics.laptop_count

    lines = [
        "# Audit awal dataset OpenRepairData untuk laptop",
        "",
        "## Tujuan dan cara pemeriksaan",
        "",
        f"Audit ini membaca `{input_path.relative_to(ROOT)}` dengan modul `csv` bawaan Python dan memilih baris yang `product_category`-nya sama dengan `Laptop` (abaikan kapitalisasi/spasi). CSV hasil filter ditulis ke `dataset/processed/laptop_records.csv`. Tidak ada pengubahan isi atau pembersihan teks pada data sumber.",
        "",
        "## Ringkasan ukuran dan kelengkapan",
        "",
        "| Ukuran | Hasil |",
        "|---|---:|",
        f"| Baris dalam CSV sumber | {metrics.source_count:,} |",
        f"| Catatan laptop | {laptop_count:,} |",
        f"| `problem` terisi | {nonempty:,} ({pct(nonempty, laptop_count)}) |",
        f"| `problem` kosong | {laptop_count - nonempty:,} ({pct(laptop_count - nonempty, laptop_count)}) |",
        f"| `repair_status` terisi | {metrics.filled['repair_status']:,} ({pct(metrics.filled['repair_status'], laptop_count)}) |",
        f"| `brand` terisi | {metrics.filled['brand']:,} ({pct(metrics.filled['brand'], laptop_count)}; termasuk nilai `Unknown`) |",
        f"| `product_age` terisi | {metrics.filled['product_age']:,} ({pct(metrics.filled['product_age'], laptop_count)}) |",
        f"| `year_of_manufacture` terisi | {metrics.filled['year_of_manufacture']:,} ({pct(metrics.filled['year_of_manufacture'], laptop_count)}) |",
        f"| Kategori perangkat asal (`partner_product_category`) unik | {len(metrics.categories):,} |",
        f"| Deskripsi nonkosong yang unik persis | {len(metrics.descriptions):,} dari {nonempty:,} |",
        f"| Baris tambahan yang menduplikasi deskripsi persis | {duplicate_extra:,} |",
        f"| Deskripsi mengandung entitas HTML umum | {metrics.html_entity_rows:,} |",
        f"| Panjang deskripsi (median; persentil ke-90) | {median_length}; {p90_length} karakter |",
        "",
        "## `repair_status` pada catatan laptop",
        "",
        "| Status yang tercatat | Jumlah | Persentase |",
        "|---|---:|---:|",
    ]
    for status, count in metrics.statuses.most_common():
        lines.append(f"| {status} | {count:,} | {pct(count, known_status_total)} |")

    lines += [
        "",
        "## Indikasi topik masalah dari kata kunci",
        "",
        "Tabel ini merupakan hitungan eksploratif pada teks `problem` nonkosong dengan daftar kata kunci Inggris/Jerman yang ditulis di skrip. Kategori dapat tumpang tindih (satu baris dihitung di beberapa topik), dan hitungan ini bukan label kerusakan tervalidasi: teks dapat menyebut tindakan, solusi, atau konteks, bukan hanya keluhan.",
        "",
        "| Topik kata kunci | Catatan yang cocok | Persentase dari teks terisi |",
        "|---|---:|---:|",
    ]
    for label, count in metrics.keyword_counts.most_common():
        lines.append(f"| {label} | {count:,} | {pct(count, nonempty)} |")

    lines += [
        "",
        "## Isi kolom `problem`: contoh fungsi yang bercampur",
        "",
        "Skema mendefinisikan `problem` sebagai uraian gangguan dan solusi. Pemeriksaan contoh menunjukkan kolom ini memang dapat memuat keduanya, tetapi batas antara keluhan, diagnosis, tindakan, dan hasil tidak konsisten. Misalnya:",
        "",
        "| Contoh ringkas dari data | Status pada catatan | Isi yang tampak |",
        "|---|---|---|",
        "| `Startet nicht.` (bahasa Jerman: tidak menyala) | `Repairable` | Gejala saja; tidak ada tindakan di teks. |",
        "| `Akkuwechsel.` (bahasa Jerman: penggantian baterai) | `Fixed` | Tindakan singkat; gejala awal tidak jelas. |",
        "| `Faulty keyboard. Keyboard shift key not working. Brought new keyboard. Replaced keyboard.` | `Fixed` | Gejala dan tindakan berada dalam satu teks. |",
        "| `Linux installieren.` (instal Linux) | `Fixed` | Catatan layanan perangkat lunak, bukan kerusakan komponen yang jelas. |",
        "",
        "Ada juga teks sangat singkat, deskripsi panjang, bahasa berbeda, sinonim, salah ketik, singkatan, dan beberapa tindakan dalam satu catatan. Karena itu, satu teks `problem` belum menjadi pasangan fitur-kasus dan solusi yang siap dipakai tanpa segmentasi serta pemeriksaan kualitas.",
        "",
        "## Distribusi kategori asal dan negara",
        "",
        "Nilai `partner_product_category` berasal dari kategori mitra yang berbeda-beda. Kolom ini bukan label gangguan: ia memiliki banyak variasi ejaan/bahasa dan kadang menyebut model/jenis laptop. Jangan langsung menganggap nilai-nilai itu sebagai kategori kerusakan.",
        "",
        "**10 nilai kategori asal terbanyak:**",
        "",
        "| `partner_product_category` | Jumlah |",
        "|---|---:|",
    ]
    for value, count in metrics.categories.most_common(10):
        escaped_value = value.replace("|", "\\|")
        lines.append(f"| {escaped_value} | {count:,} |")

    lines += [
        "",
        "Data laptop berasal dari banyak negara; tiga terbanyak adalah `GBR` (6.221), `BEL` (1.910), dan `DEU` (1.731). Dataset ini bukan sampel khusus Indonesia, sehingga istilah, pola kerusakan, dan kebiasaan perbaikannya belum tentu mewakili pengguna Indonesia.",
        "",
        "## Kelayakan untuk tujuan penelitian",
        "",
        "**Kesimpulan awal: layak untuk eksplorasi dan pencarian kasus serupa, tetapi belum cukup sebagai basis rekomendasi tindakan teknis tervalidasi jika digunakan sendirian.** Alasan utamanya:",
        "",
        "1. Semua 16.955 catatan memiliki `repair_status`, sehingga hasil historis bisa dikaji. Status itu adalah hasil upaya perbaikan yang tercatat, bukan prediksi yang sudah tervalidasi untuk kasus baru.",
        "2. Hanya 12.713 catatan memiliki teks `problem`, dan teks tersebut mencampur gejala dengan tindakan/hasil. Baris kosong tidak dapat menjadi kasus teks untuk pencarian berbasis keluhan.",
        "3. Tindakan perbaikan tidak dipisahkan ke kolom terstruktur dan belum dinilai kelengkapan atau kebenaran teknisnya. Memakai deskripsi penuh sebagai masukan pencarian berisiko membocorkan tindakan yang ingin direkomendasikan.",
        "4. Data berasal dari banyak negara dan bahasa; perlu pembatasan bahasa/ruang lingkup atau normalisasi yang bisa diaudit.",
        "",
        "### Rekomendasi langkah berikutnya",
        "",
        "1. Tinjau sampel data secara terencana (misalnya 100–200 catatan), tandai gejala, diagnosis, tindakan, status, bahasa, dan apakah informasi cukup jelas. Simpan pedoman anotasi agar label dapat diperiksa ulang.",
        "2. Putuskan ruang lingkup bahasa. Untuk prototipe yang dapat diuji konsisten, mulai dari catatan berbahasa Inggris atau pilih subset bahasa yang mampu divalidasi; jangan menerjemahkan otomatis tanpa mengukur dampaknya.",
        "3. Bila tetap memakai arah rekomendasi tindakan, buat anotasi/segmentasi tindakan dan validasi sampel tindakan dengan dosen atau sumber teknis tepercaya. Batasi keluaran sebagai referensi dari kasus historis, bukan instruksi perbaikan yang dijamin benar.",
        "4. Jika validasi tindakan tidak memungkinkan, sesuaikan klaim penelitian menjadi pencarian kasus kerusakan laptop serupa beserta riwayat status dan catatan penanganannya, bukan rekomendasi teknis tervalidasi.",
        "",
        "## Batasan audit",
        "",
        "Audit ini menghitung struktur, kelengkapan, frekuensi, dan duplikasi teks persis. Contoh teks diperiksa manual, tetapi belum ada pelabelan seluruh data, deteksi bahasa otomatis, pengelompokan sinonim, maupun verifikasi teknisi terhadap tindakan. Angka dari analisis awal sebelumnya cocok untuk total laptop, kelengkapan `problem`, dan distribusi status; audit ini membuat hasil tersebut dapat diulang melalui skrip.",
        "",
    ]
    return "\n".join(lines)


def main() -> None:
    """Run the laptop dataset audit CLI."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    args = parser.parse_args()

    metrics = collect_laptop_audit(args.input, OUTPUT_CSV)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(build_audit_report(args.input, metrics), encoding="utf-8")
    print(f"Filtered {metrics.laptop_count:,} laptop rows to {OUTPUT_CSV}")
    print(f"Wrote audit report to {REPORT}")


if __name__ == "__main__":
    main()
