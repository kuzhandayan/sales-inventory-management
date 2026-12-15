import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { Field } from '../components/Form'
import { api } from '../lib/api'
import { useSessionQuery } from '../lib/session'
import type { Session } from '../lib/types'

// Set only for the demo build (see docker-compose.yml).
const DEMO_PASSWORD = import.meta.env.VITE_DEMO_PASSWORD
const DEMO_USERS = [
  ['sales@godown.example', 'Karthik, sales'],
  ['manager@godown.example', 'Meera, manager'],
]

export function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const queryClient = useQueryClient()
  const { data: session } = useSessionQuery()
  const location = useLocation()
  const signIn = useMutation({
    mutationFn: () => api.post<Session>('/auth/login', { email, password }),
    onSuccess: (data) => queryClient.setQueryData(['session'], data),
  })

  if (session) return <Navigate to={location.state?.from ?? '/'} replace />

  return (
    <div className="login">
      <div className="login-shutter">
        <p className="login-headline">Sell only the stock you really have.</p>
        <ol>
          <li>
            <strong>Create an order</strong>
            Prices, tax and free stock are checked for you.
          </li>
          <li className="step-hold">
            <strong>Get big orders approved</strong>
            The stock stays on hold until a manager decides.
          </li>
          <li>
            <strong>Stock updates by itself</strong>
            Everyone involved gets the decision by email.
          </li>
        </ol>
      </div>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          signIn.mutate()
        }}
      >
        <h1>Godown</h1>
        <p className="lead">Sales orders, approvals and stock in one place.</p>
        <Field
          label="Email"
          type="email"
          autoComplete="username"
          required
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
        <Field
          label="Password"
          type="password"
          autoComplete="current-password"
          required
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
        {signIn.error && (
          <p className="field-error" role="alert">
            {signIn.error.message}
          </p>
        )}
        <button className="button" disabled={signIn.isPending}>
          {signIn.isPending ? 'Signing in…' : 'Sign in'}
        </button>
        {DEMO_PASSWORD && (
          <div className="demo">
            <p>Fill in a demo account:</p>
            {DEMO_USERS.map(([demoEmail, name]) => (
              <button
                key={demoEmail}
                type="button"
                className="button button-quiet"
                onClick={() => {
                  setEmail(demoEmail)
                  setPassword(DEMO_PASSWORD)
                }}
              >
                {name}
              </button>
            ))}
          </div>
        )}
      </form>
    </div>
  )
}
