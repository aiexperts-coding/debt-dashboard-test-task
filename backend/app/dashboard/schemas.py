from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_serializer
from pydantic.alias_generators import to_camel


class ApiModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    @field_serializer("*", mode="wrap", when_used="json", check_fields=False)
    def serialize_decimal(self, value, handler):
        if isinstance(value, Decimal):
            return float(value)
        return handler(value)


class DateOption(ApiModel):
    date: date
    is_synthetic: bool


class MetaResponse(ApiModel):
    latest_date: date | None
    latest_real_date: date | None
    dates: list[DateOption]
    departments: list[str]


class SummaryResponse(ApiModel):
    snapshot_date: date
    previous_snapshot_date: date | None
    total_debt: Decimal
    overdue: Decimal
    overdue_share_pct: Decimal
    due_1_to_5_days: Decimal
    forecast_7_days: Decimal
    total_debt_delta: Decimal | None
    overdue_delta: Decimal | None
    due_1_to_5_days_delta: Decimal | None
    forecast_7_days_delta: Decimal | None


class TimePointResponse(ApiModel):
    date: date
    total_debt: Decimal
    overdue: Decimal
    overdue_share_pct: Decimal


class DepartmentResponse(ApiModel):
    department: str
    total_debt: Decimal
    overdue: Decimal
    overdue_share_pct: Decimal
    due_1_to_5_days: Decimal
    forecast_7_days: Decimal
    status: str


class TopRowResponse(ApiModel):
    department: str
    counterparty: str
    overdue_amount: Decimal
    days_overdue: int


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
