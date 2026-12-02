# BDPM Medication ETL Pipeline

Pipeline ETL en Python traitant les données ouvertes de la Base de Données Publique des Médicaments (BDPM).
Il nettoie, normalise et contrôle la qualité des référentiels médicaments avant de les charger de manière idempotente en base relationnelle.
Chaque exécution est tracée (`etl_runs`) et les anomalies sont isolées dans une table dédiée (`rejects`).

## Data Source & License

- **Source:** [Base de Données Publique des Médicaments (BDPM)](https://base-donnees-publique.medicaments.gouv.fr/telechargement)
- **Files used:** `CIS_bdpm.txt`, `CIS_CIP_bdpm.txt`, `CIS_COMPO_bdpm.txt`
- **Snapshot date:** `2026-12-02`
- **License note:** Raw files are excluded from Git (`.gitignore`) to respect BDPM redistribution rules. No source content is altered in meaning; source attribution and snapshot date are preserved here.
- **Schema evolution note:** `src/extract.py` is decoupled from downstream transformation and loading to simplify adapting to the upcoming BDPM → *Info Médicament* format migration (planned for January 2027).

## Architecture

```text
data/raw/*.txt  ──▶  extract.py  ──▶  transform.py  ──▶  quality.py  ──▶  load.py  ──▶  SQLite / MySQL
                    (encoding        (types, 1:N       (validation,     (single-tx
                     detection)       titulaires)       rejects)         idempotent)
```

### Key Engineering Decisions

- **Mixed encoding detection (`src/extract.py`):** In the same BDPM release, `CIS_bdpm.txt` and `CIS_COMPO_bdpm.txt` use `cp1252`, while `CIS_CIP_bdpm.txt` uses `utf-8`. Encoding is detected per file via `charset-normalizer` instead of hardcoded.
- **Financial precision & edge cases (`src/transform.py`):** Prices are parsed into `Decimal` (never `float`). Real data inspection uncovered that drugs over 1,000 € use commas for both thousands and decimals (e.g., `1,466,29` → `1466.29`).
- **1:N normalization:** Multi-value `titulaires` fields separated by `;` are split into a dedicated `drug_titulaires` table.
- **Quality & traceability (`src/quality.py`, `src/load.py`):** Invalid dates, negative/unparseable prices, empty/duplicate `cis` keys, and orphan `cis` references are routed to `rejects` with a reason code. Every run logs metrics (`rows_read`, `rows_loaded`, `rows_rejected`) in `etl_runs`.
- **Idempotency:** Loading runs inside a single SQLAlchemy transaction (`engine.begin()`), clearing and reloading target tables cleanly so repeated runs never duplicate records.

## Database Schema

- `drugs` (`cis` PK)
- `drug_titulaires` (`cis` FK → `drugs.cis`)
- `presentations` (`cis` FK → `drugs.cis`, CIP7/CIP13, dates, prices)
- `compositions` (`cis` FK → `drugs.cis`, active substances & dosages)
- `etl_runs` (execution audit log)
- `rejects` (rejected records linked to `run_id`)

## Quickstart

```bash
# 1. Create virtual environment and install dependencies
python -m venv .venv
.venv\Scripts\Activate.ps1   # Windows PowerShell
pip install -r requirements.txt

# 2. Download raw BDPM files into data/raw/
# (CIS_bdpm.txt, CIS_CIP_bdpm.txt, CIS_COMPO_bdpm.txt)

# 3. Run the ETL pipeline (defaults to sqlite:///bdpm.db)
python -m src.pipeline

# 4. Run unit & integration tests
pytest -v
```

To target a MySQL 8 instance instead of SQLite, set `DATABASE_URL`:
```bash
export DATABASE_URL="mysql+pymysql://user:password@localhost:3306/bdpm"
python -m src.pipeline
```

## Analytical Queries

Sample queries (joins, aggregations, `DENSE_RANK()` window function, active substance ranking, and run monitoring) are available in `sql/analytics.sql`.

## Production / AWS Evolution

In a cloud setup, raw snapshots would land in **Amazon S3**, trigger containerized runs on **ECS / Fargate** (or orchestrated via Airflow/Prefect), and load into **Amazon RDS (MySQL)** with alerting on `rows_rejected` spikes.