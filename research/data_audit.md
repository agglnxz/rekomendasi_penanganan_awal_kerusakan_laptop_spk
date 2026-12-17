# Audit awal dataset OpenRepairData untuk laptop

## Tujuan dan cara pemeriksaan

Audit ini membaca `dataset\raw\OpenRepairData_v0.3_aggregate_202607_eee.csv` dengan modul `csv` bawaan Python dan memilih baris yang `product_category`-nya sama dengan `Laptop` (abaikan kapitalisasi/spasi). CSV hasil filter ditulis ke `dataset/processed/laptop_records.csv`. Tidak ada pengubahan isi atau pembersihan teks pada data sumber.

## Ringkasan ukuran dan kelengkapan

| Ukuran | Hasil |
|---|---:|
| Baris dalam CSV sumber | 416,282 |
| Catatan laptop | 16,955 |
| `problem` terisi | 12,713 (75.0%) |
| `problem` kosong | 4,242 (25.0%) |
| `repair_status` terisi | 16,955 (100.0%) |
| `brand` terisi | 16,955 (100.0%; termasuk nilai `Unknown`) |
| `product_age` terisi | 5,496 (32.4%) |
| `year_of_manufacture` terisi | 5,497 (32.4%) |
| Kategori perangkat asal (`partner_product_category`) unik | 523 |
| Deskripsi nonkosong yang unik persis | 11,174 dari 12,713 |
| Baris tambahan yang menduplikasi deskripsi persis | 1,539 |
| Deskripsi mengandung entitas HTML umum | 42 |
| Panjang deskripsi (median; persentil ke-90) | 43; 131 karakter |

## `repair_status` pada catatan laptop

| Status yang tercatat | Jumlah | Persentase |
|---|---:|---:|
| Fixed | 9,416 | 55.5% |
| Repairable | 4,287 | 25.3% |
| End of life | 2,593 | 15.3% |
| Unknown | 659 | 3.9% |

## Indikasi topik masalah dari kata kunci

Tabel ini merupakan hitungan eksploratif pada teks `problem` nonkosong dengan daftar kata kunci Inggris/Jerman yang ditulis di skrip. Kategori dapat tumpang tindih (satu baris dihitung di beberapa topik), dan hitungan ini bukan label kerusakan tervalidasi: teks dapat menyebut tindakan, solusi, atau konteks, bukan hanya keluhan.

| Topik kata kunci | Catatan yang cocok | Persentase dari teks terisi |
|---|---:|---:|
| Software / sistem operasi | 2,436 | 19.2% |
| Baterai / daya / pengisian | 1,405 | 11.1% |
| Penyimpanan (HDD/SSD) | 1,069 | 8.4% |
| Layar / display | 870 | 6.8% |
| Boot / tidak menyala | 430 | 3.4% |
| Keyboard / touchpad | 423 | 3.3% |
| Jaringan / Wi-Fi | 300 | 2.4% |
| Panas / kipas | 261 | 2.1% |
| Audio | 117 | 0.9% |

## Isi kolom `problem`: contoh fungsi yang bercampur

Skema mendefinisikan `problem` sebagai uraian gangguan dan solusi. Pemeriksaan contoh menunjukkan kolom ini memang dapat memuat keduanya, tetapi batas antara keluhan, diagnosis, tindakan, dan hasil tidak konsisten. Misalnya:

| Contoh ringkas dari data | Status pada catatan | Isi yang tampak |
|---|---|---|
| `Startet nicht.` (bahasa Jerman: tidak menyala) | `Repairable` | Gejala saja; tidak ada tindakan di teks. |
| `Akkuwechsel.` (bahasa Jerman: penggantian baterai) | `Fixed` | Tindakan singkat; gejala awal tidak jelas. |
| `Faulty keyboard. Keyboard shift key not working. Brought new keyboard. Replaced keyboard.` | `Fixed` | Gejala dan tindakan berada dalam satu teks. |
| `Linux installieren.` (instal Linux) | `Fixed` | Catatan layanan perangkat lunak, bukan kerusakan komponen yang jelas. |

Ada juga teks sangat singkat, deskripsi panjang, bahasa berbeda, sinonim, salah ketik, singkatan, dan beberapa tindakan dalam satu catatan. Karena itu, satu teks `problem` belum menjadi pasangan fitur-kasus dan solusi yang siap dipakai tanpa segmentasi serta pemeriksaan kualitas.

## Distribusi kategori asal dan negara

Nilai `partner_product_category` berasal dari kategori mitra yang berbeda-beda. Kolom ini bukan label gangguan: ia memiliki banyak variasi ejaan/bahasa dan kadang menyebut model/jenis laptop. Jangan langsung menganggap nilai-nilai itu sebagai kategori kerusakan.

**10 nilai kategori asal terbanyak:**

| `partner_product_category` | Jumlah |
|---|---:|
| Laptop medium ~ Laptop | 4,930 |
| Computer equipment / phones ~ Laptop | 2,761 |
| Computer ~ Laptop / Notebook | 1,639 |
| Laptop medium | 947 |
| Computer equipment / phones ~ Computer | 916 |
| Electrical Item ~ Laptop | 614 |
| Laptop medium ~ Ordinateur portable | 565 |
| Laptop medium ~ Ordinateur | 500 |
| Laptop | 422 |
| Laptop large ~ Laptop | 278 |

Data laptop berasal dari banyak negara; tiga terbanyak adalah `GBR` (6.221), `BEL` (1.910), dan `DEU` (1.731). Dataset ini bukan sampel khusus Indonesia, sehingga istilah, pola kerusakan, dan kebiasaan perbaikannya belum tentu mewakili pengguna Indonesia.

## Kelayakan untuk tujuan penelitian

**Kesimpulan awal: layak untuk eksplorasi dan pencarian kasus serupa, tetapi belum cukup sebagai basis rekomendasi tindakan teknis tervalidasi jika digunakan sendirian.** Alasan utamanya:

1. Semua 16.955 catatan memiliki `repair_status`, sehingga hasil historis bisa dikaji. Status itu adalah hasil upaya perbaikan yang tercatat, bukan prediksi yang sudah tervalidasi untuk kasus baru.
2. Hanya 12.713 catatan memiliki teks `problem`, dan teks tersebut mencampur gejala dengan tindakan/hasil. Baris kosong tidak dapat menjadi kasus teks untuk pencarian berbasis keluhan.
3. Tindakan perbaikan tidak dipisahkan ke kolom terstruktur dan belum dinilai kelengkapan atau kebenaran teknisnya. Memakai deskripsi penuh sebagai masukan pencarian berisiko membocorkan tindakan yang ingin direkomendasikan.
4. Data berasal dari banyak negara dan bahasa; perlu pembatasan bahasa/ruang lingkup atau normalisasi yang bisa diaudit.

### Rekomendasi langkah berikutnya

1. Tinjau sampel data secara terencana (misalnya 100–200 catatan), tandai gejala, diagnosis, tindakan, status, bahasa, dan apakah informasi cukup jelas. Simpan pedoman anotasi agar label dapat diperiksa ulang.
2. Putuskan ruang lingkup bahasa. Untuk prototipe yang dapat diuji konsisten, mulai dari catatan berbahasa Inggris atau pilih subset bahasa yang mampu divalidasi; jangan menerjemahkan otomatis tanpa mengukur dampaknya.
3. Bila tetap memakai arah rekomendasi tindakan, buat anotasi/segmentasi tindakan dan validasi sampel tindakan dengan dosen atau sumber teknis tepercaya. Batasi keluaran sebagai referensi dari kasus historis, bukan instruksi perbaikan yang dijamin benar.
4. Jika validasi tindakan tidak memungkinkan, sesuaikan klaim penelitian menjadi pencarian kasus kerusakan laptop serupa beserta riwayat status dan catatan penanganannya, bukan rekomendasi teknis tervalidasi.

## Batasan audit

Audit ini menghitung struktur, kelengkapan, frekuensi, dan duplikasi teks persis. Contoh teks diperiksa manual, tetapi belum ada pelabelan seluruh data, deteksi bahasa otomatis, pengelompokan sinonim, maupun verifikasi teknisi terhadap tindakan. Angka dari analisis awal sebelumnya cocok untuk total laptop, kelengkapan `problem`, dan distribusi status; audit ini membuat hasil tersebut dapat diulang melalui skrip.
