from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.dashboard.service import (
    get_available_dates,
    get_dashboard_summary,
    get_department_breakdown,
    get_departments,
    get_timeseries,
    get_top_rows,
)
from app.database import get_session


router = APIRouter(prefix="/api", tags=["dashboard"])


def _json(value):
    return jsonable_encoder(value, custom_encoder={Decimal: float})


def _summary_payload(summary) -> dict:
    return {
        "snapshotDate": summary.snapshot_date,
        "previousSnapshotDate": summary.previous_snapshot_date,
        "totalDebt": summary.total_debt,
        "overdue": summary.overdue,
        "overdueSharePct": summary.overdue_share_pct,
        "due1To5Days": summary.due_1_5_days,
        "forecast7Days": summary.forecast_7_days,
        "totalDebtDelta": summary.total_debt_delta,
        "overdueDelta": summary.overdue_delta,
        "due1To5DaysDelta": summary.due_1_5_days_delta,
        "forecast7DaysDelta": summary.forecast_7_days_delta,
    }


@router.get("/meta")
def meta(session: Session = Depends(get_session)) -> dict:
    dates = get_available_dates(session)
    return {
        "latestDate": dates[-1] if dates else None,
        "dates": dates,
        "departments": get_departments(session),
    }


@router.get("/summary")
def summary(
    date_: date = Query(alias="date"),
    department: str | None = None,
    session: Session = Depends(get_session),
) -> dict:
    return _json(_summary_payload(get_dashboard_summary(session, date_, department)))


@router.get("/timeseries")
def timeseries(
    date_: date = Query(alias="date"),
    department: str | None = None,
    session: Session = Depends(get_session),
) -> list[dict]:
    return _json(get_timeseries(session, date_, department))


@router.get("/departments")
def departments(
    date_: date = Query(alias="date"),
    session: Session = Depends(get_session),
) -> list[dict]:
    return _json(get_department_breakdown(session, date_))


@router.get("/top")
def top(
    date_: date = Query(alias="date"),
    metric: Literal["amount", "days"] = "amount",
    department: str | None = None,
    limit: int = Query(default=15, ge=1, le=50),
    session: Session = Depends(get_session),
) -> list[dict]:
    return _json(get_top_rows(session, date_, department, metric, limit))
