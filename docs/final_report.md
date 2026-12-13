# Laporan Akhir

## 1. Masalah dan pertanyaan analitik
1. Unit mana yang paling boros dibanding kebiasaannya sendiri?
2. Berapa panas dan CO2 tambahan pada jam anomali?
3. Seberapa besar pengaruh pemisahan tahap operasi terhadap jumlah anomali?

## 2. Data
Ringkas dari data_source.md.

## 3. Arsitektur dan desain
Diagram dari architecture.md, alasan memilih batch bulanan, DuckDB, dan regresi sederhana.

## 4. Kualitas data
| Bulan | Baris raw | Lolos | Karantina | Alasan |
|---|---|---|---|---|

## 5. Hasil
| Unit | Jam normal | MAE model | MAE baseline | Jam anomali | Panas ekstra (mmBtu) | CO2 ekstra |
|---|---|---|---|---|---|---|

Sisipkan grafik heat rate per unit.

## 6. Dampak cleaning
Bandingkan simple_flags_all_hours dengan simple_flags_normal_hours dan
share_of_all_flags_that_are_transition.

## 7. Keandalan
Bukti test, CI, run Airflow, alert, dan pemulihan (docs/evidence/).

## 8. Keterbatasan

## 9. Rekomendasi

## 10. Pembagian tugas
