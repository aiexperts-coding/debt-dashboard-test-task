import re
from datetime import date, datetime


DATE_PATTERN = re.compile(r"\b(\d{2}\.\d{2}\.\d{4})\b")


def parse_report_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if value is None:
        raise ValueError("Дата отсутствует")

    text = str(value).strip()
    match = DATE_PATTERN.search(text)
    candidate = match.group(1) if match else text.split()[0]

    for pattern in ("%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(candidate, pattern).date()
        except ValueError:
            continue
    raise ValueError(f"Не удалось распознать дату: {value!r}")


def parse_optional_date(value: object) -> date | None:
    if value in (None, ""):
        return None
    return parse_report_date(value)
