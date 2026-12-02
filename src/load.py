from datetime import datetime, timezone
import pandas as pd
from sqlalchemy import delete
from sqlalchemy.engine import Engine

from src.db import (
    compositions,
    drug_titulaires,
    drugs,
    etl_runs,
    init_db,
    presentations,
    rejects,
)


def _df_to_records(df: pd.DataFrame) -> list[dict]:
    records = df.to_dict(orient="records")
    for row in records:
        for key, val in row.items():
            if pd.isna(val):
                row[key] = None
    return records


def _insert_batches(conn, table, records: list[dict], batch_size: int = 2000) -> None:
    for i in range(0, len(records), batch_size):
        conn.execute(table.insert(), records[i : i + batch_size])


def load_all(
    engine: Engine,
    clean_tables: dict[str, pd.DataFrame],
    df_rejects: pd.DataFrame,
    rows_read: int,
    started_at: datetime,
) -> int:
    init_db(engine)
    finished_at = datetime.now(timezone.utc).replace(tzinfo=None)

    rows_loaded = sum(len(df) for df in clean_tables.values())
    rows_rejected = len(df_rejects)

    with engine.begin() as conn:
        # Delete child tables first to respect foreign keys
        conn.execute(delete(compositions))
        conn.execute(delete(presentations))
        conn.execute(delete(drug_titulaires))
        conn.execute(delete(drugs))

        _insert_batches(conn, drugs, _df_to_records(clean_tables["cis"]))
        _insert_batches(
            conn, drug_titulaires, _df_to_records(clean_tables["titulaires"])
        )
        _insert_batches(conn, presentations, _df_to_records(clean_tables["cip"]))
        _insert_batches(conn, compositions, _df_to_records(clean_tables["compo"]))

        run_result = conn.execute(
            etl_runs.insert().values(
                started_at=started_at,
                finished_at=finished_at,
                status="success",
                rows_read=rows_read,
                rows_loaded=rows_loaded,
                rows_rejected=rows_rejected,
            )
        )
        run_id = run_result.inserted_primary_key[0]

        if not df_rejects.empty:
            reject_records = _df_to_records(df_rejects)
            for rec in reject_records:
                rec["run_id"] = run_id
            _insert_batches(conn, rejects, reject_records)

    return run_id