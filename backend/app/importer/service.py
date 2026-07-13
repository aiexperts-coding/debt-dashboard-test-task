from dataclasses import dataclass
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.importer.parser import parse_report
from app.importer.types import ParsedReport
from app.models import DebtSnapshotFact, ImportBatch


class ReconciliationError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class ReconciliationResult:
    sales_amount: Decimal
    debt_total: Decimal
    overdue_amount: Decimal
    our_debt: Decimal


def reconcile_report(parsed: ParsedReport) -> ReconciliationResult:
    result = ReconciliationResult(
        sales_amount=sum((record.sales_amount for record in parsed.records), Decimal("0")),
        debt_total=sum((record.debt_total for record in parsed.records), Decimal("0")),
        overdue_amount=sum((record.overdue_amount for record in parsed.records), Decimal("0")),
        our_debt=sum((record.our_debt for record in parsed.records), Decimal("0")),
    )
    expected = parsed.root_totals
    for field_name in ("sales_amount", "debt_total", "overdue_amount", "our_debt"):
        actual_value = getattr(result, field_name)
        expected_value = getattr(expected, field_name)
        if actual_value != expected_value:
            raise ReconciliationError(
                f"{parsed.source_name}: {field_name} mismatch: leaf={actual_value}, root={expected_value}"
            )
    return result


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fact_from_record(batch_id: int, record) -> DebtSnapshotFact:
    return DebtSnapshotFact(
        import_batch_id=batch_id,
        source_row=record.source_row,
        snapshot_date=record.snapshot_date,
        organization=record.organization,
        department=record.department,
        team_path=list(record.team_path),
        manager=record.manager,
        counterparty=record.counterparty,
        contract=record.contract,
        document=record.document,
        document_number=record.document_number,
        document_date=record.document_date,
        planned_due_date=record.planned_due_date,
        days_to_due=record.days_to_due,
        sales_amount=record.sales_amount,
        debt_total=record.debt_total,
        overdue_amount=record.overdue_amount,
        days_overdue=record.days_overdue,
        our_debt=record.our_debt,
    )


def import_report(session: Session, path: Path, *, is_synthetic: bool = False) -> ImportBatch:
    path = Path(path)
    parsed = parse_report(path)
    source_hash = file_sha256(path)
    existing = session.scalar(
        select(ImportBatch).where(
            ImportBatch.source_sha256 == source_hash,
            ImportBatch.snapshot_date == parsed.snapshot_date,
            ImportBatch.is_synthetic == is_synthetic,
        )
    )
    if existing is not None:
        return existing

    reconcile_report(parsed)
    batch = ImportBatch(
        source_name=path.name,
        source_sha256=source_hash,
        snapshot_date=parsed.snapshot_date,
        is_synthetic=is_synthetic,
        source_row_count=len(parsed.records),
        status="imported",
    )
    session.add(batch)
    session.flush()
    session.add_all(fact_from_record(batch.id, record) for record in parsed.records)
    session.commit()
    return batch
