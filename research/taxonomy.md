# Taksonomi ruang lingkup dan kategori kerusakan

## Tujuan

Pengelompokan membantu mengecualikan catatan yang bukan laptop dan membatasi pencarian kasus berdasarkan jenis masalah. Kategori yang dihasilkan oleh `src/taxonomy.py` adalah **saran berbasis kata kunci**. Teks bebas dapat menyebut gejala, tindakan, atau hasil sekaligus; karena itu, saran kategori belum dianggap label final.

## `device_scope`

- `laptop`: tidak ditemukan petunjuk eksplisit bahwa catatan membahas perangkat lain. Ini tetap perlu ditinjau jika deskripsi meragukan.
- `non_laptop`: catatan atau anotasi menyebut perangkat lain secara eksplisit.
- `unclear`: teks tampaknya mencampur beberapa perangkat atau ruang lingkupnya tidak dapat ditentukan.

Notebook dan web app memakai hanya kasus `laptop` untuk basis CBR.

## `fault_category`

Satu kasus dapat memiliki lebih dari satu kategori. Jika lebih dari satu cocok, nilainya dipisahkan dengan titik koma.

- `Daya / baterai / pengisian`
- `Layar / engsel / tampilan`
- `Keyboard / touchpad / input`
- `Panas / kipas / pendinginan`
- `Penyimpanan / memori`
- `Boot / performa`
- `Jaringan / konektivitas`
- `Audio / kamera`
- `Perangkat lunak / sistem operasi`
- `Akun / data / pemulihan`
- `Kerusakan fisik / cairan`
- `Lainnya / perlu ditinjau`
- `Tidak dapat ditentukan` — belum ada gejala terstruktur.
- `Di luar ruang lingkup` — perangkat bukan laptop.

## `grouping_status`

- `saran_otomatis_perlu_validasi`: saran kategori cocok dengan kata kunci gejala, tetapi belum dikonfirmasi manusia.
- `perlu_tinjau_kategori`: teks berisi gejala tetapi tidak cocok dengan kategori yang tersedia.
- `perlu_tinjau_anotasi`: teks atau label gejalanya sendiri masih ambigu.
- `perlu_tinjau_scope`: ruang lingkup perangkat perlu dicek.
- `tidak_ada_gejala_terstruktur`: baris hanya memiliki tindakan atau tidak memiliki gejala yang dapat dikelompokkan.
- `saran_otomatis_dari_teks_campuran_perlu_validasi`: kategori awal pada salinan dataset penuh; dihitung dari `problem` mentah yang mungkin mencampur gejala dan tindakan.

## Cara memakai hasil

1. Tinjau `device_scope` dan `fault_category`, terutama baris `non_laptop`, `unclear`, `Lainnya / perlu ditinjau`, dan `Tidak dapat ditentukan`.
2. Jika label diperiksa dan diubah secara manual, ganti `grouping_status` menjadi `manual_reviewed` agar perubahan jelas.
3. Jangan memakai `detected_topic` otomatis sebagai kategori kerusakan yang pasti. Kolom itu tetap disimpan untuk dibandingkan dengan label kategori.
4. `dataset/processed/laptop_records_grouped.csv` adalah salinan eksplorasi untuk seluruh data laptop. Barisnya tidak digunakan langsung sebagai kasus rekomendasi karena `problem` mentah belum dipisahkan menjadi gejala dan tindakan.
