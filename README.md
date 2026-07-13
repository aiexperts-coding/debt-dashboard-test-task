# Дашборд дебиторской задолженности

[![Проверка проекта](https://github.com/aiexperts-coding/debt-dashboard-test-task/actions/workflows/ci.yml/badge.svg)](https://github.com/aiexperts-coding/debt-dashboard-test-task/actions/workflows/ci.yml)

Веб-дашборд по двум иерархическим XLSX-выгрузкам 1С. Парсер восстанавливает структуру отчётов по отступам, сохраняет документы в реляционную SQLite-БД и сверяет суммы с исходными файлами. Frontend получает показатели только через FastAPI и не читает Excel «на лету».

## Быстрый запуск без Docker

Нужны Python 3.12+ и Node.js 20+. Из корня проекта выполните:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

При первом запуске скрипт автоматически:

1. создаст `.venv` и установит Python/npm-зависимости;
2. применит Alembic-миграцию к SQLite;
3. импортирует обе XLSX-выгрузки и создаст явно помеченную demo-историю;
4. запустит FastAPI и React/Vite.

После запуска:

- dashboard: [http://localhost:5173](http://localhost:5173)
- API и типизированный OpenAPI: [http://localhost:8000/docs](http://localhost:8000/docs)
- health-check: [http://localhost:8000/api/health](http://localhost:8000/api/health)

Остановка обоих сервисов: `Ctrl+C` в окне запуска.

## Скриншоты

![Desktop dashboard](docs/screenshots/dashboard-desktop-overview.jpg)

Mobile-версия: [docs/screenshots/dashboard-mobile.jpg](docs/screenshots/dashboard-mobile.jpg). Решения по визуальной системе: [docs/design/DESIGN_SYSTEM.md](docs/design/DESIGN_SYSTEM.md).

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
- реляционная схема со `snapshot_date`, источником, SHA-256 и признаком `is_synthetic`;
- точные денежные расчёты через `Decimal` / `NUMERIC(18,2)`;
- SQLite и Alembic, идемпотентный импорт двух исходных файлов;
- семь детерминированных demo-срезов без документов, которые ещё не существовали на дату среза;
- четыре KPI и дельты к ближайшему предыдущему доступному срезу;
- обязательный график: две линии ДЗ + пунктир доли просрочки на второй оси;
- две мультилинейные динамики по отделам;
- сравнение отделов по общей, просроченной и ожидаемой в 1–5 дней ДЗ;
- детализация по отделам со статусами и итоговой строкой;
- два Top-15, агрегированные по паре «отдел + контрагент»;
- фильтры даты/подразделения и честное переключение demo/real на уровне API;
- отмена устаревших запросов, loading/error/empty states, адаптивная вёрстка;
- типизированные Pydantic-контракты и групповые SQL-агрегации без N+1.

## Формулы

- `Общая ДЗ = SUM(debt_total)`
- `Просроченная = SUM(overdue_amount)`
- `% просрочки = Просроченная / Общая ДЗ × 100%`
- `В подходе 1–5 дней = SUM(debt_total)`, где `snapshot_date < planned_due_date <= snapshot_date + 5`
- `Прогноз 7 дней = SUM(debt_total)`, где `snapshot_date < planned_due_date <= snapshot_date + 7`

Статусы: `<10%` — норма, `10–<20%` — внимание, `>=20%` — критично.

## Архитектура

```text
XLSX 1С → parser + reconciliation → SQLite → FastAPI → React dashboard
                         └────────→ automated tests
```

XLSX используется только как входной формат. После импорта все KPI, графики и таблицы строятся SQL-запросами из БД. Подробнее: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Описание применения AI-агентов и ключевых запросов: [docs/AI_USAGE.md](docs/AI_USAGE.md). Финальные результаты тестов, browser QA и известные ограничения: [docs/QA_REPORT.md](docs/QA_REPORT.md).

## Раздельная установка и запуск

Установка/миграция/импорт:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

Backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Frontend в другом окне:

```powershell
npm --prefix frontend run dev
```

Конфигурация по умолчанию не требует `.env`. При необходимости значения можно переопределить по примеру [.env.example](.env.example).

## Проверка

Полный набор одной командой:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\verify.ps1
```

Он запускает:

- `26` backend-тестов;
- `2` frontend component/integration-теста;
- TypeScript-проверку и production build.

## Структура

```text
backend/            FastAPI, parser, SQLAlchemy, Alembic, tests
frontend/           React, TypeScript, Recharts, Vitest
data/input/         исходные XLSX под безопасными ASCII-именами
scripts/            setup, start и полная проверка для Windows
docs/               архитектура, AI usage, дизайн, скриншоты
```

## Как добавить следующий ежедневный срез

```powershell
.\.venv\Scripts\python.exe -m app.importer.cli path\to\new-report.xlsx
```

Дата берётся из строки `Дата отчета: DD.MM.YYYY`. Повторный импорт того же файла не создаёт дубликаты.
