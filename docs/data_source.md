# Kartu sumber data

| Hal | Isi |
|---|---|
| Sumber | EPA Clean Air Markets Program Data (CAMPD), *hourly apportioned emissions* |
| Cara ambil | CAM API, endpoint `https://api.epa.gov/easey/emissions-mgmt/emissions/apportioned/hourly` |
| Tautan | <https://campd.epa.gov> dan <https://www.epa.gov/power-sector/cam-api-portal> |
| Pemilik / penerbit | United States Environmental Protection Agency (U.S. EPA) |
| Lisensi | Domain publik (default data EPA), 17 U.S.C. § 105. Lihat <https://edg.epa.gov/epa_data_license.html> |
| Tanggal akses data | 13 Desember 2026 |
| Versi / periode | Data 1 Januari - 31 Desember 2025, sesuai kondisi pada tanggal akses |
| Unit observasi | Satu unit pembangkit pada satu jam |
| Volume terolah | 43.800 baris (5 unit x 8.760 jam) |

## Unit yang dipakai

| unit_key | Pembangkit | facility_id | unit_id | Negara bagian | Bahan bakar | Jenis boiler | Cerobong terkait |
|---|---|---|---|---|---|---|---|
| 130-3 | Cross | 130 | 3 | South Carolina | Coal | Tangentially-fired | - |
| 130-4 | Cross | 130 | 4 | South Carolina | Coal | Tangentially-fired | - |
| 703-1BLR | Bowen | 703 | 1BLR | Georgia | Coal | Tangentially-fired | MS1BYP, MS1FGD |
| 703-3BLR | Bowen | 703 | 3BLR | Georgia | Coal | Tangentially-fired | MS3BYP, MS3FGD |
| 703-4BLR | Bowen | 703 | 4BLR | Georgia | Coal | Tangentially-fired | MS4BYP, MS4FGD |

## Syarat pakai

- Kecuali dinyatakan lain, data EPA berada di domain publik dan tidak tunduk pada hak cipta domestik Amerika Serikat.
- EPA tidak memberikan jaminan atas keakuratan atau kegunaan data, dan tidak bertanggung jawab atas penggunaan yang keliru.
- Pengguna diminta membaca metadata untuk memahami batasan dan tujuan penggunaan data.
- Akses API memerlukan API key gratis dari <https://api.data.gov/signup/>. Key disimpan di `.env` dan tidak masuk repository.

## Sitasi

United States Environmental Protection Agency. "Power Sector Emissions Data." Washington, DC: Office of Atmospheric Protection, Clean Air Markets Division. <https://campd.epa.gov> (diakses 13 Desember 2026).

## Keterbatasan

- Data merupakan proxy dari Amerika Serikat: mutu batu bara, iklim, dan regulasi berbeda dengan Indonesia.
- Sebagian nilai adalah data substitusi (kolom `is_substitute`), yaitu pengganti saat alat ukur tidak memberikan data valid. Nilai substitusi cenderung konservatif sehingga dapat lebih tinggi daripada kondisi sebenarnya.
- Data dilaporkan per kuartal dan dapat direvisi, sehingga pipeline ini bersifat historis, bukan real-time.
- Tidak ada label kerusakan, sehingga anomali adalah indikasi untuk diperiksa, bukan vonis.
- Kapasitas unit diperkirakan dari persentil ke-99 beban, bukan data nameplate.
- Tiap unit Bowen dipantau melalui dua cerobong miliknya sendiri (bypass dan FGD). Nilai level unit merupakan hasil penggabungan atau alokasi oleh CAMPD dari lokasi pemantauan tersebut.
- Penanda cara perolehan heat input berbeda (Cross: *Measured*/*Substitute*; Bowen: *Calculated*), sehingga heat rate kedua pembangkit tidak dibandingkan secara langsung.

## Sampel data dan skema

- `data/sample/sample_130_2025-01.parquet`: sampel data mentah Cross, Januari 2025.
- `data/sample/unit_batu_bara_2025.csv`: daftar unit batu bara yang dipakai untuk pemilihan unit.
- Skema tabel analitik: `docs/data_dictionary.md`.
