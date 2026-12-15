import { useState } from 'react'
import { count, formatDay, money, moneyShort, plural } from '../lib/format'
import type { DaySales } from '../lib/types'

/** Rounds the top of the axis up to 1, 2, 2.5 or 5 times a power of ten. */
function niceMax(value: number) {
  if (value <= 0) return 1000
  const power = 10 ** Math.floor(Math.log10(value))
  return [1, 2, 2.5, 5, 10].map((step) => step * power).find((step) => step >= value)!
}

export function SalesChart({ days }: { days: DaySales[] }) {
  const [hovered, setHovered] = useState<number | null>(null)
  const top = niceMax(Math.max(...days.map((day) => Number(day.amount))))
  const labelEvery = Math.ceil(days.length / 4)
  const shown = hovered === null ? null : days[hovered]
  return (
    <figure className="chart">
      <div className="chart-plot" onMouseLeave={() => setHovered(null)}>
        {[1, 0.5, 0].map((part) => (
          <div key={part} className="chart-line" style={{ bottom: `${part * 100}%` }}>
            <span>{moneyShort(top * part)}</span>
          </div>
        ))}
        <div className="chart-bars">
          {days.map((day, index) => (
            <div
              key={day.day}
              className="chart-day"
              data-active={hovered === index}
              onMouseEnter={() => setHovered(index)}
            >
              <span style={{ height: `${(Number(day.amount) / top) * 100}%` }} />
            </div>
          ))}
        </div>
        {shown && hovered !== null && (
          <div
            className="chart-tip"
            style={{
              left: `clamp(70px, ${((hovered + 0.5) / days.length) * 100}%, calc(100% - 70px))`,
            }}
          >
            <strong>{money(shown.amount)}</strong>
            <span>
              {formatDay(shown.day)}, {plural(shown.orders, 'order')}
            </span>
          </div>
        )}
      </div>
      <div className="chart-labels" aria-hidden="true">
        {days.map((day, index) => (
          <span key={day.day}>{index % labelEvery === 0 ? formatDay(day.day) : ''}</span>
        ))}
      </div>
      <details className="chart-table">
        <summary>Show as a table</summary>
        <table>
          <thead>
            <tr>
              <th>Day</th>
              <th className="num">Orders</th>
              <th className="num">Sales</th>
            </tr>
          </thead>
          <tbody>
            {days
              .filter((day) => day.orders > 0)
              .map((day) => (
                <tr key={day.day}>
                  <td>{formatDay(day.day)}</td>
                  <td className="num">{count(day.orders)}</td>
                  <td className="num">{money(day.amount)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </figure>
  )
}
