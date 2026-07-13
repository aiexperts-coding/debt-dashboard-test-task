from datetime import date
from decimal import Decimal

from app.dashboard.service import get_dashboard_summary, status_for_ratio


def test_real_snapshot_kpis(real_session) -> None:
    result = get_dashboard_summary(real_session, date(2026, 7, 8), None)

    assert result.total_debt == Decimal("86846551.83")
    assert result.overdue == Decimal("9239152.46")
    assert result.overdue_share_pct == Decimal("10.64")
    assert result.due_1_5_days == Decimal("5581509.16")
    assert result.forecast_7_days == Decimal("11599056.39")
    assert result.previous_snapshot_date is None


def test_department_filter_changes_summary(real_session) -> None:
    result = get_dashboard_summary(real_session, date(2026, 7, 8), "Отдел комплектации")

    assert result.total_debt == Decimal("11200090.50")
    assert result.overdue == Decimal("2545242.37")
    assert result.overdue_share_pct == Decimal("22.73")


def test_status_thresholds() -> None:
    assert status_for_ratio(Decimal("8.85")) == "normal"
    assert status_for_ratio(Decimal("10.00")) == "warning"
    assert status_for_ratio(Decimal("19.99")) == "warning"
    assert status_for_ratio(Decimal("20.00")) == "critical"
