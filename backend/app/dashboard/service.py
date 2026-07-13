from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.dashboard.schemas import DashboardSummary
from app.models import DebtSnapshotFact


ZERO = Decimal("0.00")
PERCENT = Decimal("0.01")


def status_for_ratio(value: Decimal) -> str:
    if value < Decimal("10"):
        return "normal"
    if value < Decimal("20"):
        return "warning"
    return "critical"


def _sum_for_period(
    session: Session,
    snapshot_date: date,
    department: str | None,
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    filters = [DebtSnapshotFact.snapshot_date == snapshot_date]
    if department:
        filters.append(DebtSnapshotFact.department == department)

    def amount(column, *extra_filters) -> Decimal:
        value = session.scalar(
            select(func.coalesce(func.sum(column), 0)).where(*filters, *extra_filters)
        )
        return Decimal(value or 0).quantize(PERCENT)

    total_debt = amount(DebtSnapshotFact.debt_total)
    overdue = amount(DebtSnapshotFact.overdue_amount)
    due_1_5_days = amount(
        DebtSnapshotFact.debt_total,
        DebtSnapshotFact.planned_due_date > snapshot_date,
        DebtSnapshotFact.planned_due_date <= snapshot_date + timedelta(days=5),
    )
    forecast_7_days = amount(
        DebtSnapshotFact.debt_total,
        DebtSnapshotFact.planned_due_date > snapshot_date,
        DebtSnapshotFact.planned_due_date <= snapshot_date + timedelta(days=7),
    )
    return total_debt, overdue, due_1_5_days, forecast_7_days


def get_dashboard_summary(session: Session, snapshot_date: date, department: str | None) -> DashboardSummary:
    total_debt, overdue, due_1_5_days, forecast_7_days = _sum_for_period(
        session, snapshot_date, department
    )
    previous_snapshot_date = session.scalar(
        select(func.max(DebtSnapshotFact.snapshot_date)).where(
            DebtSnapshotFact.snapshot_date < snapshot_date
        )
    )

    previous: tuple[Decimal, Decimal, Decimal, Decimal] | None = None
    if previous_snapshot_date is not None:
        previous = _sum_for_period(session, previous_snapshot_date, department)

    overdue_share_pct = ZERO
    if total_debt:
        overdue_share_pct = (
            overdue * Decimal("100") / total_debt
        ).quantize(PERCENT, rounding=ROUND_HALF_UP)

    def delta(index: int, current: Decimal) -> Decimal | None:
        if previous is None:
            return None
        return (current - previous[index]).quantize(PERCENT)

    return DashboardSummary(
        snapshot_date=snapshot_date,
        previous_snapshot_date=previous_snapshot_date,
        total_debt=total_debt,
        overdue=overdue,
        overdue_share_pct=overdue_share_pct,
        due_1_5_days=due_1_5_days,
        forecast_7_days=forecast_7_days,
        total_debt_delta=delta(0, total_debt),
        overdue_delta=delta(1, overdue),
        due_1_5_days_delta=delta(2, due_1_5_days),
        forecast_7_days_delta=delta(3, forecast_7_days),
    )


def get_available_dates(session: Session) -> list[date]:
    return list(
        session.scalars(
            select(DebtSnapshotFact.snapshot_date)
            .distinct()
            .order_by(DebtSnapshotFact.snapshot_date)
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


def get_timeseries(session: Session, through_date: date, department: str | None) -> list[dict]:
    rows: list[dict] = []
    for item_date in get_available_dates(session):
        if item_date > through_date:
            continue
        summary = get_dashboard_summary(session, item_date, department)
        rows.append(
            {
                "date": item_date,
                "totalDebt": summary.total_debt,
                "overdue": summary.overdue,
                "overdueSharePct": summary.overdue_share_pct,
            }
        )
    return rows


def get_department_breakdown(session: Session, snapshot_date: date) -> list[dict]:
    rows: list[dict] = []
    for department in get_departments(session):
        summary = get_dashboard_summary(session, snapshot_date, department)
        rows.append(
            {
                "department": department,
                "totalDebt": summary.total_debt,
                "overdue": summary.overdue,
                "overdueSharePct": summary.overdue_share_pct,
                "due1To5Days": summary.due_1_5_days,
                "forecast7Days": summary.forecast_7_days,
                "status": status_for_ratio(summary.overdue_share_pct),
            }
        )
    return sorted(rows, key=lambda row: row["overdue"], reverse=True)


def get_top_rows(
    session: Session,
    snapshot_date: date,
    department: str | None,
    metric: str,
    limit: int,
) -> list[dict]:
    filters = [DebtSnapshotFact.snapshot_date == snapshot_date]
    if department:
        filters.append(DebtSnapshotFact.department == department)

    if metric == "amount":
        query = (
            select(
                DebtSnapshotFact.counterparty,
                func.sum(DebtSnapshotFact.debt_total).label("total_debt"),
                func.sum(DebtSnapshotFact.overdue_amount).label("overdue"),
                func.max(DebtSnapshotFact.days_overdue).label("days_overdue"),
            )
            .where(*filters, DebtSnapshotFact.overdue_amount > 0)
            .group_by(DebtSnapshotFact.counterparty)
            .order_by(desc("overdue"), DebtSnapshotFact.counterparty)
            .limit(limit)
        )
        return [
            {
                "name": row.counterparty,
                "document": None,
                "totalDebt": Decimal(row.total_debt).quantize(PERCENT),
                "overdue": Decimal(row.overdue).quantize(PERCENT),
                "daysOverdue": row.days_overdue,
            }
            for row in session.execute(query)
        ]

    query = (
        select(DebtSnapshotFact)
        .where(*filters, DebtSnapshotFact.days_overdue.is_not(None))
        .order_by(DebtSnapshotFact.days_overdue.desc())
        .limit(limit)
    )
    return [
        {
            "name": fact.counterparty,
            "document": fact.document_number,
            "totalDebt": Decimal(fact.debt_total).quantize(PERCENT),
            "overdue": Decimal(fact.overdue_amount).quantize(PERCENT),
            "daysOverdue": fact.days_overdue,
        }
        for fact in session.scalars(query)
    ]
