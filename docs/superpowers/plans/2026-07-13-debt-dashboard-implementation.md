# Debt Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and verify a submission-ready debt dashboard that imports the two supplied 1C XLSX reports into PostgreSQL and renders all required interactive dashboard blocks.

**Architecture:** A FastAPI backend owns XLSX parsing, reconciliation, persistence, demo-history seeding, metric aggregation, and HTTP contracts. A React/TypeScript frontend reads only the API. Docker Compose provides PostgreSQL plus reproducible backend and frontend startup.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, openpyxl, PostgreSQL 16, pytest, React 19, TypeScript, Vite, Recharts, Lucide, Playwright, Docker Compose.

## Global Constraints

- Use the real snapshot date `2026-07-08`; never use the computer date for business calculations.
- Persist only leaf document facts; aggregate rows are reconciliation references.
- Use `Decimal` and `NUMERIC(18,2)` for money.
- Preserve repeated 1C document numbers as separate source allocations.
- Keep synthetic history deterministic and visibly marked with `is_synthetic=true`.
- The real totals must remain debt `86846551.83` and overdue `9239152.46`.
- UI copy is Russian; source code identifiers remain English.
- The reviewer startup path is `docker compose up --build`.

---

### Task 1: Repository, runtime, and health contract

**Files:**
- Create: `.gitignore`, `.env.example`, `docker-compose.yml`, `Makefile`
- Create: `backend/pyproject.toml`, `backend/app/__init__.py`, `backend/app/config.py`, `backend/app/database.py`, `backend/app/main.py`
- Create: `backend/tests/test_health.py`
- Create: `frontend/package.json`, `frontend/tsconfig.json`, `frontend/vite.config.ts`, `frontend/index.html`

**Interfaces:**
- Produces: `app.main.app: FastAPI`, `GET /api/health -> {"status":"ok"}`.

- [ ] **Step 1: Write the failing health test**

```python
from fastapi.testclient import TestClient
from app.main import app

def test_health_returns_ok():
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest backend/tests/test_health.py -q`
Expected: FAIL because `app.main` does not exist.

- [ ] **Step 3: Implement the minimal application**

```python
from fastapi import FastAPI

app = FastAPI(title="Дебиторская задолженность")

@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
```

- [ ] **Step 4: Run GREEN and commit**

Run: `python -m pytest backend/tests/test_health.py -q`
Expected: `1 passed`.

Commit: `git commit -am "chore: scaffold debt dashboard runtime"` after adding created files.

### Task 2: XLSX parser with variable-depth hierarchy

**Files:**
- Create: `backend/app/importer/types.py`, `backend/app/importer/dates.py`, `backend/app/importer/parser.py`
- Create: `backend/tests/test_dates.py`, `backend/tests/test_parser.py`
- Copy: `data/input/distribution.xlsx`, `data/input/completion.xlsx`

**Interfaces:**
- Produces: `parse_report(path: Path) -> ParsedReport`.
- `ParsedReport` contains `snapshot_date`, `department`, `root_totals`, and `records: list[DebtRecord]`.

- [ ] **Step 1: Write failing date and parser tests**

```python
def test_parse_report_date_from_1c_label():
    assert parse_report_date("Дата отчета: 08.07.2026") == date(2026, 7, 8)

def test_real_reports_have_expected_leaf_counts(input_dir):
    assert len(parse_report(input_dir / "distribution.xlsx").records) == 688
    assert len(parse_report(input_dir / "completion.xlsx").records) == 258
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest backend/tests/test_dates.py backend/tests/test_parser.py -q`
Expected: FAIL because parser modules do not exist.

- [ ] **Step 3: Implement stack parsing**

```python
for row in range(DATA_START_ROW, worksheet.max_row + 1):
    indent = int(worksheet.cell(row, 1).alignment.indent or 0)
    while stack and stack[-1].indent >= indent:
        stack.pop()
    if is_leaf_document(worksheet, row):
        records.append(build_record(worksheet, row, stack, snapshot_date))
    else:
        stack.append(HierarchyNode(indent=indent, text=cell_text, row=row))
```

- [ ] **Step 4: Run GREEN and commit**

Run: `python -m pytest backend/tests/test_dates.py backend/tests/test_parser.py -q`
Expected: all parser tests pass.

Commit: `git commit -am "feat: parse variable-depth 1c debt reports"` after adding created files and inputs.

### Task 3: Persistence, idempotent import, and reconciliation

**Files:**
- Create: `backend/app/models.py`, `backend/app/importer/service.py`, `backend/app/importer/cli.py`
- Create: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_initial.py`
- Create: `backend/tests/test_import_service.py`, `backend/tests/test_reconciliation.py`

**Interfaces:**
- Produces: `import_report(session, path, *, is_synthetic=False) -> ImportBatch`.
- Produces: CLI `python -m app.importer.cli data/input/distribution.xlsx data/input/completion.xlsx`.

- [ ] **Step 1: Write failing reconciliation tests**

```python
def test_distribution_reconciles_to_1c_total(parsed_distribution):
    assert sum(r.debt_total for r in parsed_distribution.records) == Decimal("75646461.33")
    assert sum(r.overdue_amount for r in parsed_distribution.records) == Decimal("6693910.09")

def test_same_file_hash_is_idempotent(session, distribution_path):
    first = import_report(session, distribution_path)
    second = import_report(session, distribution_path)
    assert first.id == second.id
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest backend/tests/test_import_service.py backend/tests/test_reconciliation.py -q`
Expected: FAIL because persistence service is absent.

- [ ] **Step 3: Implement models and import transaction**

Use `ImportBatch(source_sha256, snapshot_date, is_synthetic, status)` and `DebtSnapshotFact(import_batch_id, source_row, hierarchy fields, dates, NUMERIC measures)`. Reconcile sales, debt, overdue, and our debt before committing; rollback and mark failed on mismatch.

- [ ] **Step 4: Run migration, GREEN, and commit**

Run: `alembic -c backend/alembic.ini upgrade head`.
Run: `python -m pytest backend/tests/test_import_service.py backend/tests/test_reconciliation.py -q`.
Expected: all tests pass.

Commit: `git commit -am "feat: persist and reconcile debt snapshots"` after adding created files.

### Task 4: Metric service and deterministic demo history

**Files:**
- Create: `backend/app/dashboard/schemas.py`, `backend/app/dashboard/service.py`, `backend/app/importer/demo_history.py`
- Create: `backend/tests/test_metrics.py`, `backend/tests/test_demo_history.py`

**Interfaces:**
- Produces: `get_dashboard_summary(session, snapshot_date, department) -> DashboardSummary`.
- Produces: `seed_demo_history(session, real_batch_ids, days=7, seed=20260708) -> list[ImportBatch]`.

- [ ] **Step 1: Write failing metric tests**

```python
def test_real_snapshot_kpis(real_session):
    result = get_dashboard_summary(real_session, date(2026, 7, 8), None)
    assert result.total_debt == Decimal("86846551.83")
    assert result.overdue == Decimal("9239152.46")
    assert result.due_1_5_days == Decimal("5581509.16")
    assert result.forecast_7_days == Decimal("11599056.39")

def test_status_thresholds():
    assert status_for_ratio(Decimal("0.0885")) == "normal"
    assert status_for_ratio(Decimal("0.15")) == "warning"
    assert status_for_ratio(Decimal("0.2273")) == "critical"
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest backend/tests/test_metrics.py backend/tests/test_demo_history.py -q`.
Expected: FAIL because metric service is absent.

- [ ] **Step 3: Implement SQL aggregations and demo seeding**

Use selected `snapshot_date` for every due-date window. Clone only real facts into prior dates with deterministic bounded multipliers, cap overdue at debt, recalculate day fields, and mark all cloned batches synthetic.

- [ ] **Step 4: Run GREEN and commit**

Run: `python -m pytest backend/tests/test_metrics.py backend/tests/test_demo_history.py -q`.
Expected: all tests pass and real totals remain unchanged.

Commit: `git commit -am "feat: calculate dashboard metrics and demo history"` after adding created files.

### Task 5: Dashboard API contracts

**Files:**
- Create: `backend/app/dashboard/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_dashboard_api.py`

**Interfaces:**
- Produces the five endpoints defined in the design spec.

- [ ] **Step 1: Write failing API test**

```python
def test_summary_endpoint_returns_real_totals(client):
    response = client.get("/api/dashboard/summary", params={"date": "2026-07-08"})
    assert response.status_code == 200
    assert response.json()["totalDebt"] == 86846551.83
```

- [ ] **Step 2: Run RED**

Run: `python -m pytest backend/tests/test_dashboard_api.py -q`.
Expected: 404 for missing dashboard route.

- [ ] **Step 3: Implement routes and structured errors**

Add router prefix `/api/dashboard`, explicit query models, camelCase response aliases, and 404 for unavailable snapshots.

- [ ] **Step 4: Run full backend GREEN and commit**

Run: `python -m pytest backend/tests -q`.
Expected: all backend tests pass.

Commit: `git commit -am "feat: expose debt dashboard api"` after adding created files.

### Task 6: React dashboard and required interactions

**Files:**
- Create: `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/api.ts`, `frontend/src/types.ts`
- Create: `frontend/src/components/DashboardHeader.tsx`, `KpiCard.tsx`, `TrendChart.tsx`, `DepartmentBars.tsx`, `DepartmentTable.tsx`, `TopTable.tsx`, `StatePanel.tsx`
- Create: `frontend/src/styles.css`
- Create: `frontend/src/App.test.tsx`, `frontend/src/format.test.ts`

**Interfaces:**
- Consumes: dashboard HTTP contracts from Task 5.
- Produces: complete responsive dashboard at `/`.

- [ ] **Step 1: Write failing frontend tests**

```tsx
it("renders four KPI cards from the dashboard response", async () => {
  render(<App />)
  expect(await screen.findByText("Общая ДЗ")).toBeVisible()
  expect(screen.getByText("Просроченная")).toBeVisible()
  expect(screen.getByText("В подходе 1–5 дней")).toBeVisible()
  expect(screen.getByText("Прогноз на 7 дней")).toBeVisible()
})
```

- [ ] **Step 2: Run RED**

Run: `npm --prefix frontend test -- --run`.
Expected: FAIL because application components are absent.

- [ ] **Step 3: Implement summary-first UI**

Build global date, department, and real-only controls; parallelize independent API requests with `Promise.all`; use Recharts for the three time-series charts and grouped bar chart; render required tables, total row, statuses, data freshness, demo badge, loading, empty, and error states.

- [ ] **Step 4: Run GREEN, build, and commit**

Run: `npm --prefix frontend test -- --run`.
Run: `npm --prefix frontend run build`.
Expected: tests and TypeScript production build pass.

Commit: `git commit -am "feat: build interactive debt dashboard"` after adding created files.

### Task 7: Docker startup, bootstrap, and submission documentation

**Files:**
- Create: `backend/Dockerfile`, `backend/entrypoint.ps1`, `frontend/Dockerfile`, `frontend/nginx.conf`
- Create: `README.md`, `docs/ARCHITECTURE.md`, `docs/AI_WORKFLOW.md`
- Modify: `docker-compose.yml`, `.env.example`

**Interfaces:**
- Produces: one-command reviewer startup and complete submission documentation.

- [ ] **Step 1: Add Docker health checks and bootstrap path**

Backend startup waits for PostgreSQL, runs Alembic, imports both source files, seeds demo history only when missing, and launches Uvicorn. Frontend Nginx proxies `/api` to backend.

- [ ] **Step 2: Verify clean startup**

Run: `docker compose down -v`.
Run: `docker compose up --build -d`.
Run: `docker compose ps`.
Run: `Invoke-RestMethod http://localhost:8000/api/health`.
Expected: all services healthy and API returns `status=ok`.

- [ ] **Step 3: Write submission docs**

README must include: one-command start, local development, formulas, exact control totals, architecture, folder map, API list, demo-history disclosure, tests, screenshots, limitations, and AI usage. `docs/AI_WORKFLOW.md` records agent roles, representative prompts, human validation, and examples of rejected unsafe assumptions.

- [ ] **Step 4: Commit**

Commit: `git commit -am "docs: prepare reproducible test-task submission"` after adding created files.

### Task 8: End-to-end and visual verification

**Files:**
- Create: `frontend/e2e/dashboard.spec.ts`, `frontend/playwright.config.ts`
- Create: `docs/screenshots/dashboard-desktop.png`, `docs/screenshots/dashboard-mobile.png`
- Create: `docs/QA_REPORT.md`

**Interfaces:**
- Produces: verified core flow and reviewer evidence.

- [ ] **Step 1: Write Playwright core-flow test**

```ts
test("filters dashboard and renders required sections", async ({ page }) => {
  await page.goto("http://localhost:5173")
  await expect(page.getByRole("heading", { name: /Дебиторская задолженность/ })).toBeVisible()
  await expect(page.getByText("Детализация по отделам")).toBeVisible()
  await page.getByLabel("Отдел").selectOption({ label: "Отдел комплектации" })
  await expect(page.getByText("22,73%")).toBeVisible()
})
```

- [ ] **Step 2: Run E2E and capture screenshots**

Run: `npm --prefix frontend run test:e2e`.
Expected: core flow passes; screenshots are written at 1440×1000 and 390×844.

- [ ] **Step 3: Inspect screenshots and fix material issues**

Check: no clipping, correct Russian copy, readable chart legends, four KPI cards, three dynamics views, comparison chart, totals table, both top tables, demo badge, desktop and mobile layout.

- [ ] **Step 4: Run final verification and commit**

Run: `python -m pytest backend/tests -q`.
Run: `npm --prefix frontend test -- --run`.
Run: `npm --prefix frontend run build`.
Run: `npm --prefix frontend run test:e2e`.
Run: `docker compose config`.
Run: `git diff --check`.
Expected: every command exits 0.

Commit: `git commit -am "test: verify debt dashboard submission"` after adding created files.
