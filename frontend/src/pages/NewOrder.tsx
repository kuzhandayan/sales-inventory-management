import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useToast } from '../components/Feedback'
import { TextArea } from '../components/Form'
import { SearchPicker } from '../components/SearchPicker'
import { StockBar } from '../components/StockBar'
import { PageHeader } from '../components/Table'
import { ApiError, api } from '../lib/api'
import { count, money } from '../lib/format'
import { useSession } from '../lib/session'
import type { Customer, Order, Product } from '../lib/types'

interface Line {
  product: Product
  quantity: string // text, so the box can be empty while typing
}

interface Shortage {
  product_id: number
  available: number
}

const paise = (rupees: string | number) => Math.round(Number(rupees) * 100)

/** Same rounding as the server. This is a preview, the server's total is the real one. */
function totals(lines: Line[]) {
  let subtotal = 0
  let tax = 0
  for (const { product, quantity } of lines) {
    const line = paise(product.price) * (Number(quantity) || 0)
    subtotal += line
    tax += Math.round((line * paise(product.tax_rate)) / 10_000)
  }
  return { subtotal: subtotal / 100, tax: tax / 100, total: (subtotal + tax) / 100 }
}

function lineProblem({ product, quantity }: Line) {
  const value = Number(quantity)
  if (!Number.isInteger(value) || value < 1) return 'Enter 1 or more'
  if (value > product.available) return `Only ${count(product.available)} free`
  return null
}

export function NewOrder() {
  const { approval_limit: limit } = useSession()
  const [customer, setCustomer] = useState<Customer | null>(null)
  const [lines, setLines] = useState<Line[]>([])
  const [notes, setNotes] = useState('')
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const toast = useToast()

  const { subtotal, tax, total } = totals(lines)
  const needsApproval = total > limit
  const ready = customer && lines.length > 0 && lines.every((line) => !lineProblem(line))

  const create = useMutation({
    mutationFn: () =>
      api.post<Order>('/orders', {
        customer_id: customer!.id,
        notes,
        items: lines.map((line) => ({
          product_id: line.product.id,
          quantity: Number(line.quantity),
        })),
      }),
    onSuccess: (order) => {
      queryClient.invalidateQueries()
      toast(
        order.status === 'completed'
          ? `${order.number} completed and stock updated`
          : `${order.number} sent for approval`,
      )
      navigate(`/orders/${order.id}`)
    },
    onError: (error) => {
      // Someone else took the stock meanwhile: show the new quantity on the right lines.
      if (error instanceof ApiError && error.code === 'insufficient_stock') {
        const shortages = error.details?.shortages as Shortage[]
        setLines((current) =>
          current.map((line) => {
            const short = shortages.find((item) => item.product_id === line.product.id)
            if (!short) return line
            const reserved = line.product.on_hand - short.available
            return {
              ...line,
              product: {
                ...line.product,
                available: short.available,
                reserved: Math.max(reserved, 0),
              },
            }
          }),
        )
      }
    },
  })

  const updateLine = (id: number, quantity: string) =>
    setLines(lines.map((line) => (line.product.id === id ? { ...line, quantity } : line)))

  return (
    <>
      <PageHeader title="New order" />
      <form
        className="order-form"
        onSubmit={(event) => {
          event.preventDefault()
          if (ready) create.mutate()
        }}
      >
        <div>
          <section className="panel">
            {customer ? (
              <div className="chosen">
                <div>
                  <h2>{customer.name}</h2>
                  <p className="muted">
                    {customer.phone}
                    {customer.address && `, ${customer.address}`}
                  </p>
                </div>
                <button
                  type="button"
                  className="button button-quiet"
                  onClick={() => setCustomer(null)}
                >
                  Change customer
                </button>
              </div>
            ) : (
              <SearchPicker<Customer>
                label="Customer"
                path="/customers"
                describe={(item) => item.phone}
                onPick={setCustomer}
              />
            )}
          </section>

          <section className="panel">
            <SearchPicker<Product>
              label="Add a product"
              path="/products"
              excludeIds={lines.map((line) => line.product.id)}
              describe={(item) => `${money(item.price)}, ${count(item.available)} free`}
              onPick={(product) => setLines([...lines, { product, quantity: '1' }])}
            />
            {lines.length === 0 ? (
              <p className="muted">Products you add will be listed here with their free stock.</p>
            ) : (
              <ul className="order-lines">
                {lines.map((line) => {
                  const { product, quantity } = line
                  const problem = lineProblem(line)
                  return (
                    <li key={product.id}>
                      <div className="line-name">
                        <strong>{product.name}</strong>
                        <small>
                          {money(product.price)} / {product.unit}, {Number(product.tax_rate)}% tax
                        </small>
                      </div>
                      <StockBar stock={product} taking={Number(quantity) || 0} />
                      <div className="line-quantity">
                        <input
                          type="number"
                          min="1"
                          step="1"
                          value={quantity}
                          aria-label={`Quantity of ${product.name}`}
                          aria-invalid={!!problem}
                          onChange={(event) => updateLine(product.id, event.target.value)}
                        />
                        {problem && <span className="field-error">{problem}</span>}
                      </div>
                      <span className="num line-total">
                        {money((paise(product.price) * (Number(quantity) || 0)) / 100)}
                      </span>
                      <button
                        type="button"
                        className="link-button"
                        aria-label={`Remove ${product.name}`}
                        onClick={() => setLines(lines.filter((item) => item !== line))}
                      >
                        Remove
                      </button>
                    </li>
                  )
                })}
              </ul>
            )}
          </section>
        </div>

        <aside className="panel order-summary">
          <dl className="pairs">
            <div>
              <dt>Subtotal</dt>
              <dd>{money(subtotal)}</dd>
            </div>
            <div>
              <dt>Tax</dt>
              <dd>{money(tax)}</dd>
            </div>
            <div className="grand">
              <dt>Total</dt>
              <dd>{money(total)}</dd>
            </div>
          </dl>
          <div className="limit" data-over={needsApproval}>
            <div className="limit-track" aria-hidden="true">
              <span style={{ width: `${Math.min(total / limit, 1) * 100}%` }} />
            </div>
            <p>
              {needsApproval
                ? `Above the ${money(limit)} limit. A manager has to approve it. The stock stays on hold until then.`
                : `${money(limit - total)} left before this order needs a manager's approval.`}
            </p>
          </div>
          <TextArea
            label="Note (optional)"
            maxLength={500}
            value={notes}
            onChange={(event) => setNotes(event.target.value)}
          />
          {create.error && (
            <p className="field-error" role="alert">
              {create.error.message}
            </p>
          )}
          <button className="button" disabled={!ready || create.isPending}>
            {create.isPending ? 'Saving…' : needsApproval ? 'Send for approval' : 'Complete order'}
          </button>
        </aside>
      </form>
    </>
  )
}
