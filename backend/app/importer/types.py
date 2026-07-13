from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class DebtRecord:
    source_row: int
    snapshot_date: date
    organization: str
    department: str
    team_path: tuple[str, ...]
    manager: str
    counterparty: str
    contract: str
    document: str
    document_number: str
    document_date: date | None
    planned_due_date: date | None
    days_to_due: int | None
    sales_amount: Decimal
    debt_total: Decimal
    overdue_amount: Decimal
    days_overdue: int | None
    our_debt: Decimal


@dataclass(frozen=True, slots=True)
class ReportTotals:
    sales_amount: Decimal
    debt_total: Decimal
    overdue_amount: Decimal
    our_debt: Decimal


@dataclass(frozen=True, slots=True)
class ParsedReport:
    source_name: str
    snapshot_date: date
    organization: str
    department: str
    root_totals: ReportTotals
    records: list[DebtRecord]
