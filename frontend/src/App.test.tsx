import { render, screen, waitFor } from "@testing-library/react"
import { afterEach, expect, test, vi } from "vitest"

import App from "./App"

const responses: Record<string, unknown> = {
  "/api/meta": {
    latestDate: "2026-07-08",
    dates: ["2026-07-07", "2026-07-08"],
    departments: ["Отдел дистрибьюции", "Отдел комплектации"],
  },
  "/api/summary": {
    snapshotDate: "2026-07-08",
    previousSnapshotDate: "2026-07-07",
    totalDebt: 86846551.83,
    overdue: 9239152.46,
    overdueSharePct: 10.64,
    due1To5Days: 5581509.16,
    forecast7Days: 11599056.39,
    totalDebtDelta: 120000,
    overdueDelta: -50000,
    due1To5DaysDelta: 10000,
    forecast7DaysDelta: 25000,
  },
  "/api/timeseries": [
    { date: "2026-07-07", totalDebt: 86000000, overdue: 9300000, overdueSharePct: 10.81 },
    { date: "2026-07-08", totalDebt: 86846551.83, overdue: 9239152.46, overdueSharePct: 10.64 },
  ],
  "/api/departments": [
    { department: "Отдел дистрибьюции", totalDebt: 75646461.33, overdue: 6693910.09, overdueSharePct: 8.85, due1To5Days: 4000000, forecast7Days: 8000000, status: "normal" },
    { department: "Отдел комплектации", totalDebt: 11200090.5, overdue: 2545242.37, overdueSharePct: 22.73, due1To5Days: 1581509.16, forecast7Days: 3599056.39, status: "critical" },
  ],
  "/api/top": Array.from({ length: 15 }, (_, i) => ({ name: `Контрагент ${i + 1}`, document: null, totalDebt: 1000000 - i * 10000, overdue: 500000 - i * 10000, daysOverdue: 30 - i })),
}

afterEach(() => vi.restoreAllMocks())

test("renders the decision dashboard from API data", async () => {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const path = new URL(String(input), "http://localhost").pathname
    return { ok: true, json: async () => responses[path] } as Response
  }))

  render(<App />)

  expect(screen.getByText("Загрузка данных…")).toBeInTheDocument()
  await waitFor(() => expect(screen.getByText("Дебиторская задолженность")).toBeInTheDocument())
  expect(screen.getByText("86,85 млн ₽")).toBeInTheDocument()
  expect(screen.getByText("10,64%")).toBeInTheDocument()
  expect(screen.getAllByText("Отдел комплектации").length).toBeGreaterThan(0)
  expect(screen.getByText("Критично")).toBeInTheDocument()
})
