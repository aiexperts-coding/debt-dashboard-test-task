from datetime import date

from sqlalchemy import event

from app.dashboard.service import get_department_breakdown, get_timeseries
from app.importer.demo_history import seed_demo_history


def _count_selects(session, action) -> int:
    statements: list[str] = []

    def before_cursor_execute(_conn, _cursor, statement, _parameters, _context, _many) -> None:
        if statement.lstrip().upper().startswith("SELECT"):
            statements.append(statement)

    engine = session.get_bind()
    event.listen(engine, "before_cursor_execute", before_cursor_execute)
    try:
        action()
    finally:
        event.remove(engine, "before_cursor_execute", before_cursor_execute)
    return len(statements)


def test_timeseries_is_built_with_one_grouped_query(real_session) -> None:
    seed_demo_history(real_session, days=7, seed=20260708)

    query_count = _count_selects(
        real_session,
        lambda: get_timeseries(real_session, date(2026, 7, 8), None),
    )

    assert query_count <= 2


def test_department_breakdown_does_not_issue_queries_per_department(real_session) -> None:
    query_count = _count_selects(
        real_session,
        lambda: get_department_breakdown(real_session, date(2026, 7, 8)),
    )

    assert query_count <= 2
