from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.dashboard.schemas import (
    DepartmentResponse,
    MetaResponse,
    SummaryResponse,
    TimePointResponse,
    TopRowResponse,
)
from app.dashboard.service import (
    SnapshotNotFoundError,
    get_available_dates,
    get_dashboard_summary,
    get_date_options,
    get_department_breakdown,
    get_departments,
    get_timeseries,
    get_top_rows,
    require_snapshot,
)
from app.database import get_session


router = APIRouter(prefix="/api", tags=["dashboard"])


def _ensure_snapshot(session: Session, snapshot_date: date, include_synthetic: bool) -> None:
    try:
        require_snapshot(session, snapshot_date, include_synthetic)
    except SnapshotNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/meta", response_model=MetaResponse)
def meta(session: Session = Depends(get_session)) -> MetaResponse:
    dates = get_date_options(session)
    real_dates = get_available_dates(session, include_synthetic=False)
    return MetaResponse(
        latest_date=dates[-1]["date"] if dates else None,
        latest_real_date=real_dates[-1] if real_dates else None,
        dates=dates,
        departments=get_departments(session),
    )


@router.get("/summary", response_model=SummaryResponse)
def summary(
    date_: date = Query(alias="date"),
    department: str | None = None,
    include_synthetic: bool = True,
    session: Session = Depends(get_session),
) -> SummaryResponse:
    _ensure_snapshot(session, date_, include_synthetic)
    item = get_dashboard_summary(session, date_, department, include_synthetic)
    return SummaryResponse(
        snapshot_date=item.snapshot_date,
        previous_snapshot_date=item.previous_snapshot_date,
        total_debt=item.total_debt,
        overdue=item.overdue,
        overdue_share_pct=item.overdue_share_pct,
        due_1_to_5_days=item.due_1_5_days,
        forecast_7_days=item.forecast_7_days,
        total_debt_delta=item.total_debt_delta,
        overdue_delta=item.overdue_delta,
        due_1_to_5_days_delta=item.due_1_5_days_delta,
        forecast_7_days_delta=item.forecast_7_days_delta,
    )


@router.get("/timeseries", response_model=list[TimePointResponse])
def timeseries(
    date_: date = Query(alias="date"),
    department: str | None = None,
    include_synthetic: bool = True,
    session: Session = Depends(get_session),
) -> list[dict]:
    _ensure_snapshot(session, date_, include_synthetic)
    return get_timeseries(session, date_, department, include_synthetic)


@router.get("/departments", response_model=list[DepartmentResponse])
def departments(
    date_: date = Query(alias="date"),
    include_synthetic: bool = True,
    session: Session = Depends(get_session),
) -> list[dict]:
    _ensure_snapshot(session, date_, include_synthetic)
    return get_department_breakdown(session, date_, include_synthetic)


@router.get("/top", response_model=list[TopRowResponse])
def top(
    date_: date = Query(alias="date"),
    metric: Literal["amount", "days"] = "amount",
    department: str | None = None,
    limit: int = Query(default=15, ge=1, le=50),
    include_synthetic: bool = True,
    session: Session = Depends(get_session),
) -> list[dict]:
    _ensure_snapshot(session, date_, include_synthetic)
    return get_top_rows(
        session, date_, department, metric, limit, include_synthetic
    )
