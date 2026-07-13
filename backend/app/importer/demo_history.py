from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import DebtSnapshotFact, ImportBatch


CENT = Decimal("0.01")
DEMO_VERSION = "demo-v2"


def _factor(*parts: object) -> Decimal:
    digest = sha256("|".join(map(str, parts)).encode("utf-8")).digest()
    basis_points = int.from_bytes(digest[:2], "big") % 901 - 500
    return Decimal("1") + Decimal(basis_points) / Decimal("10000")


def _money(value: Decimal, factor: Decimal) -> Decimal:
    return (Decimal(value) * factor).quantize(CENT, rounding=ROUND_HALF_UP)


def seed_demo_history(session: Session, *, days: int = 7, seed: int = 20260708) -> list[ImportBatch]:
    stale_batches = list(
        session.scalars(
            select(ImportBatch)
            .where(
                ImportBatch.is_synthetic.is_(True),
                ~ImportBatch.source_name.startswith(f"{DEMO_VERSION}:"),
            )
            .options(selectinload(ImportBatch.facts))
        )
    )
    for stale_batch in stale_batches:
        session.delete(stale_batch)
    if stale_batches:
        session.flush()

    real_batches = list(
        session.scalars(
            select(ImportBatch)
            .where(ImportBatch.is_synthetic.is_(False))
            .options(selectinload(ImportBatch.facts))
            .order_by(ImportBatch.id)
        )
    )
    generated: list[ImportBatch] = []

    for offset in range(days, 0, -1):
        for source_batch in real_batches:
            target_date = source_batch.snapshot_date - timedelta(days=offset)
            synthetic_hash = sha256(
                f"{DEMO_VERSION}:{source_batch.source_sha256}:{target_date}:{seed}".encode("utf-8")
            ).hexdigest()
            existing = session.scalar(
                select(ImportBatch).where(
                    ImportBatch.source_sha256 == synthetic_hash,
                    ImportBatch.snapshot_date == target_date,
                    ImportBatch.is_synthetic.is_(True),
                )
            )
            if existing is not None:
                generated.append(existing)
                continue

            batch = ImportBatch(
                source_name=f"{DEMO_VERSION}:{source_batch.source_name}",
                source_sha256=synthetic_hash,
                snapshot_date=target_date,
                is_synthetic=True,
                source_row_count=0,
                status="demo",
            )
            session.add(batch)
            session.flush()

            for source_fact in source_batch.facts:
                if (
                    source_fact.document_date is not None
                    and source_fact.document_date > target_date
                ):
                    continue
                factor = _factor(seed, target_date, source_fact.department, source_fact.source_row)
                debt_total = _money(source_fact.debt_total, factor)
                sales_amount = _money(source_fact.sales_amount, factor)
                our_debt = _money(source_fact.our_debt, factor)
                overdue_amount = Decimal("0.00")
                days_overdue: int | None = None
                days_to_due: int | None = None
                if source_fact.planned_due_date is not None:
                    distance = (source_fact.planned_due_date - target_date).days
                    if distance > 0:
                        days_to_due = distance
                    elif distance < 0:
                        days_overdue = -distance
                        overdue_amount = min(
                            debt_total,
                            _money(source_fact.overdue_amount, factor),
                        )

                batch.facts.append(
                    DebtSnapshotFact(
                        source_row=source_fact.source_row,
                        snapshot_date=target_date,
                        organization=source_fact.organization,
                        department=source_fact.department,
                        team_path=list(source_fact.team_path or []),
                        manager=source_fact.manager,
                        counterparty=source_fact.counterparty,
                        contract=source_fact.contract,
                        document=source_fact.document,
                        document_number=source_fact.document_number,
                        document_date=source_fact.document_date,
                        planned_due_date=source_fact.planned_due_date,
                        days_to_due=days_to_due,
                        sales_amount=sales_amount,
                        debt_total=debt_total,
                        overdue_amount=overdue_amount,
                        days_overdue=days_overdue,
                        our_debt=our_debt,
                    )
                )
            batch.source_row_count = len(batch.facts)
            generated.append(batch)

    session.commit()
    return generated
