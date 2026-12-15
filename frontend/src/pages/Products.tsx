import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ErrorNote, Loading, useToast } from '../components/Feedback'
import { Checkbox, Field, ModalForm, Select } from '../components/Form'
import { StockBar } from '../components/StockBar'
import { PageHeader, Pager, SearchBox, useListParams } from '../components/Table'
import { api, formErrors } from '../lib/api'
import { money } from '../lib/format'
import { useSession } from '../lib/session'
import type { Page, Product } from '../lib/types'

type Open = { form: 'details'; product?: Product } | { form: 'stock'; product: Product } | null

export function Products() {
  const { isManager } = useSession()
  const params = useListParams()
  const [open, setOpen] = useState<Open>(null)
  const filters = { search: params.get('search'), stock: params.get('stock'), page: params.page }
  const { data, error, refetch } = useQuery({
    queryKey: ['products', filters],
    queryFn: () => api.get<Page<Product>>('/products', filters),
    placeholderData: keepPreviousData,
  })

  return (
    <>
      <PageHeader title="Products">
        {isManager && (
          <button type="button" className="button" onClick={() => setOpen({ form: 'details' })}>
            Add product
          </button>
        )}
      </PageHeader>
      <div className="filters">
        <SearchBox
          label="Search by name or SKU"
          value={filters.search}
          onChange={(value) => params.set('search', value)}
        />
        <select
          aria-label="Stock level"
          value={filters.stock}
          onChange={(event) => params.set('stock', event.target.value)}
        >
          <option value="">All stock levels</option>
          <option value="low">To reorder</option>
          <option value="out">Out of stock</option>
        </select>
        <p className="legend">
          <span className="key key-free">Free to sell</span>
          <span className="key key-hold">On hold for approval</span>
          <span className="key key-mark">Reorder level</span>
        </p>
      </div>
      {error ? (
        <ErrorNote error={error} onRetry={refetch} />
      ) : !data ? (
        <Loading />
      ) : data.total === 0 ? (
        <p className="note">No products match.</p>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Product</th>
                  <th className="num">Price</th>
                  <th className="num">Tax</th>
                  <th className="stock-column">Stock</th>
                  {isManager && <th>Actions</th>}
                </tr>
              </thead>
              <tbody>
                {data.items.map((product) => (
                  <tr key={product.id} data-inactive={!product.is_active}>
                    <td>
                      {product.name}
                      <small>
                        {product.sku}
                        {!product.is_active && ', not sold any more'}
                      </small>
                    </td>
                    <td className="num">
                      {money(product.price)}
                      <small>/ {product.unit}</small>
                    </td>
                    <td className="num">{Number(product.tax_rate)}%</td>
                    <td>
                      <StockBar stock={product} />
                    </td>
                    {isManager && (
                      <td className="actions">
                        <button
                          type="button"
                          className="link-button"
                          aria-label={`Change stock of ${product.name}`}
                          onClick={() => setOpen({ form: 'stock', product })}
                        >
                          Change stock
                        </button>
                        <button
                          type="button"
                          className="link-button"
                          aria-label={`Edit ${product.name}`}
                          onClick={() => setOpen({ form: 'details', product })}
                        >
                          Edit
                        </button>
                        <Link
                          to={`/stock?search=${encodeURIComponent(product.sku)}`}
                          aria-label={`Stock ledger of ${product.name}`}
                        >
                          Ledger
                        </Link>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager data={data} noun="product" onPage={(page) => params.set('page', page)} />
        </>
      )}
      {open?.form === 'details' && (
        <ProductForm product={open.product} onClose={() => setOpen(null)} />
      )}
      {open?.form === 'stock' && <StockForm product={open.product} onClose={() => setOpen(null)} />}
    </>
  )
}

function useSave(save: (values: Record<string, string>) => Promise<Product>, onClose: () => void) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const mutation = useMutation({
    mutationFn: save,
    onSuccess: (product) => {
      queryClient.invalidateQueries()
      toast(`${product.name} saved`)
      onClose()
    },
  })
  return { mutation, ...formErrors(mutation.error) }
}

function ProductForm({ product, onClose }: { product?: Product; onClose: () => void }) {
  const { mutation, fields, general } = useSave((values) => {
    const body = { ...values, is_active: product ? 'is_active' in values : true }
    return product ? api.put(`/products/${product.id}`, body) : api.post('/products', body)
  }, onClose)

  return (
    <ModalForm
      title={product ? `Edit ${product.name}` : 'Add product'}
      submitLabel="Save product"
      busy={mutation.isPending}
      error={general}
      onSubmit={mutation.mutate}
      onClose={onClose}
    >
      <Field
        label="Name"
        name="name"
        required
        maxLength={150}
        defaultValue={product?.name}
        error={fields.name}
      />
      <div className="field-row">
        <Field
          label="SKU"
          name="sku"
          required
          maxLength={40}
          defaultValue={product?.sku}
          error={fields.sku}
        />
        <Field
          label="Unit"
          name="unit"
          required
          maxLength={20}
          defaultValue={product?.unit ?? 'pcs'}
          error={fields.unit}
        />
      </div>
      <div className="field-row">
        <Field
          label="Price before tax (₹)"
          name="price"
          type="number"
          step="0.01"
          min="0.01"
          max="9999999.99"
          required
          defaultValue={product?.price}
          error={fields.price}
        />
        <Field
          label="Tax (%)"
          name="tax_rate"
          type="number"
          step="0.01"
          min="0"
          max="100"
          required
          defaultValue={product ? Number(product.tax_rate) : 18}
          error={fields.tax_rate}
        />
      </div>
      <div className="field-row">
        <Field
          label="Reorder level"
          name="reorder_level"
          type="number"
          min="0"
          step="1"
          required
          defaultValue={product?.reorder_level ?? 0}
          error={fields.reorder_level}
          hint="Marked as low at or below this"
        />
        {!product && (
          <Field
            label="Opening stock"
            name="opening_stock"
            type="number"
            min="0"
            step="1"
            required
            defaultValue={0}
            error={fields.opening_stock}
          />
        )}
      </div>
      {product && (
        <Checkbox
          label="Available for new orders"
          name="is_active"
          defaultChecked={product.is_active}
        />
      )}
    </ModalForm>
  )
}

function StockForm({ product, onClose }: { product: Product; onClose: () => void }) {
  const [type, setType] = useState('received')
  const { mutation, fields, general } = useSave(
    (values) => api.post(`/products/${product.id}/stock`, values),
    onClose,
  )
  const received = type === 'received'
  return (
    <ModalForm
      title={`Change stock of ${product.name}`}
      submitLabel="Save stock change"
      busy={mutation.isPending}
      error={general}
      onSubmit={mutation.mutate}
      onClose={onClose}
    >
      <StockBar stock={product} />
      <Select
        label="What happened?"
        name="type"
        value={type}
        onChange={(event) => setType(event.target.value)}
      >
        <option value="received">New stock received</option>
        <option value="correction">Count was wrong, damaged or lost</option>
      </Select>
      <Field
        label={received ? `Quantity received (${product.unit})` : `Difference (${product.unit})`}
        hint={received ? undefined : 'Use a minus sign to reduce, for example -3'}
        name="quantity"
        type="number"
        step="1"
        min={received ? 1 : undefined}
        required
        error={fields.quantity}
      />
      <Field
        label={received ? 'Note (optional)' : 'Reason'}
        name="note"
        maxLength={255}
        required={!received}
        error={fields.note}
      />
    </ModalForm>
  )
}
