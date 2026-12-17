# Laporan filter bahasa dataset laptop ORA

- Input: `D:\perkuliahan\project-spk-laptop-recomendation\dataset\processed\laptop_records.csv`
- Total catatan laptop yang diperiksa: 16,955
- Ambang minimum kata: 3
- Ambang minimum huruf alfabet: 15
- Skor bahasa teratas minimum: 0.30
- Selisih skor teratas-kedua minimum: 0.15

## Hasil klasifikasi

| Status | Jumlah |
|---|---:|
| non_english | 4,591 |
| english | 4,460 |
| empty | 4,242 |
| review_short | 2,343 |
| review_uncertain | 1,319 |

## Catatan metodologis

1. Kolom negara tidak dipakai sebagai pengganti deteksi bahasa. Negara hanya dipertahankan sebagai metadata.
2. Status `english` adalah hasil penyaringan otomatis berbasis Lingua dan ambang terkalibrasi, lalu diaudit lewat sampel acak.
3. Teks pendek atau ambigu masuk ke `laptop_records_language_review.csv`, bukan dipaksa menjadi Inggris/non-Inggris.
4. Periksa `language_review_sample.csv` dan `language_english_audit_sample.csv` secara manual. Isi kolom `manual_language_check` dengan English / Non-English / Mixed / Unclear.
5. Jika pemeriksaan manual menemukan kesalahan, sesuaikan ambang atau buat daftar koreksi manual yang terdokumentasi.
6. Lingua mendeteksi bahasa dominan suatu deskripsi; teks campuran tetap perlu ditinjau.

## File keluaran

- `laptop_records_language_audited.csv`: semua catatan laptop dengan hasil deteksi bahasa.
- `laptop_records_english.csv`: hanya catatan berstatus `english`.
- `laptop_records_non_english.csv`: catatan yang terdeteksi non-Inggris.
- `laptop_records_language_review.csv`: teks pendek/ambigu untuk tinjauan manusia.
- `language_review_sample.csv`: sampel acak dari catatan yang perlu ditinjau.
- `language_english_audit_sample.csv`: sampel acak dari catatan yang diterima sebagai bahasa Inggris untuk pemeriksaan false positive.
