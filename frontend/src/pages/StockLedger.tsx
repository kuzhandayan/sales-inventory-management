import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { ErrorNote, Loading } from '../components/Feedback'
import { PageHeader, Pager, SearchBox, useListParams } from '../components/Table'
import { api } from '../lib/api'
import { count, formatDateTime } from '../lib/format'
import type { Page, StockMovement } from '../lib/types'

const TYPES = {
  sale: 'Sale',
  received: 'Received',
  correction: 'Correction',
  opening: 'Opening stock',
}

export function StockLedger() {
  const params = useListParams()
  const filters = { search: params.get('search'), type: params.get('type'), page: params.page }
  const { data, error, refetch } = useQuery({
    queryKey: ['stock-movements', filters],
    queryFn: () => api.get<Page<StockMovement>>('/stock-movements', filters),
    placeholderData: keepPreviousData,
  })
  return (
    <>
      <PageHeader title="Stock ledger" />
      <div className="filters">
        <SearchBox
          label="Search by product or SKU"
          value={filters.search}
          onChange={(value) => params.set('search', value)}
        />
        <select
          aria-label="Type of change"
          value={filters.type}
          onChange={(event) => params.set('type', event.target.value)}
        >
          <option value="">All changes</option>
          {Object.entries(TYPES).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </div>
      {error ? (
        <ErrorNote error={error} onRetry={refetch} />
      ) : !data ? (
        <Loading />
      ) : data.total === 0 ? (
        <p className="note">No stock changes match.</p>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Product</th>
                  <th>Change</th>
                  <th>Done by</th>
                  <th className="num">Quantity</th>
                  <th className="num">Stock after</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((movement) => (
                  <tr key={movement.id}>
                    <td className="nowrap">{formatDateTime(movement.created_at)}</td>
                    <td>
                      {movement.product.name}
                      <small>{movement.product.sku}</small>
                    </td>
                    <td>
                      {TYPES[movement.type]}
                      <small>
                        {movement.order_id ? (
                          <Link to={`/orders/${movement.order_id}`}>{movement.note}</Link>
                        ) : (
                          movement.type !== 'opening' && movement.note
                        )}
                      </small>
                    </td>
                    <td>{movement.user.name}</td>
                    <td className="num">
                      {movement.quantity > 0 ? '+' : '−'}
                      {count(Math.abs(movement.quantity))}
                    </td>
                    <td className="num">{count(movement.balance_after)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager data={data} noun="change" onPage={(page) => params.set('page', page)} />
        </>
      )}
    </>
  )
}
