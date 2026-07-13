import type { Department, Meta, Summary, TimePoint, TopRow } from "./types"

async function get<T>(
  path: string,
  params?: Record<string, string | number | boolean | undefined>,
  signal?: AbortSignal,
): Promise<T> {
  const query = new URLSearchParams()
  Object.entries(params ?? {}).forEach(([key, value]) => value !== undefined && query.set(key, String(value)))
  const response = await fetch(`${path}${query.size ? `?${query}` : ""}`, { signal })
  if (!response.ok) throw new Error(`API ${response.status}`)
  return response.json() as Promise<T>
}

export const api = {
  meta: (signal?: AbortSignal) => get<Meta>("/api/meta", undefined, signal),
  summary: (date: string, department: string | undefined, includeSynthetic: boolean, signal?: AbortSignal) =>
    get<Summary>("/api/summary", { date, department, include_synthetic: includeSynthetic }, signal),
  timeseries: (date: string, department: string | undefined, includeSynthetic: boolean, signal?: AbortSignal) =>
    get<TimePoint[]>("/api/timeseries", { date, department, include_synthetic: includeSynthetic }, signal),
  departments: (date: string, includeSynthetic: boolean, signal?: AbortSignal) =>
    get<Department[]>("/api/departments", { date, include_synthetic: includeSynthetic }, signal),
  top: (date: string, metric: "amount" | "days", department: string | undefined, includeSynthetic: boolean, signal?: AbortSignal) =>
    get<TopRow[]>("/api/top", { date, metric, department, limit: 15, include_synthetic: includeSynthetic }, signal),
}
