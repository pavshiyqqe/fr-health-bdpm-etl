from datetime import datetime, timezone
from pathlib import Path

from src.db import get_engine
from src.extract import extract_all
from src.load import load_all
from src.quality import run_quality_checks
from src.transform import transform_all


def run_pipeline(raw_dir: Path = Path("data/raw"), db_url: str | None = None) -> int:
    started_at = datetime.now(timezone.utc).replace(tzinfo=None)

    raw_tables = extract_all(raw_dir)
    rows_read = sum(len(df) for df in raw_tables.values())

    transformed = transform_all(raw_tables)
    clean_tables, df_rejects = run_quality_checks(transformed)

    engine = get_engine(db_url)
    run_id = load_all(engine, clean_tables, df_rejects, rows_read, started_at)
    print(
        f"Run #{run_id} completed: read={rows_read}, "
        f"loaded={sum(len(df) for df in clean_tables.values())}, "
        f"rejected={len(df_rejects)}"
    )
    return run_id


if __name__ == "__main__":
    run_pipeline()