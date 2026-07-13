# Pre-Submission Hardening Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Исправить все подтверждённые расхождения с исходным DOCX, устранить наиболее опасные архитектурные и UX-риски и заново подготовить проверенный пакет для отправки.

**Architecture:** Сохраняем текущий FastAPI + SQLAlchemy + React стек и публичные `/api/*` маршруты, но заменяем каскадные агрегирования на SQL `GROUP BY`/conditional aggregation. API получает строгие Pydantic response models и единый параметр `include_synthetic`; frontend использует те же контракты, отменяет устаревшие запросы и синхронизирует выбранную дату с режимом данных.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, PostgreSQL/SQLite, pytest, React 19, TypeScript, Recharts 3, Vitest, Docker Compose.

## Global Constraints

- Реальный срез `08.07.2026` и 946 листовых фактов не изменяются.
- Контрольные суммы двух XLSX по реализации, общей ДЗ, просрочке и нашему долгу сходятся до `0.00` через `Decimal`.
- Синтетические даты всегда явно маркированы и не выдаются за реальные.
- Главный график: две линии + пунктирная доля на второй оси.
- Сравнение отделов: общая ДЗ + просроченная + 1–5 дней.
- Оба Top‑15: контрагент с отделом + сумма просрочки + дни просрочки.
- Все изменения поведения выполняются через RED → GREEN → REFACTOR.
- Не добавлять авторизацию, экспорт, writeback в 1С и другие функции вне задания.

---

### Task 1: Зафиксировать требования регрессионными тестами

**Files:**
- Modify: `backend/tests/test_api.py`
- Modify: `backend/tests/test_demo_history.py`
- Create: `backend/tests/test_query_efficiency.py`
- Modify: `frontend/src/App.test.tsx`

**Interfaces:**
- Consumes: текущие `/api/meta`, `/api/summary`, `/api/timeseries`, `/api/departments`, `/api/top`.
- Produces: исполняемый checklist обязательных контрактов для Tasks 2–5.

- [ ] **Step 1: Добавить backend-тесты нового API-контракта**

  Проверить `DateOption {date, isSynthetic}`, `latestRealDate`, `include_synthetic=false`, `404` для отсутствующего среза и TopRow с `department`, `counterparty`, `overdueAmount`, `daysOverdue`.

- [ ] **Step 2: Запустить backend-тесты и подтвердить ожидаемый RED**

  Run: `..\.venv\Scripts\python.exe -m pytest tests/test_api.py -q`

  Expected: FAIL на старом формате dates, отсутствии `latestRealDate`, `include_synthetic`, 404 и новых TopRow fields.

- [ ] **Step 3: Добавить тест demo-истории без документов из будущего**

  Проверить для каждого синтетического факта: `document_date is None or document_date <= snapshot_date`.

- [ ] **Step 4: Запустить demo-тест и подтвердить ожидаемый RED**

  Run: `..\.venv\Scripts\python.exe -m pytest tests/test_demo_history.py -q`

  Expected: FAIL, потому что в `01.07.2026` сейчас 228 будущих документов.

- [ ] **Step 5: Добавить frontend-тесты обязательных колонок и real/demo сценария**

  Проверить наличие третьей серии сравнения, колонок Top‑15 и переход с demo-даты на `latestRealDate` при отключении demo.

- [ ] **Step 6: Запустить frontend-тест и подтвердить ожидаемый RED**

  Run: `npm test -- --run`

  Expected: FAIL на отсутствующих колонках/серии и несинхронизированной дате.

- [ ] **Step 7: Commit**

  Run: `git commit -am "test: define pre-submission dashboard contracts"`

---

### Task 2: Строгие API-контракты и эффективные агрегаты

**Files:**
- Rewrite: `backend/app/dashboard/schemas.py`
- Modify: `backend/app/dashboard/service.py`
- Modify: `backend/app/dashboard/api.py`
- Modify: `backend/tests/test_query_efficiency.py`

**Interfaces:**
- Produces: `DateOption`, `MetaResponse`, `SummaryResponse`, `TimePointResponse`, `DepartmentResponse`, `TopRowResponse`.
- Produces: все dashboard service functions принимают `include_synthetic: bool`.

- [ ] **Step 1: Реализовать Pydantic response models с camelCase aliases**

  Использовать общий `ApiModel` с `ConfigDict(alias_generator=to_camel, populate_by_name=True)`.

- [ ] **Step 2: Добавить `require_snapshot()` и фильтр ImportBatch.is_synthetic**

  Неизвестная или исключённая режимом дата должна поднимать `SnapshotNotFoundError`, отображаемый API как HTTP 404.

- [ ] **Step 3: Объединить четыре KPI в один conditional aggregation query**

  Один `SELECT` возвращает total, overdue, due 1–5 и forecast 1–7; предыдущая дата рассчитывается в том же режиме данных.

- [ ] **Step 4: Переписать timeseries и department breakdown через GROUP BY**

  `get_timeseries` — один grouped query; `get_department_breakdown` — один grouped query без циклических вызовов summary.

- [ ] **Step 5: Запустить API и metric tests**

  Run: `..\.venv\Scripts\python.exe -m pytest tests/test_api.py tests/test_metrics.py tests/test_query_efficiency.py -q`

  Expected: PASS; initial dashboard service workload не более 12 SQL statements.

- [ ] **Step 6: Commit**

  Run: `git commit -am "refactor: type and optimize dashboard API"`

---

### Task 3: Правильная агрегация Top‑15

**Files:**
- Modify: `backend/app/dashboard/service.py`
- Modify: `backend/app/dashboard/schemas.py`
- Modify: `backend/tests/test_api.py`

**Interfaces:**
- `get_top_rows(..., metric)` returns one row per `(department, counterparty)`.
- `TopRowResponse`: `department`, `counterparty`, `overdue_amount`, `days_overdue`.

- [ ] **Step 1: Зафиксировать отсутствие дублей `(department, counterparty)`**

  Добавить assertion уникальности и проверить сортировку amount/days.

- [ ] **Step 2: Подтвердить RED на старой document-level выдаче**

  Run: `..\.venv\Scripts\python.exe -m pytest tests/test_api.py -q`

- [ ] **Step 3: Реализовать общую group-by агрегацию**

  `SUM(overdue_amount)` + `MAX(days_overdue)`, group by department/counterparty; amount сортирует сумму, days сортирует max days и затем сумму.

- [ ] **Step 4: Запустить API tests и сверить Top‑15 вручную SQL-запросом**

  Run: `..\.venv\Scripts\python.exe -m pytest tests/test_api.py -q`

- [ ] **Step 5: Commit**

  Run: `git commit -am "fix: align overdue rankings with assignment"`

---

### Task 4: Реалистичная и безопасная demo-история

**Files:**
- Modify: `backend/app/importer/demo_history.py`
- Modify: `backend/tests/test_demo_history.py`
- Modify: `backend/app/bootstrap.py`

**Interfaces:**
- `seed_demo_history(session, days=7, seed=20260708)` остаётся идемпотентным.
- Синтетический batch содержит только документы, существовавшие на target date.

- [ ] **Step 1: Исключить факты с document_date позже target date**

  `source_fact.document_date and source_fact.document_date > target_date` → skip.

- [ ] **Step 2: Обновить source_row_count фактическим количеством созданных facts**

- [ ] **Step 3: Добавить generator version и очистку только устаревших synthetic batches**

  Использовать source prefix/hash `demo-v2:`; старые `demo:` batches удалять ORM-операцией до генерации.

- [ ] **Step 4: Запустить demo history tests**

  Run: `..\.venv\Scripts\python.exe -m pytest tests/test_demo_history.py -q`

  Expected: PASS, idempotency сохранена, future documents = 0, real snapshot неизменён.

- [ ] **Step 5: Commit**

  Run: `git commit -am "fix: make demo history temporally consistent"`

---

### Task 5: Точное соответствие UI заданию и устойчивые фильтры

**Files:**
- Modify: `frontend/src/types.ts`
- Modify: `frontend/src/api.ts`
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/styles.css`
- Modify: `frontend/src/App.test.tsx`

**Interfaces:**
- `Meta.dates: DateOption[]`, `Meta.latestRealDate: string`.
- Все API methods принимают `includeSynthetic` и `AbortSignal`.
- `TopRow`: department, counterparty, overdueAmount, daysOverdue.

- [ ] **Step 1: Обновить types и API client**

  Query параметр `include_synthetic`; `get()` принимает `signal`; ошибки 404 получают понятное сообщение.

- [ ] **Step 2: Исправить real/demo state machine**

  При выключении demo установить `date = latestRealDate`, скрыть synthetic options, передать false во все API calls; real summary не сравнивать с demo previous date.

- [ ] **Step 3: Отменять устаревшие запросы**

  Каждый effect создаёт `AbortController`; cleanup вызывает `abort()`, а AbortError не переводит экран в error state.

- [ ] **Step 4: Переделать обязательные графики**

  Главный chart: `Line totalDebt`, `Line overdue`, `Line overdueSharePct strokeDasharray="6 4"` на right axis. Comparison: добавить amber `Bar due1To5Days`.

- [ ] **Step 5: Переделать TopTable**

  Обе таблицы показывают `Контрагент · Отдел`, сумму просрочки и дни; отличается только порядок колонок и сортировка.

- [ ] **Step 6: Добавить updating и empty states**

  Во время фильтрации показывать ненавязчивый overlay/indicator поверх старых данных; при пустом ответе — явный StatePanel.

- [ ] **Step 7: Усилить accessibility и responsive**

  `figure role="img" aria-label`, screen-reader summary для charts, table scroll hint, `body { min-width: 0 }`, page-level overflow отсутствует на 320px.

- [ ] **Step 8: Запустить frontend tests и production build**

  Run: `npm test -- --run`

  Run: `npm run build`

  Expected: PASS; обязательные labels/columns присутствуют; TypeScript clean.

- [ ] **Step 9: Commit**

  Run: `git commit -am "fix: align dashboard UI with assignment"`

---

### Task 6: PostgreSQL/Docker и документация

**Files:**
- Modify: `README.md`
- Modify: `docs/ARCHITECTURE.md`
- Modify: `docs/AI_USAGE.md` only if workflow changed materially
- Modify: `docker-compose.yml` only if smoke-test finds a defect

**Interfaces:**
- `docker compose up --build` imports, seeds and serves UI/API without manual steps.

- [ ] **Step 1: Полностью пересоздать Docker volume и запустить compose**

  Run: `docker compose down -v`

  Run: `docker compose up --build -d`

- [ ] **Step 2: Проверить health, PostgreSQL rows и API totals**

  Expected: services healthy; real facts = 946; total debt = 86846551.83; overdue = 9239152.46.

- [ ] **Step 3: Обновить README/API/architecture по фактическим контрактам**

- [ ] **Step 4: Commit**

  Run: `git commit -am "docs: refresh verified submission handoff"`

---

### Task 7: Финальная browser QA, self-review и submission

**Files:**
- Replace: `docs/screenshots/dashboard-desktop-overview.png`
- Replace: `docs/screenshots/dashboard-mobile.png`
- Modify: `docs/design/FIDELITY_LEDGER.md`
- Create: `docs/PRE_SUBMISSION_CHECKLIST.md`

**Interfaces:**
- Итоговый ZIP содержит только tracked sources/assets and no `.git`, `.venv`, `node_modules`, DB or build artifacts.

- [ ] **Step 1: Провести desktop 1440×1000 flow**

  Проверить default real snapshot, demo disclosure, date/department filters, real/demo switch, required charts, detail and both Top‑15.

- [ ] **Step 2: Провести mobile 390×844 и 320px overflow check**

- [ ] **Step 3: Проверить browser console**

  Expected: 0 errors/warnings.

- [ ] **Step 4: Повторить code-review checklist**

  Проверить spec coverage, invalid date, stale requests, SQL count, synthetic integrity, API OpenAPI schemas, responsive/accessibility limits.

- [ ] **Step 5: Запустить полную verification matrix**

  Run: `..\.venv\Scripts\python.exe -m pytest -q`

  Run: `npm test -- --run`

  Run: `npm run build`

  Run: `npm audit --audit-level=high`

  Run: `docker compose config --quiet`

  Run: `git diff --check`

- [ ] **Step 6: Обновить screenshots/checklist и создать clean archive**

  Run: `git archive --format=zip --prefix=debt-dashboard-test-task/ HEAD`

- [ ] **Step 7: Проверить архив и Git state**

  Expected: required files present; forbidden entries = 0; worktree clean.

- [ ] **Step 8: Commit**

  Run: `git commit -am "test: complete pre-submission verification"`

## Self-Review

- Spec coverage: каждый обязательный блок DOCX покрыт Tasks 1, 3 и 5; данные/сходимость — Tasks 1, 4, 6; сдача/документация — Tasks 6–7.
- Placeholder scan: план не содержит TBD/TODO/implement later.
- Type consistency: backend `TopRowResponse` и frontend `TopRow` используют одинаковые department/counterparty/overdueAmount/daysOverdue; `include_synthetic` API соответствует `includeSynthetic` client argument.
