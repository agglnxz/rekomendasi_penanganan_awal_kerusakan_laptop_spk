# Pembaruan filter bahasa Inggris dan preprocessing CBR laptop

Paket ini menyiapkan penyaringan bahasa Inggris dan preprocessing yang sama untuk notebook serta aplikasi Streamlit. File sumber ORA tidak ditimpa.

## 1. Letakkan file pada proyek

Salin isi folder ini ke struktur proyek yang sama:

```text
proyek-cbr-laptop/
├── dataset/
│   ├── raw/
│   │   └── OpenRepairData_v0.3_aggregate_202607_eee.csv
│   └── processed/
├── src/
│   ├── analyze_dataset.py
│   ├── taxonomy.py
│   ├── text_processing.py
│   ├── filter_english_laptops.py
│   ├── extract_annotation_sample.py
│   ├── extract_annotation_batch.py
│   └── apply_taxonomy.py
├── notebooks/
│   └── analisis_cbr_laptop_english.ipynb
├── artifacts/
├── main.py
└── requirements.txt
```

Paket ini menyertakan `analyze_dataset.py` dan `taxonomy.py` yang sudah ada di proyek agar fungsi impor tetap tersedia.

## 2. Instal dependensi

Aktifkan virtual environment proyek, lalu jalankan:

```bash
pip install -r requirements.txt
```

Paket tambahan yang dipakai untuk deteksi bahasa adalah `lingua-language-detector`. Dokumentasi Lingua menjelaskan deteksi satu bahasa, confidence values, dan peringatan bahwa teks pendek/multibahasa lebih sulit dideteksi. Notebook tidak menggunakan mode akurasi rendah.

## 3. Buat data laptop dan audit

Jalankan dari root proyek:

```bash
python src/analyze_dataset.py
```

Perintah ini menghasilkan `dataset/processed/laptop_records.csv` dan `research/data_audit.md`.

## 4. Saring teks berbahasa Inggris

```bash
python src/filter_english_laptops.py
```

Skrip memeriksa bahasa pada isi `problem`, bukan menganggap `country = GBR` sebagai bukti bahasa Inggris. Catatan pendek/ambigu disisihkan untuk review. Skrip menghasilkan:

- `laptop_records_language_audited.csv`: semua catatan laptop beserta hasil deteksi.
- `laptop_records_english.csv`: kandidat yang lolos filter Inggris.
- `laptop_records_non_english.csv`: kandidat non-Inggris.
- `laptop_records_language_review.csv`: teks pendek/ambigu.
- `language_review_sample.csv`: sampel acak dari teks yang perlu direview.
- `language_english_audit_sample.csv`: sampel acak dari teks yang diterima sebagai Inggris untuk memeriksa false positive.
- `language_filter_report.md`: ringkasan jumlah hasil filter.

Ambang awal pada skrip adalah minimal 3 kata, 15 huruf alfabet, confidence teratas 0.80, dan margin 0.20. Nilai confidence Lingua merupakan skor relatif, bukan probabilitas akurasi yang dijamin. Periksa sampel secara manual dan dokumentasikan hasilnya sebelum menetapkan korpus final. Jangan melaporkan angka English-only sebelum skrip dijalankan.

## 5. Buat sampel anotasi baru

Setelah memeriksa hasil filter dan menyetujui korpus Inggris:

```bash
python src/extract_annotation_sample.py
```

Skrip menghasilkan `sample_annotation_english.csv` berisi 200 sampel dari korpus English-only. Sampel anotasi lama yang dibuat dari korpus multibahasa jangan digabungkan ke dalam penelitian English-only.

Isi kolom:

- `extracted_symptom`
- `extracted_action`
- `text_type`
- `action_status`
- `case_review_status`
- `notes`

Untuk konsistensi Jaccard, simpan `extracted_symptom` dan `extracted_action` dalam bahasa Inggris. Ikuti `research/annotation_guideline_english.md`.

## 6. Tambahkan kategori otomatis, lalu tinjau

```bash
python src/apply_taxonomy.py --annotations-only
```

Perintah ini menambahkan saran `device_scope`, `fault_category`, dan `grouping_status` pada file anotasi. Saran kategori berbasis kata kunci bukan label final. Periksa setiap kategori dan ubah `grouping_status` menjadi `manual_reviewed` setelah validasi manusia.

Untuk setiap kasus yang akan menjadi contoh rekomendasi tindakan historis, pastikan:

- `text_type = both`
- `action_status = completed`
- `case_review_status = approved`
- `device_scope = laptop`
- `grouping_status = manual_reviewed`

Kasus planned/recommended/uncertain tidak dimasukkan sebagai tindakan yang sudah dilakukan.

## 7. Jalankan notebook English-only

Buka:

```bash
jupyter notebook notebooks/analisis_cbr_laptop_english.ipynb
```

Jalankan semua cell berurutan. Notebook memakai `src/text_processing.py` yang sama dengan aplikasi sehingga preprocessing tidak berbeda antara tahap riset dan antarmuka.

## 8. Jalankan aplikasi

Setelah notebook berhasil mengekspor `artifacts/cbr_laptop.pkl`:

```bash
streamlit run main.py
```

Aplikasi menerima input Inggris dan beberapa istilah Bahasa Indonesia umum yang dipetakan melalui kamus sinonim terbatas. Kamus itu bukan penerjemah umum.

## Perbaikan preprocessing utama

1. Kata negasi (`not`, `no`, `never`, `without`, `tidak`, `bukan`) tidak dihapus sebagai stopwords.
2. Kata/ungkapan umum seperti `overheating` dan `overheated` dinormalisasi ke istilah kanonis.
3. Beberapa query Bahasa Indonesia umum dipetakan ke istilah Inggris, misalnya `tidak menyala` -> `not power` dan `layar` -> `screen`.
4. Fungsi `tokenize()` dan Jaccard dipusatkan di `src/text_processing.py`; notebook dan aplikasi mengimpor fungsi yang sama.
5. Tidak ada stemming otomatis atau terjemahan bebas. Penambahan sinonim harus dapat dijelaskan dan diperiksa.

## Batasan

- Bahasa yang terdeteksi adalah bahasa dominan dalam teks. Deskripsi campuran bahasa perlu ditinjau.
- Teks pendek/ambigu tidak dimasukkan otomatis ke korpus Inggris.
- Filter bahasa perlu divalidasi dengan sampel manual.
- Kategori otomatis perlu validasi.
- Tindakan historis dari ORA bukan instruksi perbaikan yang dijamin benar untuk perangkat baru.
- Ambang similarity 25% (`0.25`) dipakai pada konfigurasi aktif berdasarkan evaluasi awal, dan tetap perlu diuji pada query uji yang lebih luas.

## Uji preprocessing

Dari root proyek, jalankan:

```bash
python -m unittest discover -s tests -v
```

Tes memastikan gejala negatif umum seperti `not_power` tidak diperlakukan sama dengan gejala positif `power`, memeriksa beberapa normalisasi sinonim, dan memastikan entitas HTML dibersihkan.
