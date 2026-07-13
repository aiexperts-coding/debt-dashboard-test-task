import argparse
from pathlib import Path

from app.database import Base, SessionLocal, engine
from app.importer.service import import_report
from app.models import ImportBatch  # noqa: F401


def main() -> None:
    parser = argparse.ArgumentParser(description="Импорт XLSX-выгрузок дебиторской задолженности")
    parser.add_argument("files", nargs="+", type=Path)
    arguments = parser.parse_args()

    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        for path in arguments.files:
            batch = import_report(session, path)
            print(f"{path.name}: batch={batch.id}, rows={batch.source_row_count}, snapshot={batch.snapshot_date}")


if __name__ == "__main__":
    main()
