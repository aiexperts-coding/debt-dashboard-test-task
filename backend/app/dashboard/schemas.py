from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class DashboardSummary:
    snapshot_date: date
    previous_snapshot_date: date | None
    total_debt: Decimal
    overdue: Decimal
    overdue_share_pct: Decimal
    due_1_5_days: Decimal
    forecast_7_days: Decimal
    total_debt_delta: Decimal | None = None
    overdue_delta: Decimal | None = None
    due_1_5_days_delta: Decimal | None = None
    forecast_7_days_delta: Decimal | None = None
