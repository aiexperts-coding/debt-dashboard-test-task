export type Meta = { latestDate: string; dates: string[]; departments: string[] }

export type Summary = {
  snapshotDate: string
  previousSnapshotDate: string | null
  totalDebt: number
  overdue: number
  overdueSharePct: number
  due1To5Days: number
  forecast7Days: number
  totalDebtDelta: number | null
  overdueDelta: number | null
  due1To5DaysDelta: number | null
  forecast7DaysDelta: number | null
}

export type TimePoint = { date: string; totalDebt: number; overdue: number; overdueSharePct: number }
export type Department = {
  department: string
  totalDebt: number
  overdue: number
  overdueSharePct: number
  due1To5Days: number
  forecast7Days: number
  status: "normal" | "warning" | "critical"
}
export type TopRow = { name: string; document: string | null; totalDebt: number; overdue: number; daysOverdue: number | null }
