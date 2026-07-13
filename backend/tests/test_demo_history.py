from datetime import date

from sqlalchemy import func, select

from app.dashboard.service import get_dashboard_summary
from app.importer.demo_history import seed_demo_history
from app.models import ImportBatch


def test_demo_history_creates_seven_prior_dates_per_real_batch(real_session) -> None:
    batches = seed_demo_history(real_session, days=7, seed=20260708)

    assert len(batches) == 14
    assert {batch.snapshot_date for batch in batches} == {
        date(2026, 7, 1),
        date(2026, 7, 2),
        date(2026, 7, 3),
        date(2026, 7, 4),
        date(2026, 7, 5),
        date(2026, 7, 6),
        date(2026, 7, 7),
    }
    assert all(batch.is_synthetic for batch in batches)


def test_demo_seed_is_idempotent(real_session) -> None:
    first = seed_demo_history(real_session, days=7, seed=20260708)
    second = seed_demo_history(real_session, days=7, seed=20260708)

    synthetic_count = real_session.scalar(
        select(func.count()).select_from(ImportBatch).where(ImportBatch.is_synthetic.is_(True))
    )
    assert [batch.id for batch in first] == [batch.id for batch in second]
    assert synthetic_count == 14


def test_demo_seed_does_not_change_real_snapshot(real_session) -> None:
    before = get_dashboard_summary(real_session, date(2026, 7, 8), None)
    seed_demo_history(real_session, days=7, seed=20260708)
    after = get_dashboard_summary(real_session, date(2026, 7, 8), None)

    assert after.total_debt == before.total_debt
    assert after.overdue == before.overdue
    assert after.due_1_5_days == before.due_1_5_days
    assert after.forecast_7_days == before.forecast_7_days
