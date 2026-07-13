from pathlib import Path

from app.config import get_settings
from app.database import SessionLocal
from app.importer.demo_history import seed_demo_history
from app.importer.service import import_report


def main() -> None:
    settings = get_settings()
    data_dir = Path(settings.data_dir)
    files = [data_dir / "distribution.xlsx", data_dir / "completion.xlsx"]
    missing = [str(path) for path in files if not path.exists()]
    if missing:
        raise FileNotFoundError(f"Не найдены исходные файлы: {', '.join(missing)}")

    with SessionLocal() as session:
        for path in files:
            batch = import_report(session, path)
            print(
                f"imported source={path.name} snapshot={batch.snapshot_date} "
                f"rows={batch.source_row_count} batch={batch.id}"
            )
        if settings.seed_demo_history:
            batches = seed_demo_history(session, days=7, seed=20260708)
            print(f"demo history ready: batches={len(batches)}")


if __name__ == "__main__":
    main()
