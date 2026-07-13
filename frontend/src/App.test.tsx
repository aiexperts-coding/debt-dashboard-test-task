import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { afterEach, expect, test, vi } from "vitest"

import App from "./App"

const departments = ["Отдел дистрибьюции", "Отдел комплектации"]

const responses: Record<string, unknown> = {
  "/api/meta": {
    latestDate: "2026-07-08",
    latestRealDate: "2026-07-08",
    dates: [
      { date: "2026-07-07", isSynthetic: true },
      { date: "2026-07-08", isSynthetic: false },
    ],
    departments,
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
    { department: departments[0], totalDebt: 75646461.33, overdue: 6693910.09, overdueSharePct: 8.85, due1To5Days: 4000000, forecast7Days: 8000000, status: "normal" },
    { department: departments[1], totalDebt: 11200090.5, overdue: 2545242.37, overdueSharePct: 22.73, due1To5Days: 1581509.16, forecast7Days: 3599056.39, status: "critical" },
  ],
  "/api/top": Array.from({ length: 15 }, (_, i) => ({
    department: departments[i % 2],
    counterparty: `Контрагент ${i + 1}`,
    overdueAmount: 500000 - i * 10000,
    daysOverdue: 30 - i,
  })),
}

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

function mockApi() {
  vi.stubGlobal("fetch", vi.fn(async (input: RequestInfo | URL) => {
    const path = new URL(String(input), "http://localhost").pathname
    return { ok: true, json: async () => responses[path] } as Response
  }))
}

test("renders every required dashboard block and exact top-table columns", async () => {
  mockApi()
  render(<App />)

  expect(screen.getByText("Загрузка данных…")).toBeInTheDocument()
  await waitFor(() => expect(screen.getByText("Дебиторская задолженность")).toBeInTheDocument())

  expect(screen.getByText("86,85 млн ₽")).toBeInTheDocument()
  expect(screen.getByText("10,64%")).toBeInTheDocument()
  expect(screen.getByRole("img", { name: /общая ДЗ.*просроченная.*в подходе 1–5 дней/i })).toBeInTheDocument()
  expect(screen.getByText("Критично")).toBeInTheDocument()
  expect(screen.getAllByText("Сумма просрочки")).toHaveLength(2)
  expect(screen.getAllByText("Дней")).toHaveLength(2)
  expect(screen.getAllByText("Контрагент · Отдел")).toHaveLength(2)
  expect(screen.getByRole("img", { name: /две линии.*пунктирная линия/i })).toBeInTheDocument()
})

test("real-only mode switches from a synthetic date to the latest real snapshot", async () => {
  mockApi()
  render(<App />)
  await waitFor(() => expect(screen.getByText("Дебиторская задолженность")).toBeInTheDocument())

  fireEvent.change(screen.getByLabelText("Дата среза"), { target: { value: "2026-07-07" } })
  fireEvent.click(screen.getByRole("button", { name: "Демо-история" }))

  await waitFor(() => expect(screen.getByLabelText("Дата среза")).toHaveValue("2026-07-08"))
  expect(screen.getByRole("button", { name: "Только реальные данные" })).toHaveAttribute("aria-pressed", "false")

  const fetchMock = vi.mocked(fetch)
  await waitFor(() => expect(fetchMock.mock.calls.some(([url]) => String(url).includes("include_synthetic=false"))).toBe(true))
})
