# Laporan Evaluasi Performa CBR + Jaccard Similarity

- Jumlah basis kasus tervalidasi: 119
- Jumlah kueri uji (unseen): 20 (10 Bahasa Indonesia, 10 Bahasa Inggris)

## Perbandingan Ambang Kemiripan

|   threshold |   queries |   hit_rate |   precision_at_1 |   precision_at_3 |   mrr |   avg_top1_score |
|------------:|----------:|-----------:|-----------------:|-----------------:|------:|-----------------:|
|        0.2  |        20 |       1    |             1    |             1    |  1    |           0.4892 |
|        0.25 |        20 |       0.95 |             0.95 |             0.95 |  0.95 |           0.5044 |
|        0.35 |        20 |       0.75 |             0.75 |             0.75 |  0.75 |           0.55   |

## Detail Hasil Kueri Uji (Threshold = 0.25)

| qid   | lang   | query                                    |   hits |   top1_score | top1_id        |   p_at_1 |   p_at_3 |   mrr |
|:------|:-------|:-----------------------------------------|-------:|-------------:|:---------------|---------:|---------:|------:|
| Q01   | id     | laptop tidak mau menyala sama sekali     |      0 |       0      | -              |        0 |        0 |     0 |
| Q02   | id     | baterai tidak bisa mengisi daya          |      4 |       0.5    | restart_2329   |        1 |        1 |     1 |
| Q03   | id     | port charger rusak dan longgar           |      5 |       0.75   | restart_225450 |        1 |        1 |     1 |
| Q04   | id     | engsel layar patah dan casing retak      |      5 |       0.4    | rcint_96844    |        1 |        1 |     1 |
| Q05   | id     | layar berkedip saat laptop digunakan     |      2 |       0.3333 | restart_15511  |        1 |        1 |     1 |
| Q06   | id     | layar hitam ketika dinyalakan            |      3 |       0.5    | rcint_128892   |        1 |        1 |     1 |
| Q07   | id     | keyboard tidak berfungsi beberapa tombol |      4 |       0.5    | restart_25682  |        1 |        1 |     1 |
| Q08   | id     | kipas berisik dan laptop cepat panas     |      3 |       0.5    | rcint_150878   |        1 |        1 |     1 |
| Q09   | id     | tidak bisa konek wifi setelah update     |      1 |       0.6    | restart_39409  |        1 |        1 |     1 |
| Q10   | id     | lupa password untuk login windows        |      2 |       0.6    | restart_67158  |        1 |        1 |     1 |
| Q11   | en     | laptop will not power on                 |      2 |       0.3333 | restart_191273 |        1 |        1 |     1 |
| Q12   | en     | battery swollen and touchpad stuck       |      2 |       0.6    | restart_203761 |        1 |        1 |     1 |
| Q13   | en     | broken hinge on laptop lid               |      5 |       0.6667 | rcint_96844    |        1 |        1 |     1 |
| Q14   | en     | flickering display screen issue          |      4 |       0.3333 | rcwales_33229  |        1 |        1 |     1 |
| Q15   | en     | touchpad not working properly            |      5 |       0.6667 | restart_39531  |        1 |        1 |     1 |
| Q16   | en     | fan overheating and shuts down           |      3 |       0.5    | restart_66935  |        1 |        1 |     1 |
| Q17   | en     | wifi not connecting to internet          |      2 |       0.4    | restart_39409  |        1 |        1 |     1 |
| Q18   | en     | windows running very slow                |      5 |       0.6667 | restart_105083 |        1 |        1 |     1 |
| Q19   | en     | no audio sound output                    |      1 |       0.3333 | rcint_99547    |        1 |        1 |     1 |
| Q20   | en     | corrupt operating system will not boot   |      5 |       0.4    | rcint_185374   |        1 |        1 |     1 |
