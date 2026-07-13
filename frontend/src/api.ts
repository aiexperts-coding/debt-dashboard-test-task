import type { Department, Meta, Summary, TimePoint, TopRow } from "./types"

async function get<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
  const query = new URLSearchParams()
  Object.entries(params ?? {}).forEach(([key, value]) => value !== undefined && query.set(key, String(value)))
  const response = await fetch(`${path}${query.size ? `?${query}` : ""}`)
  if (!response.ok) throw new Error(`API ${response.status}`)
  return response.json() as Promise<T>
}

export const api = {
  meta: () => get<Meta>("/api/meta"),
  summary: (date: string, department?: string) => get<Summary>("/api/summary", { date, department }),
  timeseries: (date: string, department?: string) => get<TimePoint[]>("/api/timeseries", { date, department }),
  departments: (date: string) => get<Department[]>("/api/departments", { date }),
  top: (date: string, metric: "amount" | "days", department?: string) =>
    get<TopRow[]>("/api/top", { date, metric, department, limit: 15 }),
}
