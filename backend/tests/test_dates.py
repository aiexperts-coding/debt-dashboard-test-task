from datetime import date

from app.importer.dates import parse_report_date


def test_parse_report_date_from_1c_label() -> None:
    assert parse_report_date("Дата отчета: 08.07.2026") == date(2026, 7, 8)


def test_parse_report_date_accepts_excel_date_value() -> None:
    assert parse_report_date(date(2026, 7, 8)) == date(2026, 7, 8)
