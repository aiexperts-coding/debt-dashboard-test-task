from datetime import date

from fastapi.testclient import TestClient

from app.database import get_session
from app.importer.demo_history import seed_demo_history
from app.main import app


def test_dashboard_api_contract(real_session) -> None:
    seed_demo_history(real_session, days=7)
    app.dependency_overrides[get_session] = lambda: real_session
    client = TestClient(app)

    try:
        meta = client.get("/api/meta").json()
        assert meta["latestDate"] == "2026-07-08"
        assert meta["latestRealDate"] == "2026-07-08"
        assert len(meta["dates"]) == 8
        assert meta["dates"][0] == {"date": "2026-07-01", "isSynthetic": True}
        assert meta["dates"][-1] == {"date": "2026-07-08", "isSynthetic": False}
        assert len(meta["departments"]) == 2

        summary = client.get("/api/summary", params={"date": "2026-07-08"}).json()
        assert summary["totalDebt"] == 86846551.83
        assert summary["overdueSharePct"] == 10.64

        timeseries = client.get("/api/timeseries", params={"date": "2026-07-08"}).json()
        assert len(timeseries) == 8
        assert timeseries[-1]["date"] == "2026-07-08"

        departments = client.get("/api/departments", params={"date": "2026-07-08"}).json()
        assert len(departments) == 2
        assert sum(row["totalDebt"] for row in departments) == 86846551.83

        top = client.get(
            "/api/top", params={"date": "2026-07-08", "metric": "amount", "limit": 15}
        ).json()
        assert len(top) == 15
        assert set(top[0]) == {
            "department",
            "counterparty",
            "overdueAmount",
            "daysOverdue",
        }
        assert top[0]["overdueAmount"] >= top[-1]["overdueAmount"]

        top_days = client.get(
            "/api/top", params={"date": "2026-07-08", "metric": "days", "limit": 15}
        ).json()
        assert len({(row["department"], row["counterparty"]) for row in top_days}) == len(
            top_days
        )
        assert [row["daysOverdue"] for row in top_days] == sorted(
            (row["daysOverdue"] for row in top_days), reverse=True
        )

        real_only = client.get(
            "/api/summary",
            params={"date": "2026-07-08", "include_synthetic": "false"},
        )
        assert real_only.status_code == 200
        real_payload = real_only.json()
        assert real_payload["previousSnapshotDate"] is None
        assert real_payload["totalDebtDelta"] is None

        missing = client.get(
            "/api/summary",
            params={"date": "2026-07-07", "include_synthetic": "false"},
        )
        assert missing.status_code == 404
    finally:
        app.dependency_overrides.clear()


def test_invalid_top_metric_is_rejected(real_session) -> None:
    app.dependency_overrides[get_session] = lambda: real_session
    try:
        response = TestClient(app).get(
            "/api/top", params={"date": date(2026, 7, 8).isoformat(), "metric": "unknown"}
        )
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()
