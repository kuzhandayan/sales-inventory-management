import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { ErrorNote, Loading, useToast } from '../components/Feedback'
import { Checkbox, Field, ModalForm, Select } from '../components/Form'
import { PageHeader } from '../components/Table'
import { api, formErrors } from '../lib/api'
import type { User } from '../lib/types'

export function Team() {
  const [editing, setEditing] = useState<User | 'new' | null>(null)
  const { data, error, refetch } = useQuery({
    queryKey: ['users'],
    queryFn: () => api.get<User[]>('/users'),
  })
  return (
    <>
      <PageHeader title="Team">
        <button type="button" className="button" onClick={() => setEditing('new')}>
          Add person
        </button>
      </PageHeader>
      <p className="lead">
        Managers get an email when an order needs approval. Salespeople get one with the decision.
      </p>
      {error ? (
        <ErrorNote error={error} onRetry={refetch} />
      ) : !data ? (
        <Loading />
      ) : (
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.map((user) => (
                <tr key={user.id} data-inactive={!user.is_active}>
                  <td>
                    {user.name}
                    {!user.is_active && <small>Cannot sign in</small>}
                  </td>
                  <td>{user.email}</td>
                  <td>{user.role === 'manager' ? 'Manager' : 'Sales'}</td>
                  <td className="actions">
                    <button
                      type="button"
                      className="link-button"
                      aria-label={`Edit ${user.name}`}
                      onClick={() => setEditing(user)}
                    >
                      Edit
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {editing && (
        <UserForm user={editing === 'new' ? undefined : editing} onClose={() => setEditing(null)} />
      )}
    </>
  )
}

function UserForm({ user, onClose }: { user?: User; onClose: () => void }) {
  const queryClient = useQueryClient()
  const toast = useToast()
  const save = useMutation({
    mutationFn: (values: Record<string, string>) =>
      user
        ? api.put<User>(`/users/${user.id}`, { ...values, is_active: 'is_active' in values })
        : api.post<User>('/users', values),
    onSuccess: (saved) => {
      queryClient.invalidateQueries()
      toast(`${saved.name} saved`)
      onClose()
    },
  })
  const { fields, general } = formErrors(save.error)
  return (
    <ModalForm
      title={user ? `Edit ${user.name}` : 'Add person'}
      submitLabel="Save person"
      busy={save.isPending}
      error={general}
      onSubmit={save.mutate}
      onClose={onClose}
    >
      <Field
        label="Name"
        name="name"
        required
        maxLength={100}
        defaultValue={user?.name}
        error={fields.name}
      />
      {!user && (
        <>
          <Field
            label="Email"
            name="email"
            type="email"
            required
            autoComplete="off"
            error={fields.email}
          />
          <Field
            label="First password"
            name="password"
            type="password"
            required
            minLength={8}
            autoComplete="new-password"
            hint="At least 8 characters"
            error={fields.password}
          />
        </>
      )}
      <Select label="Role" name="role" defaultValue={user?.role ?? 'sales'}>
        <option value="sales">Sales</option>
        <option value="manager">Manager</option>
      </Select>
      {user && <Checkbox label="Can sign in" name="is_active" defaultChecked={user.is_active} />}
    </ModalForm>
  )
}
