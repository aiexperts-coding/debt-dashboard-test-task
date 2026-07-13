import { useEffect, useMemo, useState } from "react"
import { Building2, CalendarDays, Clock3, Database, History, TrendingUp, TriangleAlert, WalletCards } from "lucide-react"
import {
  Bar, BarChart, CartesianGrid, Cell, ComposedChart, Legend, Line, LineChart,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts"

import { api } from "./api"
import type { Department, Meta, Summary, TimePoint, TopRow } from "./types"
import "./styles.css"

const RUB = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 })
const DECIMAL = new Intl.NumberFormat("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 })
const COLORS = ["#1769e8", "#0fa6a6", "#7c5ce7", "#f59e0b"]

function money(value: number) { return `${RUB.format(value)} ₽` }
function shortMoney(value: number) {
  if (Math.abs(value) >= 1_000_000) return `${DECIMAL.format(value / 1_000_000)} млн ₽`
  return money(value)
}
function axisMoney(value: number) { return `${Math.round(value / 1_000_000)} млн` }
function shortDate(value: string) { return new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "short" }).format(new Date(`${value}T00:00:00`)) }
function longDate(value: string) { return new Intl.DateTimeFormat("ru-RU", { day: "2-digit", month: "long", year: "numeric" }).format(new Date(`${value}T00:00:00`)) }

function Delta({ value }: { value: number | null }) {
  if (value === null) return <span className="delta muted">нет предыдущего среза</span>
  const positive = value > 0
  return <span className={`delta ${positive ? "up" : value < 0 ? "down" : "muted"}`}>{positive ? "↑" : value < 0 ? "↓" : "→"} {shortMoney(Math.abs(value))} к пред. дню</span>
}

function KpiCard({ title, value, delta, tone, icon, ratio }: { title: string; value: number; delta: number | null; tone: string; icon: React.ReactNode; ratio?: number }) {
  return <article className={`kpi-card ${tone}`}>
    <div className="kpi-head"><span className="kpi-icon">{icon}</span><span>{title}</span>{ratio !== undefined && <span className="ratio">{DECIMAL.format(ratio)}%</span>}</div>
    <strong>{shortMoney(value)}</strong>
    <Delta value={delta} />
  </article>
}

function Panel({ title, subtitle, children, wide = false }: { title: string; subtitle?: string; children: React.ReactNode; wide?: boolean }) {
  return <section className={`panel ${wide ? "wide" : ""}`}><header><h2>{title}</h2>{subtitle && <p>{subtitle}</p>}</header>{children}</section>
}

const tooltipStyle = { border: "1px solid #dce3ee", borderRadius: 7, boxShadow: "0 8px 22px rgba(16,35,72,.1)", fontSize: 12 }

function TrendChart({ data }: { data: TimePoint[] }) {
  if (!data.length) return <EmptyState text="Для выбранных фильтров нет данных по динамике" />
  return <div className="chart main-chart" role="img" aria-label="График динамики: две линии общей и просроченной задолженности, пунктирная линия доли просрочки на правой шкале"><ResponsiveContainer width="100%" height="100%"><ComposedChart data={data} margin={{ top: 10, right: 20, left: 8, bottom: 4 }}>
    <CartesianGrid stroke="#e9eef5" vertical={false} />
    <XAxis dataKey="date" tickFormatter={shortDate} tick={{ fontSize: 11, fill: "#61708a" }} axisLine={false} tickLine={false} />
    <YAxis yAxisId="money" tickFormatter={axisMoney} tick={{ fontSize: 11, fill: "#61708a" }} axisLine={false} tickLine={false} width={52} />
    <YAxis yAxisId="ratio" orientation="right" tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11, fill: "#61708a" }} axisLine={false} tickLine={false} width={38} />
    <Tooltip contentStyle={tooltipStyle} formatter={(value, name) => name === "Доля просрочки" ? `${DECIMAL.format(Number(value))}%` : money(Number(value))} labelFormatter={(label) => longDate(String(label))} />
    <Legend wrapperStyle={{ fontSize: 12, paddingTop: 12 }} />
    <Line yAxisId="money" type="monotone" dataKey="totalDebt" name="Общая ДЗ" stroke="#1769e8" strokeWidth={2.5} dot={{ r: 3, fill: "#fff" }} />
    <Line yAxisId="money" type="monotone" dataKey="overdue" name="Просроченная" stroke="#f04444" strokeWidth={2.5} dot={{ r: 3, fill: "#fff" }} />
    <Line yAxisId="ratio" type="monotone" dataKey="overdueSharePct" name="Доля просрочки" stroke="#102348" strokeDasharray="6 5" strokeWidth={2.2} dot={{ r: 3, fill: "#fff" }} />
  </ComposedChart></ResponsiveContainer></div>
}

function EmptyState({ text }: { text: string }) {
  return <div className="empty-state"><Database size={21} /><span>{text}</span></div>
}

function MultiDepartmentChart({ series, metric }: { series: Record<string, TimePoint[]>; metric: "totalDebt" | "overdue" }) {
  const names = Object.keys(series)
  const dates = series[names[0]]?.map((point) => point.date) ?? []
  const data = dates.map((date, i) => ({ date, ...Object.fromEntries(names.map((name) => [name, series[name][i]?.[metric] ?? 0])) }))
  return <div className="chart small-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={data} margin={{ top: 8, right: 12, left: 2, bottom: 2 }}>
    <CartesianGrid stroke="#e9eef5" vertical={false} /><XAxis dataKey="date" tickFormatter={shortDate} tick={{ fontSize: 11, fill: "#61708a" }} axisLine={false} tickLine={false} />
    <YAxis tickFormatter={axisMoney} tick={{ fontSize: 11, fill: "#61708a" }} axisLine={false} tickLine={false} width={48} />
    <Tooltip contentStyle={tooltipStyle} formatter={(v) => money(Number(v))} labelFormatter={(label) => longDate(String(label))} /><Legend wrapperStyle={{ fontSize: 11 }} />
    {names.map((name, i) => <Line key={name} type="monotone" dataKey={name} stroke={COLORS[i % COLORS.length]} strokeWidth={2.2} dot={{ r: 2.5 }} />)}
  </LineChart></ResponsiveContainer></div>
}

function Status({ value }: { value: Department["status"] }) {
  const labels = { normal: "Норма", warning: "Внимание", critical: "Критично" }
  return <span className={`status ${value}`}>{labels[value]}</span>
}

function DepartmentTable({ rows }: { rows: Department[] }) {
  return <div className="table-wrap"><table><thead><tr><th>Подразделение</th><th>Общая ДЗ</th><th>Просрочено</th><th>Доля</th><th>1–5 дней</th><th>7 дней</th><th>Статус</th></tr></thead><tbody>
    {rows.map((row) => <tr key={row.department}><td><strong>{row.department}</strong></td><td>{money(row.totalDebt)}</td><td className="danger-text">{money(row.overdue)}</td><td>{DECIMAL.format(row.overdueSharePct)}%</td><td>{money(row.due1To5Days)}</td><td>{money(row.forecast7Days)}</td><td><Status value={row.status} /></td></tr>)}
  </tbody><tfoot><tr><th>Итого</th><th>{money(rows.reduce((s, r) => s + r.totalDebt, 0))}</th><th>{money(rows.reduce((s, r) => s + r.overdue, 0))}</th><th colSpan={4}></th></tr></tfoot></table></div>
}

function TopTable({ rows, mode }: { rows: TopRow[]; mode: "amount" | "days" }) {
  if (!rows.length) return <EmptyState text="Нет просроченной задолженности" />
  return <div className="table-wrap top-table"><table><thead><tr><th>№</th><th>Контрагент · Отдел</th>{mode === "amount" ? <><th>Сумма просрочки</th><th>Дней</th></> : <><th>Дней</th><th>Сумма просрочки</th></>}</tr></thead><tbody>
    {rows.map((row, i) => <tr key={`${row.department}-${row.counterparty}`}><td className="rank">{i + 1}</td><td className="counterparty-cell" title={`${row.counterparty} · ${row.department}`}><strong>{row.counterparty}</strong><small>{row.department}</small></td>{mode === "amount" ? <><td className="danger-text">{money(row.overdueAmount)}</td><td className="days">{row.daysOverdue}</td></> : <><td className="days">{row.daysOverdue}</td><td className="danger-text">{money(row.overdueAmount)}</td></>}</tr>)}
  </tbody></table></div>
}

export default function App() {
  const [meta, setMeta] = useState<Meta | null>(null)
  const [date, setDate] = useState("")
  const [department, setDepartment] = useState("")
  const [demo, setDemo] = useState(true)
  const [summary, setSummary] = useState<Summary | null>(null)
  const [trend, setTrend] = useState<TimePoint[]>([])
  const [departments, setDepartments] = useState<Department[]>([])
  const [departmentSeries, setDepartmentSeries] = useState<Record<string, TimePoint[]>>({})
  const [topAmount, setTopAmount] = useState<TopRow[]>([])
  const [topDays, setTopDays] = useState<TopRow[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  useEffect(() => {
    const controller = new AbortController()
    api.meta(controller.signal)
      .then((value) => { setMeta(value); setDate(value.latestDate) })
      .catch((requestError) => {
        if (requestError instanceof DOMException && requestError.name === "AbortError") return
        setError("Не удалось получить список срезов")
      })
      .finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [])
  useEffect(() => {
    if (!date || !meta) return
    const controller = new AbortController()
    setLoading(true); setError("")
    const selectedDepartment = department || undefined
    Promise.all([
      api.summary(date, selectedDepartment, demo, controller.signal),
      api.timeseries(date, selectedDepartment, demo, controller.signal),
      api.departments(date, demo, controller.signal),
      api.top(date, "amount", selectedDepartment, demo, controller.signal),
      api.top(date, "days", selectedDepartment, demo, controller.signal),
      ...meta.departments.map((name) => api.timeseries(date, name, demo, controller.signal)),
    ]).then(([nextSummary, nextTrend, nextDepartments, nextTopAmount, nextTopDays, ...series]) => {
      if (controller.signal.aborted) return
      setSummary(nextSummary as Summary); setTrend(nextTrend as TimePoint[]); setDepartments(nextDepartments as Department[])
      setTopAmount(nextTopAmount as TopRow[]); setTopDays(nextTopDays as TopRow[])
      setDepartmentSeries(Object.fromEntries(meta.departments.map((name, i) => [name, series[i] as TimePoint[]])))
    }).catch((requestError) => {
      if (requestError instanceof DOMException && requestError.name === "AbortError") return
      setError("Данные не загрузились. Проверьте, запущен ли backend.")
    }).finally(() => { if (!controller.signal.aborted) setLoading(false) })
    return () => controller.abort()
  }, [date, department, demo, meta])

  const dateOptions = useMemo(
    () => meta?.dates.filter((item) => demo || !item.isSynthetic) ?? [],
    [demo, meta],
  )

  function toggleDemo() {
    const nextDemo = !demo
    setDemo(nextDemo)
    if (!nextDemo && meta && meta.dates.find((item) => item.date === date)?.isSynthetic) {
      setDate(meta.latestRealDate)
    }
  }

  if (!meta && loading) return <main className="state-page"><Database size={26} /><p>Загрузка данных…</p></main>
  if (error && !summary) return <main className="state-page error"><TriangleAlert size={26} /><p>{error}</p><button onClick={() => location.reload()}>Повторить</button></main>
  if (!meta || !summary) return null

  return <div className="app-shell">
    <header className="dashboard-header"><div className="title-block"><div className="source-icon"><Database size={21} /></div><div><h1>Дебиторская задолженность</h1><p>Срез на {longDate(date)} · источник: выгрузки 1С</p></div></div>
      <div className="controls"><label><span><CalendarDays size={14} /> Дата среза</span><select aria-label="Дата среза" value={date} onChange={(e) => setDate(e.target.value)}>{dateOptions.map((item) => <option key={item.date} value={item.date}>{longDate(item.date)}{item.isSynthetic ? " · демо" : " · факт"}</option>)}</select></label>
      <label><span><Building2 size={14} /> Подразделение</span><select aria-label="Подразделение" value={department} onChange={(e) => setDepartment(e.target.value)}><option value="">Все отделы</option>{meta.departments.map((name) => <option key={name}>{name}</option>)}</select></label>
      <button className={`demo-toggle ${demo ? "active" : ""}`} onClick={toggleDemo} aria-pressed={demo}><History size={15} /><span>{demo ? "Демо-история" : "Только реальные данные"}</span></button></div>
    </header>

    {error && <div className="inline-error">{error}</div>}
    <main aria-busy={loading}>
      {loading && <div className="refresh-state" role="status">Обновляем данные…</div>}
      <section className="kpi-grid">
        <KpiCard title="Общая ДЗ" value={summary.totalDebt} delta={summary.totalDebtDelta} tone="blue" icon={<WalletCards size={20} />} />
        <KpiCard title="Просроченная" value={summary.overdue} delta={summary.overdueDelta} tone="red" icon={<TriangleAlert size={20} />} ratio={summary.overdueSharePct} />
        <KpiCard title="В подходе 1–5 дней" value={summary.due1To5Days} delta={summary.due1To5DaysDelta} tone="amber" icon={<Clock3 size={20} />} />
        <KpiCard title="Прогноз на 7 дней" value={summary.forecast7Days} delta={summary.forecast7DaysDelta} tone="teal" icon={<TrendingUp size={20} />} />
      </section>

      <Panel title="Динамика задолженности" subtitle={demo ? "Демонстрационная история отмечена и не подменяет фактический срез" : "Показан только фактический срез"} wide><TrendChart data={trend} /></Panel>
      <div className="two-column">
        <Panel title="Общая ДЗ по отделам" subtitle="Изменение портфеля по подразделениям"><MultiDepartmentChart series={departmentSeries} metric="totalDebt" /></Panel>
        <Panel title="Просроченная ДЗ по отделам" subtitle="Динамика проблемной задолженности"><MultiDepartmentChart series={departmentSeries} metric="overdue" /></Panel>
      </div>
      <Panel title="Сравнение отделов на выбранную дату" subtitle="Общая, просроченная и задолженность в подходе 1–5 дней" wide><div className="chart bar-chart" role="img" aria-label="Столбчатая диаграмма: Общая ДЗ, Просроченная, В подходе 1–5 дней"><ResponsiveContainer width="100%" height="100%"><BarChart data={departments} margin={{ top: 8, right: 14, left: 8, bottom: 4 }}><CartesianGrid stroke="#e9eef5" vertical={false} /><XAxis dataKey="department" tick={{ fontSize: 11, fill: "#61708a" }} axisLine={false} tickLine={false} /><YAxis tickFormatter={axisMoney} tick={{ fontSize: 11, fill: "#61708a" }} axisLine={false} tickLine={false} width={52} /><Tooltip contentStyle={tooltipStyle} formatter={(v) => money(Number(v))} /><Legend wrapperStyle={{ fontSize: 12 }} /><Bar dataKey="totalDebt" name="Общая ДЗ" fill="#1769e8" radius={[3, 3, 0, 0]} /><Bar dataKey="overdue" name="Просроченная" fill="#f04444" radius={[3, 3, 0, 0]}>{departments.map((row) => <Cell key={row.department} fill={row.status === "critical" ? "#f04444" : "#ef6b57"} />)}</Bar><Bar dataKey="due1To5Days" name="В подходе 1–5 дней" fill="#f59e0b" radius={[3, 3, 0, 0]} /></BarChart></ResponsiveContainer></div></Panel>
      <Panel title="Детализация по подразделениям" subtitle="Статус рассчитан по доле просрочки: до 10% — норма, 10–20% — внимание, от 20% — критично" wide><DepartmentTable rows={departments} /></Panel>
      <div className="two-column tables-row"><Panel title="Топ-15 по сумме просрочки" subtitle="Агрегация по контрагенту и отделу"><TopTable rows={topAmount} mode="amount" /></Panel><Panel title="Топ-15 по сроку просрочки" subtitle="Контрагенты с максимальным числом дней"><TopTable rows={topDays} mode="days" /></Panel></div>
    </main>
    <footer><span><Database size={14} /> Данные загружены из БД</span><span>Реальный срез: {longDate(meta.latestRealDate)}</span>{demo && <span className="demo-label"><History size={14} /> Демо-история включена</span>}</footer>
  </div>
}
