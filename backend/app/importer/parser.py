import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from app.importer.dates import parse_optional_date, parse_report_date
from app.importer.types import DebtRecord, ParsedReport, ReportTotals


DATA_START_ROW = 17
DOCUMENT_NUMBER_PATTERN = re.compile(r"\b[А-ЯA-Z]{3,}-\d+\b")


@dataclass(frozen=True, slots=True)
class HierarchyNode:
    indent: int
    text: str
    row: int


def as_decimal(value: object) -> Decimal:
    if value in (None, ""):
        return Decimal("0")
    return Decimal(str(value))


def as_optional_int(value: object) -> int | None:
    if value in (None, ""):
        return None
    return int(value)


def extract_document_number(text: str) -> str:
    match = DOCUMENT_NUMBER_PATTERN.search(text)
    return match.group(0) if match else text


def leaf_document_rows(worksheet: Worksheet) -> set[int]:
    return {
        merged.min_row
        for merged in worksheet.merged_cells.ranges
        if merged.min_row == merged.max_row and merged.min_col == 1 and merged.max_col == 4
    }


def build_record(
    worksheet: Worksheet,
    row: int,
    stack: list[HierarchyNode],
    snapshot_date,
    organization: str,
) -> DebtRecord:
    department_node = next((node for node in stack if node.indent == 4), None)
    if department_node is None:
        raise ValueError(f"Строка {row}: не найден отдел в иерархии")

    lower_nodes = [node for node in stack if node.indent > department_node.indent]
    if len(lower_nodes) < 2:
        raise ValueError(f"Строка {row}: недостаточно родителей для документа")

    contract = lower_nodes[-1].text
    counterparty = lower_nodes[-2].text
    manager = lower_nodes[-3].text if len(lower_nodes) >= 3 else "Не указан"
    team_path = tuple(node.text for node in lower_nodes[:-3]) if len(lower_nodes) > 3 else ()
    document = str(worksheet.cell(row, 1).value).strip()

    return DebtRecord(
        source_row=row,
        snapshot_date=snapshot_date,
        organization=organization,
        department=department_node.text,
        team_path=team_path,
        manager=manager,
        counterparty=counterparty,
        contract=contract,
        document=document,
        document_number=extract_document_number(document),
        document_date=parse_optional_date(worksheet.cell(row, 5).value),
        planned_due_date=parse_optional_date(worksheet.cell(row, 7).value),
        days_to_due=as_optional_int(worksheet.cell(row, 8).value),
        sales_amount=as_decimal(worksheet.cell(row, 9).value),
        debt_total=as_decimal(worksheet.cell(row, 10).value),
        overdue_amount=as_decimal(worksheet.cell(row, 12).value),
        days_overdue=as_optional_int(worksheet.cell(row, 13).value),
        our_debt=as_decimal(worksheet.cell(row, 14).value),
    )


def parse_report(path: Path) -> ParsedReport:
    workbook = load_workbook(path, data_only=True, read_only=False)
    if "Лист_1" not in workbook.sheetnames:
        raise ValueError(f"{path.name}: отсутствует лист 'Лист_1'")

    worksheet = workbook["Лист_1"]
    snapshot_date = parse_report_date(worksheet["C4"].value)
    organization = str(worksheet.cell(DATA_START_ROW, 1).value).strip()
    root_totals = ReportTotals(
        sales_amount=as_decimal(worksheet.cell(DATA_START_ROW, 9).value),
        debt_total=as_decimal(worksheet.cell(DATA_START_ROW, 10).value),
        overdue_amount=as_decimal(worksheet.cell(DATA_START_ROW, 12).value),
        our_debt=as_decimal(worksheet.cell(DATA_START_ROW, 14).value),
    )

    leaf_rows = leaf_document_rows(worksheet)
    stack: list[HierarchyNode] = []
    records: list[DebtRecord] = []

    for row in range(DATA_START_ROW, worksheet.max_row + 1):
        raw_text = worksheet.cell(row, 1).value
        if raw_text is None:
            continue
        text = str(raw_text).strip()
        if not text or text == "Итого":
            continue

        indent = int(worksheet.cell(row, 1).alignment.indent or 0)
        while stack and stack[-1].indent >= indent:
            stack.pop()

        if row in leaf_rows:
            records.append(build_record(worksheet, row, stack, snapshot_date, organization))
        else:
            stack.append(HierarchyNode(indent=indent, text=text, row=row))

    department = next((record.department for record in records), "")
    if not records or not department:
        raise ValueError(f"{path.name}: не найдено ни одного документа")

    return ParsedReport(
        source_name=path.name,
        snapshot_date=snapshot_date,
        organization=organization,
        department=department,
        root_totals=root_totals,
        records=records,
    )
