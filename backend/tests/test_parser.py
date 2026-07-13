from decimal import Decimal
from pathlib import Path

import pytest

from app.importer.parser import parse_report


INPUT_DIR = Path(__file__).parents[2] / "data" / "input"


@pytest.fixture(scope="module")
def distribution():
    return parse_report(INPUT_DIR / "distribution.xlsx")


@pytest.fixture(scope="module")
def completion():
    return parse_report(INPUT_DIR / "completion.xlsx")


def test_real_reports_have_expected_leaf_counts(distribution, completion) -> None:
    assert len(distribution.records) == 688
    assert len(completion.records) == 258


def test_reports_extract_departments(distribution, completion) -> None:
    assert distribution.department == "Отдел Дистрибьюции"
    assert completion.department == "Отдел комплектации"


def test_distribution_leaf_totals(distribution) -> None:
    assert sum(record.debt_total for record in distribution.records) == Decimal("75646461.33")
    assert sum(record.overdue_amount for record in distribution.records) == Decimal("6693910.09")


def test_completion_leaf_totals(completion) -> None:
    assert sum(record.debt_total for record in completion.records) == Decimal("11200090.50")
    assert sum(record.overdue_amount for record in completion.records) == Decimal("2545242.37")


def test_every_leaf_has_department_contract_and_counterparty(distribution, completion) -> None:
    records = distribution.records + completion.records
    assert all(record.department for record in records)
    assert all(record.contract for record in records)
    assert all(record.counterparty for record in records)


def test_same_1c_document_number_can_have_multiple_allocations(distribution) -> None:
    allocations = [record for record in distribution.records if record.document_number == "МРВЕ-013678"]
    assert len(allocations) == 3
    assert len({record.contract for record in allocations}) == 3
