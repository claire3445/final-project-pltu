# Arsitektur dan alur data

```mermaid
flowchart LR
  API[CAM API EPA] -->|"extract: pagination, retry, timeout"| RAW[("raw Parquet<br/>facility/bulan")]
  RAW -->|validate| VAL{Kontrak data}
  VAL -->|gagal| Q[("karantina + alasan")]
  VAL -->|lolos| STG[("staging Parquet")]
  STG --> TRF["tahap operasi, heat rate, substitusi"]
  TRF -->|transform_load| DWH[("DuckDB star schema")]
  DWH -->|analyze| ML[regresi per unit]
  ML --> OUT["fact_anomaly, grafik,<br/>metrics.json, anomalies.csv"]
  AF["Airflow @monthly<br/>(Docker Compose)"] -. menjalankan 4 task .-> RAW
  AF -. on_failure_callback .-> AL["log + webhook Discord"]
  Q -. notifikasi .-> AL
```

## Star schema

```mermaid
erDiagram
  dim_unit ||--o{ fact_unit_hour : unit_key
  dim_unit ||--o{ fact_anomaly : unit_key
  fact_unit_hour }o--|| dim_date : date_key
  fact_anomaly }o--|| dim_date : date_key
```

Grain `fact_unit_hour`: satu baris per unit per tanggal per jam.
Pendukung: `run_log` (log muat), view `mart_unit_daily` dan `watermark`.

## Lineage

API -> `data/raw/facility_id=X/BULAN.parquet` (kolom `extracted_at`)
-> `data/staging/BULAN.parquet` (baris ditolak: `data/quarantine/BULAN.parquet`)
-> `fact_unit_hour` -> `fact_anomaly`.

`run_id` = run terakhir yang menulis. Sebelum memodelkan, `analyze` memuat ulang semua bulan
dengan kapasitas P99 yang sama. Jumlah baris raw, lolos, dan karantina per bulan ada di `run_log`.
