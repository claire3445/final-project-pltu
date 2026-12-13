# Kamus data: fact_unit_hour

| Kolom | Tipe | Arti / satuan |
|---|---|---|
| unit_key | VARCHAR | facility_id-unit_id |
| date_key | INTEGER | YYYYMMDD |
| op_hour | INTEGER | jam 0-23 waktu lokal pembangkit |
| hour_ts | TIMESTAMP | tanggal + jam |
| month | VARCHAR | partisi muat, YYYY-MM |
| op_time | DOUBLE | bagian jam saat unit beroperasi, 0-1 |
| gross_load | DOUBLE | beban kotor, MW |
| heat_input | DOUBLE | panas dari bahan bakar, mmBtu |
| co2_mass | DOUBLE | short ton (1 short ton = 0,907 ton) |
| load_frac | DOUBLE | gross_load / P99 beban unit |
| heat_rate | DOUBLE | mmBtu/MWh, hanya untuk jam NORMAL |
| operating_stage | VARCHAR | OFFLINE, TRANSISI, NORMAL |
| is_substitute | BOOLEAN | heat input atau CO2 merupakan data substitusi |
| run_id | VARCHAR | run Airflow terakhir yang menulis baris |
| loaded_at | TIMESTAMP | waktu muat |

## Aturan kontrak (src/pltu/quality.py)

Kolom wajib ada; kunci tidak kosong; jam 0-23; op_time 0-1; beban, heat input, CO2 tidak negatif;
heat rate jam penuh >= 3,412 mmBtu/MWh; tidak ada duplikat unit-tanggal-jam.
