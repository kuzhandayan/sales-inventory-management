import { useQuery } from '@tanstack/react-query'
import { NavLink, Outlet } from 'react-router-dom'
import { LIVE_REFRESH, api } from '../lib/api'
import { useSession, useSignOut } from '../lib/session'
import type { OrderSummary, Page } from '../lib/types'

export function Layout() {
  const { user, isManager } = useSession()
  const signOut = useSignOut()
  const waiting = useQuery({
    queryKey: ['orders', 'waiting-count'],
    queryFn: () =>
      api.get<Page<OrderSummary>>('/orders', { status: 'pending_approval', page_size: 1 }),
    enabled: isManager,
    refetchInterval: LIVE_REFRESH,
  })

  return (
    <div className="shell">
      <aside className="sidebar">
        <NavLink to="/" className="brand">
          <svg viewBox="0 0 32 32" width="26" height="26" aria-hidden="true">
            <path fill="#fff" d="M2 12 16 3l14 9v17H2z" />
            <path fill="#143d2e" d="M8 14h16v3H8zM8 19h16v3H8zM8 24h16v5H8z" />
          </svg>
          Godown
        </NavLink>
        <nav aria-label="Main">
          <NavLink to="/" end>
            Dashboard
          </NavLink>
          <NavLink to="/orders">Orders</NavLink>
          {isManager && (
            <NavLink to="/approvals">
              Approvals
              {!!waiting.data?.total && <span className="count">{waiting.data.total}</span>}
            </NavLink>
          )}
          <NavLink to="/products">Products</NavLink>
          {isManager && <NavLink to="/stock">Stock ledger</NavLink>}
          <NavLink to="/customers">Customers</NavLink>
          {isManager && <NavLink to="/team">Team</NavLink>}
        </nav>
        <div className="who">
          <strong>{user.name}</strong>
          <span>{isManager ? 'Manager' : 'Sales'}</span>
          <button type="button" onClick={signOut}>
            Sign out
          </button>
        </div>
      </aside>
      <main>
        <Outlet />
      </main>
    </div>
  )
}
