# Pipeline Anomali Heat Rate Unit PLTU (data EPA CAMPD 2025)

Data per jam unit pembangkit batu bara di Amerika Serikat dipakai sebagai **proxy publik**.
Ini BUKAN data PLN Indonesia Power.

## Alur

API EPA -> raw Parquet -> validasi (karantina) -> transformasi -> DuckDB star schema -> model -> grafik
DAG `pltu_pipeline`: `extract -> validate -> transform_load -> analyze`. Detail: docs/architecture.md

## Menjalankan (Docker)

```bash
cp .env.example .env          # isi CAMPD_API_KEY (daftar gratis di https://api.data.gov/signup/)
id -u                         # Linux: tulis angkanya sebagai AIRFLOW_UID di .env
mkdir -p data reports
docker compose up --build -d
docker compose exec -w /opt/project airflow python scripts/pilih_unit.py
# isi config/units.json, lalu cek asumsi pada data asli:
docker compose exec -w /opt/project airflow python scripts/cek_api.py FACILITY_ID 2025-01
```

Buka http://localhost:8080 (user `admin`). Password:

```bash
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
```

Aktifkan DAG `pltu_pipeline`. Airflow menjalankan Januari-Desember 2025 satu per satu.
Task `analyze` di-skip sampai 12 bulan lengkap.

## Run manual

| Parameter | Arti |
|---|---|
| month | bulan yang diproses, misalnya `2025-03` |
| force | ambil ulang dari API walau file raw sudah ada |
| bad_key | demo gagal: pakai API key yang salah |

Jangan memilih logical date di masa depan: run akan menggantung tanpa menjalankan task.

Setelah mengubah `config/units.json`, jalankan ulang dengan `force=true` atau hapus `data/`.

## Test

```bash
python -m venv .venv && source .venv/bin/activate     # Python 3.12
pip install "apache-airflow==3.3.2" -r requirements-dev.txt \
  --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.3.2/constraints-3.12.txt
ruff check . && pytest -v
```

Test memakai API tiruan (`tests/mock_api.py`). Angkanya karangan dan tidak boleh masuk laporan.

## Dari commit sampai berjalan

1. Commit dan push ke GitHub.
2. GitHub Actions menjalankan lint, unit test, DAG test, dan build image.
3. Kalau CI hijau, di mesin yang menjalankan: `git pull && docker compose up --build -d`.

Deploy di sini manual (CI saja, bukan CD otomatis).

## Konfigurasi

Rahasia hanya di `.env` (tidak masuk Git). Daftar variabel: `.env.example`.
Daftar unit: `config/units.json`.
