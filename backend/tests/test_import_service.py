from pathlib import Path

from sqlalchemy import func, select

from app.importer.service import import_report
from app.models import DebtSnapshotFact


INPUT_DIR = Path(__file__).parents[2] / "data" / "input"


def test_import_persists_every_leaf_fact(session) -> None:
    batch = import_report(session, INPUT_DIR / "distribution.xlsx")

    fact_count = session.scalar(
        select(func.count()).select_from(DebtSnapshotFact).where(DebtSnapshotFact.import_batch_id == batch.id)
    )
    assert batch.source_row_count == 688
    assert fact_count == 688


def test_same_file_hash_is_idempotent(session) -> None:
    first = import_report(session, INPUT_DIR / "distribution.xlsx")
    second = import_report(session, INPUT_DIR / "distribution.xlsx")

    assert first.id == second.id


def test_duplicate_document_numbers_remain_separate_allocations(session) -> None:
    import_report(session, INPUT_DIR / "distribution.xlsx")

    count = session.scalar(
        select(func.count())
        .select_from(DebtSnapshotFact)
        .where(DebtSnapshotFact.document_number == "МРВЕ-013678")
    )
    assert count == 3
