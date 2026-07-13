# Дашборд дебиторской задолженности

Готовое тестовое задание: две иерархические XLSX-выгрузки 1С импортируются в PostgreSQL, сверяются с контрольными итогами и отображаются в интерактивном web-дашборде. Frontend не читает Excel и получает все показатели из БД через FastAPI.

## Быстрый запуск

Требуется Docker Desktop.

```bash
docker compose up --build
```

После запуска:

- dashboard: [http://localhost:5173](http://localhost:5173)
- API: [http://localhost:8000/docs](http://localhost:8000/docs)
- health-check: [http://localhost:8000/api/health](http://localhost:8000/api/health)

## Скриншоты

![Desktop dashboard](docs/screenshots/dashboard-desktop-overview.png)

Mobile-версия: [docs/screenshots/dashboard-mobile.png](docs/screenshots/dashboard-mobile.png). Сравнение реализации с концепцией: [docs/design/FIDELITY_LEDGER.md](docs/design/FIDELITY_LEDGER.md).

Первый запуск применяет Alembic-миграцию, идемпотентно импортирует оба файла и создаёт явно маркированную demo-историю. Остановка: `docker compose down`. Полный сброс локальной БД: `docker compose down -v`.

## Контрольные результаты реального среза 08.07.2026

| Показатель | Значение |
|---|---:|
| Листовых документов | 946 |
| Общая ДЗ | 86 846 551,83 ₽ |
| Просроченная ДЗ | 9 239 152,46 ₽ |
| Доля просрочки | 10,64% |
| В подходе 1–5 дней | 5 581 509,16 ₽ |
| Прогноз на 7 дней | 11 599 056,39 ₽ |

Сверка листовых строк с четырьмя итогами каждого XLSX — реализация, общая ДЗ, просрочка и наш долг — проходит с расхождением `0,00 ₽`.

## Что реализовано

- parser дерева переменной глубины по `indent` и merged cells;
- точные денежные расчёты через `Decimal` / `NUMERIC(18,2)`;
- PostgreSQL, Alembic и идемпотентный импорт по SHA-256;
- ежедневные снимки через `snapshot_date`;
- семь детерминированных demo-срезов с `is_synthetic = true`;
- четыре KPI и дельты к ближайшему предыдущему срезу;
- общий график ДЗ/просрочки/доли, две динамики по отделам и сравнение на дату;
- детализация подразделений со статусами и итоговой строкой;
- Top‑15 по сумме и по дням просрочки;
- фильтры даты и подразделения, явный переключатель demo-истории;
- loading/error states, адаптивная вёрстка, desktop/mobile QA;
- backend tests, frontend component test, production build и Docker Compose.

## Формулы

- `Общая ДЗ = SUM(debt_total)`
- `Просроченная = SUM(overdue_amount)`
- `Доля = Просроченная / Общая ДЗ × 100%`
- `1–5 дней = SUM(debt_total)`, где `snapshot_date < planned_due_date <= snapshot_date + 5`
- `7 дней = SUM(debt_total)`, где `snapshot_date < planned_due_date <= snapshot_date + 7`
- Дельта сравнивается с ближайшим предыдущим доступным срезом.

Статусы: `<10%` — норма, `10–<20%` — внимание, `>=20%` — критично.

## Архитектура

```text
XLSX 1С → parser + reconciliation → PostgreSQL → FastAPI → React dashboard
                         └────────→ automated tests
```

Подробности: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Использование AI и ключевые запросы: [docs/AI_USAGE.md](docs/AI_USAGE.md). Система дизайна: [docs/design/DESIGN_SYSTEM.md](docs/design/DESIGN_SYSTEM.md).

## Локальная разработка без Docker

Backend (Python 3.12):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e "backend[dev]"
$env:DATABASE_URL="sqlite+pysqlite:///./backend/debt_dashboard.db"
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
$env:DATA_DIR="data/input"
.\.venv\Scripts\python.exe -m app.bootstrap
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Frontend в другом окне:

```powershell
npm --prefix frontend install
npm --prefix frontend run dev
```

## Проверка

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -q
npm --prefix frontend test -- --run
npm --prefix frontend run build
docker compose config
```

## Структура

```text
backend/            FastAPI, parser, SQLAlchemy, Alembic, tests
frontend/           React, TypeScript, Recharts, component test
data/input/         исходные XLSX под безопасными ASCII-именами
docs/               архитектура, AI usage, дизайн, скриншоты
docker-compose.yml  PostgreSQL + backend + nginx frontend
```

## Как добавить следующий ежедневный срез

Положить новую выгрузку в доступный каталог и выполнить:

```powershell
.\.venv\Scripts\python.exe -m app.importer.cli path\to\new-report.xlsx
```

Дата берётся из строки `Дата отчета: DD.MM.YYYY`. Повторный импорт того же файла не создаёт дубликаты.
