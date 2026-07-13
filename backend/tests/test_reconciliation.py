from dataclasses import replace
from decimal import Decimal
from pathlib import Path

import pytest

from app.importer.parser import parse_report
from app.importer.service import ReconciliationError, reconcile_report


INPUT_DIR = Path(__file__).parents[2] / "data" / "input"


@pytest.mark.parametrize(
    ("filename", "sales", "debt", "overdue", "our_debt"),
    [
        ("distribution.xlsx", "80640348.69", "75646461.33", "6693910.09", "8084768.74"),
        ("completion.xlsx", "12158160.68", "11200090.50", "2545242.37", "2369048.93"),
    ],
)
def test_reports_reconcile_to_1c_totals(filename, sales, debt, overdue, our_debt) -> None:
    parsed = parse_report(INPUT_DIR / filename)

    reconciliation = reconcile_report(parsed)

    assert reconciliation.sales_amount == Decimal(sales)
    assert reconciliation.debt_total == Decimal(debt)
    assert reconciliation.overdue_amount == Decimal(overdue)
    assert reconciliation.our_debt == Decimal(our_debt)


def test_reconciliation_rejects_changed_root_total() -> None:
    parsed = parse_report(INPUT_DIR / "completion.xlsx")
    changed = replace(
        parsed,
        root_totals=replace(parsed.root_totals, debt_total=parsed.root_totals.debt_total + Decimal("0.01")),
    )

    with pytest.raises(ReconciliationError, match="debt_total"):
        reconcile_report(changed)
