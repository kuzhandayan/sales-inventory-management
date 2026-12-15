import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ErrorNote, Loading } from '../components/Feedback'
import { SalesChart } from '../components/SalesChart'
import { StockBar } from '../components/StockBar'
import { PageHeader, STATUSES } from '../components/Table'
import { LIVE_REFRESH, api } from '../lib/api'
import { count, formatDateTime, money, moneyShort, plural } from '../lib/format'
import { useSession } from '../lib/session'
import type { Dashboard as DashboardData } from '../lib/types'

const RANGES = [7, 30, 90]

function change(current: number, previous: number, days: number) {
  if (previous === 0) return `No sales in the ${days} days before`
  const percent = Math.round(((current - previous) / previous) * 100)
  if (percent === 0) return `Same as the ${days} days before`
  return `${Math.abs(percent)}% ${percent > 0 ? 'more' : 'less'} than the ${days} days before`
}

export function Dashboard() {
  const { isManager } = useSession()
  const [days, setDays] = useState(30)
  const { data, error, refetch } = useQuery({
    queryKey: ['dashboard', days],
    queryFn: () => api.get<DashboardData>('/dashboard', { days }),
    placeholderData: keepPreviousData,
    refetchInterval: LIVE_REFRESH,
  })

  return (
    <>
      <PageHeader title="Dashboard">
        <div className="segments" role="group" aria-label="Period">
          {RANGES.map((range) => (
            <button
              key={range}
              type="button"
              aria-pressed={range === days}
              onClick={() => setDays(range)}
            >
              {range} days
            </button>
          ))}
        </div>
      </PageHeader>
      {error ? (
        <ErrorNote error={error} onRetry={refetch} />
      ) : !data ? (
        <Loading />
      ) : (
        <Panels data={data} isManager={isManager} />
      )}
    </>
  )
}

function Panels({ data, isManager }: { data: DashboardData; isManager: boolean }) {
  const { approvals, inventory } = data
  return (
    <div className="dashboard">
      <section className="panel sales-panel">
        <h2>{isManager ? 'Completed sales' : 'Your completed sales'}</h2>
        <p className="figure">{moneyShort(data.sales_total)}</p>
        <p className="muted">
          {change(Number(data.sales_total), Number(data.previous_sales_total), data.days)}
        </p>
        <SalesChart days={data.sales_by_day} />
      </section>

      <section className="panel approvals-panel">
        <h2>Waiting for approval</h2>
        <p className="figure">{count(approvals.waiting)}</p>
        <p className="muted">
          {approvals.waiting > 0
            ? `${moneyShort(approvals.waiting_value)} in total`
            : 'Nothing is waiting right now'}
        </p>
        <ul className="rows">
          {data.waiting_orders.map((order) => (
            <li key={order.id}>
              <Link to={`/orders/${order.id}`}>
                <strong>{order.customer.name}</strong>
                <span className="num">{money(order.total)}</span>
                <small>
                  {order.number} by {order.created_by.name}, {formatDateTime(order.created_at)}
                </small>
              </Link>
            </li>
          ))}
        </ul>
        <p className="panel-foot">
          Last {data.days} days: {approvals.approved} approved, {approvals.rejected} rejected
        </p>
      </section>

      <section className="panel">
        <h2>Orders created</h2>
        <p className="figure">{count(data.orders_created)}</p>
        <dl className="pairs">
          {STATUSES.map(([status, label]) => (
            <div key={status}>
              <dt>
                <Link to={`/orders?status=${status}`}>{label}</Link>
              </dt>
              <dd>{count(data.orders_by_status[status])}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="panel">
        <h2>Best sellers</h2>
        {data.top_products.length === 0 ? (
          <p className="muted">No completed sales in this period.</p>
        ) : (
          <table className="plain">
            <tbody>
              {data.top_products.map((product) => (
                <tr key={product.sku}>
                  <td>
                    {product.name}
                    <small>
                      {count(product.quantity)} {product.unit}
                    </small>
                  </td>
                  <td className="num">{moneyShort(product.amount)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>

      <section className="panel">
        <h2>Inventory</h2>
        <p className="figure">{moneyShort(inventory.stock_value)}</p>
        <p className="muted">
          Stock value at selling price, {plural(inventory.active_products, 'product')}
        </p>
        <ul className="stock-list">
          {data.low_stock_products.map((product) => (
            <li key={product.id}>
              <span>{product.name}</span>
              <StockBar stock={product} />
            </li>
          ))}
        </ul>
        <p className="panel-foot">
          <Link to="/products?stock=low">{plural(inventory.low_stock, 'product')} to reorder</Link>,{' '}
          {inventory.out_of_stock} out of stock
        </p>
      </section>
    </div>
  )
}
