import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { ErrorNote, Loading } from '../components/Feedback'
import {
  PageHeader,
  Pager,
  SearchBox,
  STATUSES,
  StatusTag,
  useListParams,
} from '../components/Table'
import { LIVE_REFRESH, api } from '../lib/api'
import { formatDateTime, money } from '../lib/format'
import type { OrderSummary, Page } from '../lib/types'

export function Orders({ approvalsOnly = false }: { approvalsOnly?: boolean }) {
  const params = useListParams()
  const navigate = useNavigate()
  const filters = {
    search: params.get('search'),
    status: approvalsOnly ? 'pending_approval' : params.get('status'),
    page: params.page,
  }
  const { data, error, refetch } = useQuery({
    queryKey: ['orders', filters],
    queryFn: () => api.get<Page<OrderSummary>>('/orders', filters),
    placeholderData: keepPreviousData,
    refetchInterval: LIVE_REFRESH,
  })
  const filtered = !!filters.search || (!approvalsOnly && !!filters.status)

  return (
    <>
      <PageHeader title={approvalsOnly ? 'Approvals' : 'Orders'}>
        {!approvalsOnly && (
          <Link className="button" to="/orders/new">
            New order
          </Link>
        )}
      </PageHeader>
      <div className="filters">
        <SearchBox
          label="Search by customer or order number"
          value={filters.search}
          onChange={(value) => params.set('search', value)}
        />
        {!approvalsOnly && (
          <select
            aria-label="Status"
            value={filters.status}
            onChange={(event) => params.set('status', event.target.value)}
          >
            <option value="">All statuses</option>
            {STATUSES.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        )}
      </div>
      {error ? (
        <ErrorNote error={error} onRetry={refetch} />
      ) : !data ? (
        <Loading />
      ) : data.total === 0 ? (
        <p className="note">
          {filtered
            ? 'No orders match these filters.'
            : approvalsOnly
              ? 'No orders are waiting. New ones above the limit will appear here.'
              : 'No orders yet. Create the first one.'}
        </p>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Customer</th>
                  <th>Created by</th>
                  <th>Date</th>
                  <th>Status</th>
                  <th className="num">Total</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((order) => (
                  <tr
                    key={order.id}
                    className="clickable"
                    onClick={() => navigate(`/orders/${order.id}`)}
                  >
                    <td>
                      <Link to={`/orders/${order.id}`} onClick={(event) => event.stopPropagation()}>
                        {order.number}
                      </Link>
                    </td>
                    <td>{order.customer.name}</td>
                    <td>{order.created_by.name}</td>
                    <td className="nowrap">{formatDateTime(order.created_at)}</td>
                    <td>
                      <StatusTag status={order.status} />
                    </td>
                    <td className="num">{money(order.total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager data={data} noun="order" onPage={(page) => params.set('page', page)} />
        </>
      )}
    </>
  )
}
