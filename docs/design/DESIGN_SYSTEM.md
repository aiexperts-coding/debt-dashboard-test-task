# Dashboard Design System

Reference: `docs/design/dashboard-concept.png`.

## Visual direction

- Product type: dense B2B finance analytics dashboard.
- Canvas: true white `#FFFFFF`; page background `#F5F7FB`.
- Text: navy `#102348`; muted `#61708A`.
- Border/grid: `#DCE3EE` / `#E9EEF5`.
- Primary debt: cobalt `#1769E8`.
- Overdue: coral red `#F04444`.
- Forecast: teal `#0FA6A6`.
- Due soon/warning: amber `#F59E0B`.
- No gradients, glassmorphism, beige, sidebar, hero marketing block, or nested bento grid.

## Typography

- Font: `Inter, Manrope, system-ui, sans-serif`.
- Page title: 28/34, weight 750.
- Section title: 16/22, weight 700.
- KPI value: 30/36, weight 750, tabular numbers.
- Body/table: 13/18, weight 450-600.
- Captions/axis/control labels: 12/16, weight 500-600.
- Every select and button receives explicit typography; no browser defaults.

## Spacing and geometry

- Desktop content gutter: 24px; mobile: 14px.
- Section gap: 16px; control gap: 10px.
- Surface radius: 8px; control radius: 7px; badge radius: 999px.
- Surface border: 1px solid `#DCE3EE`.
- Shadow only for sticky/floating states; default surfaces remain flat.
- Main chart minimum height: 300px; supporting charts: 260px.

## Component families

- `DashboardHeader`: title, source date, date select, department select, real/demo toggle.
- `KpiCard`: icon, short label, primary value, previous snapshot delta, optional ratio ring.
- `ChartPanel`: title, optional description, Recharts canvas, compact legend.
- `DepartmentTable`: dense numeric table, total row, semantic status badge.
- `TopTable`: rank, counterparty + department, amount, days.
- `StatePanel`: loading skeleton, empty state, error with retry.

## Icon inventory

All icons come from Lucide React, outline style, `strokeWidth=1.8`:

- WalletCards: total debt.
- TriangleAlert: overdue.
- Clock3: due soon.
- TrendingUp: forecast.
- CalendarDays: snapshot selector.
- Building2: department selector.
- Database: source and freshness.
- History: demo-history control.

## Allowed first-viewport copy

- `Дебиторская задолженность`
- `Срез на 08 июля 2026`
- `Все отделы`
- `Демо-история`
- `Только реальные данные`
- `Общая ДЗ`
- `Просроченная`
- `В подходе 1–5 дней`
- `Прогноз на 7 дней`
- `Динамика задолженности`
- `Общая ДЗ по отделам`
- `Просроченная ДЗ по отделам`

## Section order

1. Header and global controls.
2. Four KPI cards.
3. Combined total/overdue/share time series.
4. Two department time series.
5. Latest-snapshot grouped bars.
6. Department detail table.
7. Two Top-15 tables.

## Responsive behavior

- At 1100px: KPI grid becomes 2x2; two-chart row stays 2 columns where readable.
- At 760px: all chart/table sections stack; tables scroll horizontally; controls become a two-column grid.
- At 520px: KPI cards are one column; header controls are full width; chart height is 240px.

## Interaction contract

- Date, department, and real/demo mode update all sections.
- Independent API calls start in parallel.
- Loading, empty, and error states are visible and accessible.
- Demo data always has a visible disclosure; no synthetic value appears as unlabelled real history.
- Motion is limited to hover/focus transitions and chart animation; respect `prefers-reduced-motion`.
