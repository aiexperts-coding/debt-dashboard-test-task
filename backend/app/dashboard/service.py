from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import case, desc, func, select
from sqlalchemy.orm import Session

from app.dashboard.schemas import DashboardSummary
from app.models import DebtSnapshotFact, ImportBatch


ZERO = Decimal("0.00")
PERCENT = Decimal("0.01")


class SnapshotNotFoundError(LookupError):
    pass


def _money(value: object) -> Decimal:
    return Decimal(value or 0).quantize(PERCENT)


def _ratio(overdue: Decimal, total: Decimal) -> Decimal:
    if not total:
        return ZERO
    return (overdue * Decimal("100") / total).quantize(PERCENT, rounding=ROUND_HALF_UP)


def status_for_ratio(value: Decimal) -> str:
    if value < Decimal("10"):
        return "normal"
    if value < Decimal("20"):
        return "warning"
    return "critical"


def _batch_filter(include_synthetic: bool):
    return () if include_synthetic else (ImportBatch.is_synthetic.is_(False),)


def require_snapshot(
    session: Session,
    snapshot_date: date,
    include_synthetic: bool = True,
) -> None:
    exists = session.scalar(
        select(ImportBatch.id)
        .where(
            ImportBatch.snapshot_date == snapshot_date,
            *_batch_filter(include_synthetic),
        )
        .limit(1)
    )
    if exists is None:
        mode = "real" if not include_synthetic else "available"
        raise SnapshotNotFoundError(f"No {mode} snapshot for {snapshot_date.isoformat()}")


def _aggregate_for_period(
    session: Session,
    snapshot_date: date,
    department: str | None,
    include_synthetic: bool,
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    conditions = [DebtSnapshotFact.snapshot_date == snapshot_date]
    if department:
        conditions.append(DebtSnapshotFact.department == department)

    due_1_5 = case(
        (
            (
                (DebtSnapshotFact.planned_due_date > snapshot_date)
                & (DebtSnapshotFact.planned_due_date <= snapshot_date + timedelta(days=5))
            ),
            DebtSnapshotFact.debt_total,
        ),
        else_=0,
    )
    forecast_7 = case(
        (
            (
                (DebtSnapshotFact.planned_due_date > snapshot_date)
                & (DebtSnapshotFact.planned_due_date <= snapshot_date + timedelta(days=7))
            ),
            DebtSnapshotFact.debt_total,
        ),
        else_=0,
    )
    row = session.execute(
        select(
            func.coalesce(func.sum(DebtSnapshotFact.debt_total), 0),
            func.coalesce(func.sum(DebtSnapshotFact.overdue_amount), 0),
            func.coalesce(func.sum(due_1_5), 0),
            func.coalesce(func.sum(forecast_7), 0),
        )
        .select_from(DebtSnapshotFact)
        .join(ImportBatch)
        .where(*conditions, *_batch_filter(include_synthetic))
    ).one()
    return tuple(_money(value) for value in row)  # type: ignore[return-value]


def get_dashboard_summary(
    session: Session,
    snapshot_date: date,
    department: str | None,
    include_synthetic: bool = True,
) -> DashboardSummary:
    total_debt, overdue, due_1_5_days, forecast_7_days = _aggregate_for_period(
        session, snapshot_date, department, include_synthetic
    )
    previous_snapshot_date = session.scalar(
        select(func.max(ImportBatch.snapshot_date)).where(
            ImportBatch.snapshot_date < snapshot_date,
            *_batch_filter(include_synthetic),
        )
    )

    previous = None
    if previous_snapshot_date is not None:
        previous = _aggregate_for_period(
            session, previous_snapshot_date, department, include_synthetic
        )

    def delta(index: int, current: Decimal) -> Decimal | None:
        if previous is None:
            return None
        return (current - previous[index]).quantize(PERCENT)

    return DashboardSummary(
        snapshot_date=snapshot_date,
        previous_snapshot_date=previous_snapshot_date,
        total_debt=total_debt,
        overdue=overdue,
        overdue_share_pct=_ratio(overdue, total_debt),
        due_1_5_days=due_1_5_days,
        forecast_7_days=forecast_7_days,
        total_debt_delta=delta(0, total_debt),
        overdue_delta=delta(1, overdue),
        due_1_5_days_delta=delta(2, due_1_5_days),
        forecast_7_days_delta=delta(3, forecast_7_days),
    )


def get_date_options(session: Session) -> list[dict]:
    rows = session.execute(
        select(ImportBatch.snapshot_date, ImportBatch.is_synthetic)
        .distinct()
        .order_by(ImportBatch.snapshot_date)
    )
    flags: dict[date, list[bool]] = {}
    for snapshot_date, is_synthetic in rows:
        flags.setdefault(snapshot_date, []).append(is_synthetic)
    return [
        {"date": snapshot_date, "is_synthetic": all(values)}
        for snapshot_date, values in flags.items()
    ]


def get_available_dates(session: Session, include_synthetic: bool = True) -> list[date]:
    return list(
        session.scalars(
            select(ImportBatch.snapshot_date)
            .where(*_batch_filter(include_synthetic))
            .distinct()
            .order_by(ImportBatch.snapshot_date)
        )
    )


def get_departments(session: Session) -> list[str]:
    return list(
        session.scalars(
            select(DebtSnapshotFact.department)
            .distinct()
            .order_by(DebtSnapshotFact.department)
        )
    )


def get_timeseries(
    session: Session,
    through_date: date,
    department: str | None,
    include_synthetic: bool = True,
) -> list[dict]:
    conditions = [DebtSnapshotFact.snapshot_date <= through_date]
    if department:
        conditions.append(DebtSnapshotFact.department == department)
    rows = session.execute(
        select(
            DebtSnapshotFact.snapshot_date,
            func.sum(DebtSnapshotFact.debt_total).label("total_debt"),
            func.sum(DebtSnapshotFact.overdue_amount).label("overdue"),
        )
        .select_from(DebtSnapshotFact)
        .join(ImportBatch)
        .where(*conditions, *_batch_filter(include_synthetic))
        .group_by(DebtSnapshotFact.snapshot_date)
        .order_by(DebtSnapshotFact.snapshot_date)
    )
    result: list[dict] = []
    for row in rows:
        total = _money(row.total_debt)
        overdue = _money(row.overdue)
        result.append(
            {
                "date": row.snapshot_date,
                "total_debt": total,
                "overdue": overdue,
                "overdue_share_pct": _ratio(overdue, total),
            }
        )
    return result


def get_department_breakdown(
    session: Session,
    snapshot_date: date,
    include_synthetic: bool = True,
) -> list[dict]:
    due_1_5 = case(
        (
            (
                (DebtSnapshotFact.planned_due_date > snapshot_date)
                & (DebtSnapshotFact.planned_due_date <= snapshot_date + timedelta(days=5))
            ),
            DebtSnapshotFact.debt_total,
        ),
        else_=0,
    )
    forecast_7 = case(
        (
            (
                (DebtSnapshotFact.planned_due_date > snapshot_date)
                & (DebtSnapshotFact.planned_due_date <= snapshot_date + timedelta(days=7))
            ),
            DebtSnapshotFact.debt_total,
        ),
        else_=0,
    )
    rows = session.execute(
        select(
            DebtSnapshotFact.department,
            func.sum(DebtSnapshotFact.debt_total).label("total_debt"),
            func.sum(DebtSnapshotFact.overdue_amount).label("overdue"),
            func.sum(due_1_5).label("due_1_5_days"),
            func.sum(forecast_7).label("forecast_7_days"),
        )
        .select_from(DebtSnapshotFact)
        .join(ImportBatch)
        .where(
            DebtSnapshotFact.snapshot_date == snapshot_date,
            *_batch_filter(include_synthetic),
        )
        .group_by(DebtSnapshotFact.department)
    )
    result = []
    for row in rows:
        total = _money(row.total_debt)
        overdue = _money(row.overdue)
        ratio = _ratio(overdue, total)
        result.append(
            {
                "department": row.department,
                "total_debt": total,
                "overdue": overdue,
                "overdue_share_pct": ratio,
                "due_1_to_5_days": _money(row.due_1_5_days),
                "forecast_7_days": _money(row.forecast_7_days),
                "status": status_for_ratio(ratio),
            }
        )
    return sorted(result, key=lambda item: item["overdue"], reverse=True)


def get_top_rows(
    session: Session,
    snapshot_date: date,
    department: str | None,
    metric: str,
    limit: int,
    include_synthetic: bool = True,
) -> list[dict]:
    conditions = [
        DebtSnapshotFact.snapshot_date == snapshot_date,
        DebtSnapshotFact.overdue_amount > 0,
    ]
    if department:
        conditions.append(DebtSnapshotFact.department == department)

    overdue_sum = func.sum(DebtSnapshotFact.overdue_amount).label("overdue_amount")
    max_days = func.max(DebtSnapshotFact.days_overdue).label("days_overdue")
    ordering = (
        (desc("overdue_amount"), desc("days_overdue"))
        if metric == "amount"
        else (desc("days_overdue"), desc("overdue_amount"))
    )
    rows = session.execute(
        select(
            DebtSnapshotFact.department,
            DebtSnapshotFact.counterparty,
            overdue_sum,
            max_days,
        )
        .select_from(DebtSnapshotFact)
        .join(ImportBatch)
        .where(*conditions, *_batch_filter(include_synthetic))
        .group_by(DebtSnapshotFact.department, DebtSnapshotFact.counterparty)
        .order_by(*ordering, DebtSnapshotFact.counterparty)
        .limit(limit)
    )
    return [
        {
            "department": row.department,
            "counterparty": row.counterparty,
            "overdue_amount": _money(row.overdue_amount),
            "days_overdue": int(row.days_overdue or 0),
        }
        for row in rows
    ]
