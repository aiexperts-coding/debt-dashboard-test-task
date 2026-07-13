from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, select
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
