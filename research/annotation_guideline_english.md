# Panduan anotasi English-only untuk basis kasus CBR laptop

## Tujuan

Memisahkan isi kolom `problem` menjadi gejala/keluhan dan tindakan yang benar-benar tercatat. Teks asli tidak boleh diubah. Anotasi dipakai untuk membangun korpus kasus, bukan dianggap diagnosis teknis otomatis.

## Aturan umum

1. Baca teks sumber `problem` dan pertahankan makna aslinya.
2. Karena korpus sumber dibatasi ke teks dominan berbahasa Inggris, isi `extracted_symptom` dan `extracted_action` dalam bahasa Inggris. Jika anotator perlu menambahkan penjelasan Bahasa Indonesia, masukkan ke `notes`, bukan mengganti teks gejala/tindakan kanonis.
3. Jangan menyimpulkan tindakan yang tidak disebutkan di teks sumber.
4. Bedakan tindakan yang sudah dilakukan dari rencana atau rekomendasi.
5. Jika kalimat ambigu atau mencampur dua perangkat, beri label `unclear` dan jelaskan di `notes`.
6. Jangan menganggap `repair_status = Fixed` sebagai bukti bahwa tindakan tertentu yang disebutkan pada teks adalah penyebab keberhasilan. Status ini adalah status hasil perbaikan dari catatan ORA.

## Kolom anotasi

- `extracted_symptom`: keluhan/gejala yang disebutkan secara eksplisit.
- `extracted_action`: tindakan yang disebutkan secara eksplisit.
- `text_type`: `symptom_only`, `action_only`, `both`, atau `unclear`.
- `notes`: catatan ketidakpastian, hasil tindakan, konteks, atau alasan pengecualian.
- `action_status`:
  - `completed`: teks dengan jelas menyatakan tindakan sudah dilakukan.
  - `planned`: tindakan baru direncanakan/dipesan/diperlukan.
  - `recommended`: tindakan hanya disarankan.
  - `uncertain`: status tindakan tidak dapat dipastikan.
- `case_review_status`:
  - `approved`: anotasi gejala-tindakan dan relevansinya sudah ditinjau dan dapat dipakai sebagai kasus historis.
  - `rejected`: hubungan gejala-tindakan tidak jelas, tidak relevan, atau salah perangkat.
  - `pending`: belum ditinjau.

## Persyaratan masuk basis kasus rekomendasi

Untuk baseline rekomendasi tindakan, notebook hanya menggunakan kasus yang memenuhi SEMUA syarat:

- `text_type = both`
- `action_status = completed`
- `case_review_status = approved`
- `device_scope = laptop`
- `grouping_status = manual_reviewed`
- `extracted_symptom` dan `extracted_action` tidak kosong

Kasus `planned`, `recommended`, `uncertain`, atau `pending` tidak dimasukkan ke basis kasus tindakan historis.

## Kategori perangkat/kerusakan

`device_scope`, `fault_category`, dan `grouping_status` ditambahkan oleh `apply_taxonomy.py` sebagai SARAN awal berbasis kata kunci. Periksa kategori tersebut secara manual. Setelah diperiksa dan benar, ubah `grouping_status` menjadi `manual_reviewed`. Jangan menganggap saran otomatis sebagai label final.

## Bahasa

Korpus ditapis menggunakan deteksi bahasa otomatis Lingua. Teks pendek/ambigu tidak otomatis dianggap Inggris. Periksa file `language_review_sample.csv` dan `language_english_audit_sample.csv`. Hasil detektor bukan jaminan 100%; catat koreksi manual dan gunakan aturan yang sama untuk semua sampel.
