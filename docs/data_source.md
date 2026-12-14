# Kartu sumber data

| Hal | Isi |
|---|---|
| Sumber | EPA Clean Air Markets Program Data (CAMPD), hourly apportioned emissions |
| Link | https://campd.epa.gov dan https://www.epa.gov/power-sector/cam-api-portal |
| Pemilik | U.S. Environmental Protection Agency |
| Lisensi / syarat pakai | Public Domain — U.S. EPA Standard Open Data License (17 U.S.C. § 105)
. Data bebas diakses, diolah, dan dibagikan ulang tanpa pembatasan hak cipta.
Syarat pakai & batasan: (1) Data disediakan as-is tanpa jaminan (no warranty) atas akurasi di sistem lain dan EPA dibebaskan dari tanggung jawab atas kesalahan penggunaan data;
(2) Pengguna wajib memperhatikan metadata untuk memahami batasan dataset; (3) Akses API mewajibkan registrasi API key gratis di portal CAM API; (4) Data bersifat non-PII (identitas Designated Representative disamarkan) dan tidak mencakup data harga transaksi pasar karbon milik pihak ketiga; (5) Disarankan mencantumkan sitasi resmi EPA CAMPD. Tautan resmi: EPA Standard Open Data License & CAMPD FAQs
. |
| Tanggal akses | 13 Desember 2026 |
| Versi / periode | 1 Januari - 31 Desember 2025, diambil pada tanggal akses |
| Unit observasi | satu unit pembangkit pada satu jam |
| Unit yang dipakai | ISI: nama facility, unit_id, negara bagian |

## Keterbatasan

- Proxy dari Amerika Serikat: mutu batu bara, iklim, dan regulasi berbeda dengan Indonesia.
- Sebagian nilai adalah data substitusi (lihat kolom is_substitute).
- Dilaporkan per kuartal dan dapat direvisi, jadi pipeline ini historis, bukan real-time.
- Tidak ada label kerusakan sehingga anomali adalah indikasi untuk diperiksa, bukan vonis.
- Kapasitas diperkirakan dari P99 beban, bukan data nameplate.
- Untuk unit dengan konfigurasi cerobong gabungan (common stack), nilai emisi per unit pada CAMPD merupakan hasil alokasi proporsional (apportionment) oleh EPA, bukan hasil pengukuran langsung yang terisolasi per boiler.
