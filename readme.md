# Sistem Pendukung Keputusan Rekomendasi Tindakan Perbaikan Laptop (CBR + Jaccard)

Proyek ini membangun prototipe *Case-Based Reasoning* (CBR) berbasis kemiripan Jaccard dari dataset OpenRepairData untuk mencari kasus historis kerusakan laptop yang mirip beserta tindakan yang tercatat.

## Alur utama dengan Jupyter Notebook

Aktifkan virtual environment, pasang dependensi, lalu buka notebook dari PowerShell di root proyek:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
jupyter notebook notebooks/analisis_cbr_laptop_english.ipynb
```

Jalankan sel notebook secara berurutan dari atas. Notebook membaca kandidat berbahasa Inggris dari `dataset/processed/laptop_records_english.csv`, membersihkan serta menormalisasi teks menggunakan `src/text_processing.py`, menulis hasil pembersihan ke `dataset/processed/laptop_english_cleaned.csv`, membangun basis kasus tervalidasi dari `dataset/processed/sample_annotation_english.csv` (serta `annotation_batch_002_english.csv` jika tersedia), lalu mengekspor model ke `artifacts/cbr_laptop.pkl`.

Untuk masuk ke basis kasus rekomendasi, sebuah baris anotasi harus memenuhi seluruh kriteria berikut:

- `text_type = both`
- `action_status = completed`
- `case_review_status = approved`
- `device_scope = laptop`
- `grouping_status = manual_reviewed`
- `extracted_symptom` dan `extracted_action` tidak kosong

Pencarian memakai tokenisasi terpusat di `src/text_processing.py` (menjaga polaritas negasi seperti `not_power` serta normalisasi istilah Inggris dan istilah Indonesia terbatas) dengan ambang kemiripan Jaccard 25% (`MIN_SIMILARITY = 0.25`, selaras dengan `min_similarity = 0.25` di `artifacts/cbr_laptop.pkl`). Kasus di bawah ambang tidak ditampilkan sebagai saran.

## Menjalankan web prototype lokal

Setelah `artifacts/cbr_laptop.pkl` tersedia, jalankan aplikasi Streamlit:

```powershell
streamlit run main.py
```

Aplikasi akan membuka halaman lokal di browser untuk memilih kelompok masalah (opsional), memasukkan keluhan gejala laptop (Inggris atau istilah Indonesia terbatas), dan melihat kasus historis yang paling mirip. Hasil yang ditampilkan adalah referensi tindakan historis dari OpenRepairData, bukan diagnosis otomatis atau jaminan perbaikan.

## Reproduksi pipeline data dari awal

1. **Audit & filter catatan laptop** (membutuhkan `dataset/raw/OpenRepairData_v0.3_aggregate_202607_eee.csv`):

   ```powershell
   python src/analyze_dataset.py
   ```

   Menghasilkan `dataset/processed/laptop_records.csv` dan ringkasan audit di [data_audit.md](research/data_audit.md).

2. **Penyaringan bahasa Inggris**:

   ```powershell
   python src/filter_english_laptops.py
   ```

   Memeriksa bahasa dominan kolom `problem` menggunakan `lingua-language-detector` (tidak memakai `country` sebagai label bahasa) dan menghasilkan `laptop_records_english.csv`, `laptop_records_non_english.csv`, berkas review teks pendek/ambigu, sampel audit manual, serta laporan [language_filter_report.md](dataset/processed/language_filter_report.md).

3. **Pembuatan sampel anotasi**:

   ```powershell
   python src/extract_annotation_sample.py
   ```

   Menghasilkan 200 sampel berstrata topik (`EN-SMP-001` sampai `EN-SMP-200`, `random_state=42`, deduplikasi teks identik) ke `dataset/processed/sample_annotation_english.csv`. Pengisian kolom mengikuti [panduan anotasi English-only](research/annotation_guideline_english.md).

   Jika ingin menambah batch ke-2 (default 800 baris, `EN-SMP-201` dst.) ke `dataset/processed/annotation_batch_002_english.csv`:

   ```powershell
   python src/extract_annotation_batch.py
   ```

4. **Pengelompokan ruang lingkup & kategori kerusakan**:

   ```powershell
   python src/apply_taxonomy.py --annotations-only
   ```

   Menambahkan saran `device_scope`, `fault_category`, dan `grouping_status` berbasis kata kunci dari `src/taxonomy.py` pada kolom yang masih kosong. Definisi kategori ada di [taxonomy.md](research/taxonomy.md). Tinjau label saran tersebut secara manual lalu ubah `grouping_status` menjadi `manual_reviewed`. (Tanpa `--annotations-only`, skrip juga membuat salinan eksplorasi `dataset/processed/laptop_records_english_grouped.csv`).

## Evaluasi & pengujian

- **Evaluasi retrieval CBR + Jaccard** (20 kueri uji *unseen*: 10 Indonesia, 10 Inggris pada ambang `0.20`, `0.25`, dan `0.35`):

  ```powershell
  python src/evaluate_cbr.py
  ```

  Menghasilkan laporan metrik ke [cbr_evaluation_report.md](dataset/processed/cbr_evaluation_report.md).

- **Unit test preprocessing teks**:

  ```powershell
  python -m unittest discover -s tests -v
  ```

Panduan rinci langkah demi langkah tersedia juga di [PETUNJUK.md](PETUNJUK.md).
