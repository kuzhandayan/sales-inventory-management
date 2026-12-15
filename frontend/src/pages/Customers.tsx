import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { ErrorNote, Loading, useToast } from '../components/Feedback'
import { Checkbox, Field, ModalForm, TextArea } from '../components/Form'
import { PageHeader, Pager, SearchBox, useListParams } from '../components/Table'
import { api, formErrors } from '../lib/api'
import type { Customer, Page } from '../lib/types'

export function Customers() {
  const params = useListParams()
  const [editing, setEditing] = useState<Customer | 'new' | null>(null)
  const filters = { search: params.get('search'), page: params.page }
  const { data, error, refetch } = useQuery({
    queryKey: ['customers', filters],
    queryFn: () => api.get<Page<Customer>>('/customers', filters),
    placeholderData: keepPreviousData,
  })
  return (
    <>
      <PageHeader title="Customers">
        <button type="button" className="button" onClick={() => setEditing('new')}>
          Add customer
        </button>
      </PageHeader>
      <div className="filters">
        <SearchBox
          label="Search by name, phone, email or GSTIN"
          value={filters.search}
          onChange={(value) => params.set('search', value)}
        />
      </div>
      {error ? (
        <ErrorNote error={error} onRetry={refetch} />
      ) : !data ? (
        <Loading />
      ) : data.total === 0 ? (
        <p className="note">
          {filters.search ? 'No customers match.' : 'No customers yet. Add the first one.'}
        </p>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Customer</th>
                  <th>Contact</th>
                  <th>GSTIN</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((customer) => (
                  <tr key={customer.id} data-inactive={!customer.is_active}>
                    <td>
                      {customer.name}
                      <small>
                        {customer.address}
                        {!customer.is_active && ' (inactive)'}
                      </small>
                    </td>
                    <td>
                      {customer.phone}
                      <small>{customer.email}</small>
                    </td>
                    <td>{customer.gstin ?? <span className="muted">Not given</span>}</td>
                    <td className="actions">
                      <button
                        type="button"
                        className="link-button"
                        aria-label={`Edit ${customer.name}`}
                        onClick={() => setEditing(customer)}
                      >
                        Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager data={data} noun="customer" onPage={(page) => params.set('page', page)} />
        </>
      )}
      {editing && (
        <CustomerForm
          customer={editing === 'new' ? undefined : editing}
          onClose={() => setEditing(null)}
        />
      )}
    </>
  )
}

function CustomerForm({ customer, onClose }: { customer?: Customer; onClose: () => void }) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const save = useMutation({
    mutationFn: (values: Record<string, string>) => {
      const body = { ...values, is_active: customer ? 'is_active' in values : true }
      return customer
        ? api.put<Customer>(`/customers/${customer.id}`, body)
        : api.post<Customer>('/customers', body)
    },
    onSuccess: (saved) => {
      queryClient.invalidateQueries()
      toast(`${saved.name} saved`)
      onClose()
    },
  })
  const { fields, general } = formErrors(save.error)
  return (
    <ModalForm
      title={customer ? `Edit ${customer.name}` : 'Add customer'}
      submitLabel="Save customer"
      busy={save.isPending}
      error={general}
      onSubmit={save.mutate}
      onClose={onClose}
    >
      <Field
        label="Name"
        name="name"
        required
        maxLength={150}
        defaultValue={customer?.name}
        error={fields.name}
      />
      <div className="field-row">
        <Field
          label="Phone"
          name="phone"
          type="tel"
          required
          maxLength={20}
          defaultValue={customer?.phone}
          error={fields.phone}
        />
        <Field
          label="Email (optional)"
          name="email"
          type="email"
          maxLength={255}
          defaultValue={customer?.email ?? ''}
          error={fields.email}
        />
      </div>
      <Field
        label="GSTIN (optional)"
        name="gstin"
        maxLength={15}
        defaultValue={customer?.gstin ?? ''}
        error={fields.gstin}
      />
      <TextArea
        label="Address (optional)"
        name="address"
        maxLength={500}
        defaultValue={customer?.address}
        error={fields.address}
      />
      {customer && (
        <Checkbox
          label="Available for new orders"
          name="is_active"
          defaultChecked={customer.is_active}
        />
      )}
    </ModalForm>
  )
}
