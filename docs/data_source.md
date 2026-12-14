# Kartu sumber data

| Hal | Isi |
|---|---|
| Sumber | EPA Clean Air Markets Program Data (CAMPD), hourly apportioned emissions |
| Link | https://campd.epa.gov dan https://www.epa.gov/power-sector/cam-api-portal |
| Pemilik | U.S. Environmental Protection Agency |
| Lisensi / syarat pakai | ISI setelah membaca halaman resminya, sertakan link |
| Tanggal akses | 13 Desember 2026 |
| Versi / periode | 1 Januari - 31 Desember 2025, diambil pada tanggal akses |
| Unit observasi | satu unit pembangkit pada satu jam |
| Unit yang dipakai | ISI: nama facility, unit_id, negara bagian |

## Keterbatasan

- Proxy dari Amerika Serikat: mutu batu bara, iklim, dan regulasi berbeda dengan Indonesia.
- Sebagian nilai adalah data substitusi (lihat kolom is_substitute).
- Dilaporkan per kuartal dan dapat direvisi, jadi pipeline ini historis, bukan real-time.
- Tidak ada label kerusakan, sehingga anomali adalah indikasi untuk diperiksa, bukan vonis.
- Kapasitas diperkirakan dari P99 beban, bukan data nameplate.
