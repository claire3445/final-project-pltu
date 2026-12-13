# Arsitektur dan alur data

```mermaid
flowchart LR
  API[CAM API EPA] -->|pagination, retry, timeout| RAW[(raw Parquet<br/>facility/bulan)]
  RAW --> VAL{Kontrak data}
  VAL -->|gagal| Q[(karantina + alasan)]
  VAL -->|lolos| STG[(staging Parquet)]
  STG --> TRF[tahap operasi, heat rate, substitusi]
  TRF --> DWH[(DuckDB star schema)]
  DWH --> ML[regresi per unit]
  ML --> OUT[fact_anomaly, grafik, metrics.json]
  AF[Airflow] -. menjadwalkan .-> RAW
  AF -. on_failure_callback .-> AL[log + webhook]
```

## Star schema

```mermaid
erDiagram
  dim_unit ||--o{ fact_unit_hour : unit_key
  dim_date ||--o{ fact_unit_hour : date_key
```

Grain `fact_unit_hour`: satu baris per unit per tanggal per jam.

## Lineage

API -> `data/raw/facility_id=X/BULAN.parquet` (kolom `extracted_at`) -> `data/staging/BULAN.parquet`
-> `fact_unit_hour` (`month`, `run_id` = run terakhir yang menulis) -> `fact_anomaly`.
Jumlah baris raw, lolos, dan karantina per bulan ada di tabel `run_log`.
