import { count } from '../lib/format'
import type { Product } from '../lib/types'

type Stock = Pick<Product, 'on_hand' | 'reserved' | 'available' | 'reorder_level' | 'unit'>

/** Free stock, stock on hold for waiting orders, and the reorder mark, on one scale.
 *  `taking` shows how much an order being typed would use up. */
export function StockBar({ stock, taking = 0 }: { stock: Stock; taking?: number }) {
  const scale = Math.max(stock.on_hand, stock.reorder_level * 2, 1)
  const width = (quantity: number) => `${(quantity / scale) * 100}%`
  const used = Math.min(Math.max(taking, 0), stock.available)
  const low = stock.available <= stock.reorder_level
  return (
    <div className="stock">
      <div className="stock-text">
        <strong data-low={low}>{count(stock.available)}</strong> free
        {stock.reserved > 0 && <span className="stock-held">{count(stock.reserved)} on hold</span>}
      </div>
      <div className="stock-track" aria-hidden="true">
        <span
          className="stock-free"
          data-low={low}
          style={{ width: width(stock.available - used) }}
        />
        {used > 0 && <span className="stock-taking" style={{ width: width(used) }} />}
        {stock.reserved > 0 && (
          <span className="stock-hold" style={{ width: width(stock.reserved) }} />
        )}
        {stock.reorder_level > 0 && (
          <i
            style={{ left: width(stock.reorder_level) }}
            title={`Reorder at ${stock.reorder_level}`}
          />
        )}
      </div>
    </div>
  )
}
