import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { ErrorNote, Loading, useToast } from '../components/Feedback'
import { TextArea } from '../components/Form'
import { PageHeader, StatusTag } from '../components/Table'
import { LIVE_REFRESH, api } from '../lib/api'
import { count, formatDateTime, money } from '../lib/format'
import type { Order } from '../lib/types'

const EMAIL_STATUS = { pending: 'Sending', sent: 'Sent', failed: 'Could not be sent' }

export function OrderDetail() {
  const { id } = useParams()
  const {
    data: order,
    error,
    refetch,
  } = useQuery({
    queryKey: ['orders', 'detail', id],
    queryFn: () => api.get<Order>(`/orders/${id}`),
    refetchInterval: (query) => {
      const current = query.state.data
      // Emails go out just after the response, so check again while one is on its way.
      if (current?.emails.some((email) => email.status === 'pending')) return 2000
      // Someone else may decide on or cancel a waiting order. Finished orders never change.
      return current?.status === 'pending_approval' ? LIVE_REFRESH : false
    },
  })
  if (error) {
    return (
      <>
        <PageHeader title="Order" />
        <ErrorNote error={error} onRetry={refetch} />
      </>
    )
  }
  if (!order) return <Loading />

  return (
    <>
      <PageHeader title={order.number}>
        <StatusTag status={order.status} />
      </PageHeader>
      <div className="order-detail">
        <div>
          <section className="panel">
            <h2>{order.customer.name}</h2>
            <p className="muted">
              {[order.customer.phone, order.customer.address].filter(Boolean).join(', ')}
            </p>
            {order.notes && <p className="order-note">{order.notes}</p>}
            <div className="table-wrap">
              <table className="plain">
                <thead>
                  <tr>
                    <th>Product</th>
                    <th className="num">Quantity</th>
                    <th className="num wide-only">Price</th>
                    <th className="num wide-only">Tax</th>
                    <th className="num">Amount</th>
                  </tr>
                </thead>
                <tbody>
                  {order.items.map((item) => (
                    <tr key={item.id}>
                      <td>
                        {item.product.name}
                        <small>{item.product.sku}</small>
                      </td>
                      <td className="num">
                        {count(item.quantity)} {item.product.unit}
                      </td>
                      <td className="num wide-only">{money(item.unit_price)}</td>
                      <td className="num wide-only">{Number(item.tax_rate)}%</td>
                      <td className="num">{money(item.line_total)}</td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr>
                    <td colSpan={2}>Subtotal</td>
                    <td colSpan={2} className="wide-only" />
                    <td className="num">{money(order.subtotal)}</td>
                  </tr>
                  <tr>
                    <td colSpan={2}>Tax</td>
                    <td colSpan={2} className="wide-only" />
                    <td className="num">{money(order.tax)}</td>
                  </tr>
                  <tr className="grand">
                    <td colSpan={2}>Total</td>
                    <td colSpan={2} className="wide-only" />
                    <td className="num">{money(order.total)}</td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </section>
          {order.emails.length > 0 && (
            <section className="panel">
              <h2>Emails</h2>
              <ul className="rows">
                {order.emails.map((email) => (
                  <li key={email.id}>
                    <div>
                      <strong>{email.subject}</strong>
                      <span data-failed={email.status === 'failed'}>
                        {email.status === 'pending' && email.attempts > 0
                          ? 'Failed, will retry'
                          : EMAIL_STATUS[email.status]}
                      </span>
                      <small>
                        To {email.recipient}, {formatDateTime(email.sent_at ?? email.created_at)}
                      </small>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          )}
        </div>
        <div>
          {order.can_decide && <Decision order={order} />}
          {order.can_cancel && <Cancel order={order} />}
          <section className="panel">
            <h2>History</h2>
            <ol className="timeline">
              {order.events.map((event) => (
                <li key={event.id}>
                  <p>{event.message}</p>
                  <small>
                    {event.user.name}, {formatDateTime(event.created_at)}
                  </small>
                </li>
              ))}
              {order.status === 'pending_approval' && (
                <li className="timeline-next">
                  <p>Waiting for a manager&apos;s decision</p>
                </li>
              )}
            </ol>
          </section>
        </div>
      </div>
    </>
  )
}

function useOrderAction<T>(order: Order, path: string, message: (order: Order) => string) {
  const queryClient = useQueryClient()
  const toast = useToast()
  return useMutation({
    mutationFn: (body: T) => api.post<Order>(`/orders/${order.id}/${path}`, body),
    onSuccess: (updated) => {
      queryClient.setQueryData(['orders', 'detail', String(order.id)], updated)
      toast(message(updated))
    },
    // Also after an error: another manager may have decided first.
    onSettled: () => queryClient.invalidateQueries(),
  })
}

function Decision({ order }: { order: Order }) {
  const [comment, setComment] = useState('')
  const [missing, setMissing] = useState(false)
  const decide = useOrderAction<{ decision: 'approve' | 'reject'; comment: string }>(
    order,
    'decision',
    (updated) => `${updated.number} ${updated.status === 'rejected' ? 'rejected' : 'approved'}`,
  )
  return (
    <section className="panel decision">
      <h2>Your decision</h2>
      <p>
        The total is above the {money(order.approval!.limit_amount)} limit. The stock is on hold for
        this order, so it is ready to go out if you approve.
      </p>
      <TextArea
        label="Comment"
        hint="Needed only when you reject. The salesperson gets it by email."
        error={missing ? 'Write the reason, then reject.' : undefined}
        maxLength={500}
        value={comment}
        onChange={(event) => {
          setComment(event.target.value)
          setMissing(false)
        }}
      />
      {decide.error && (
        <p className="field-error" role="alert">
          {decide.error.message}
        </p>
      )}
      <div className="decision-actions">
        <button
          type="button"
          className="button"
          disabled={decide.isPending}
          onClick={() => decide.mutate({ decision: 'approve', comment })}
        >
          Approve
        </button>
        <button
          type="button"
          className="button button-danger"
          disabled={decide.isPending}
          onClick={() =>
            comment.trim() ? decide.mutate({ decision: 'reject', comment }) : setMissing(true)
          }
        >
          Reject
        </button>
      </div>
    </section>
  )
}

function Cancel({ order }: { order: Order }) {
  const cancel = useOrderAction<object>(order, 'cancel', (updated) => `${updated.number} cancelled`)
  return (
    <section className="panel">
      <h2>Not needed any more?</h2>
      <p>You can cancel until a manager decides. The stock goes back on sale.</p>
      {cancel.error && (
        <p className="field-error" role="alert">
          {cancel.error.message}
        </p>
      )}
      <button
        type="button"
        className="button button-quiet"
        disabled={cancel.isPending}
        onClick={() => {
          if (window.confirm(`Cancel ${order.number}? This cannot be undone.`)) cancel.mutate({})
        }}
      >
        Cancel order
      </button>
    </section>
  )
}
