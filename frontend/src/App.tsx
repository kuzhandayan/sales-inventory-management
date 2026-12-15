import type { ReactNode } from 'react'
import { Link, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { PageHeader } from './components/Table'
import { RequireSession, useSession } from './lib/session'
import { Customers } from './pages/Customers'
import { Dashboard } from './pages/Dashboard'
import { Login } from './pages/Login'
import { NewOrder } from './pages/NewOrder'
import { OrderDetail } from './pages/OrderDetail'
import { Orders } from './pages/Orders'
import { Products } from './pages/Products'
import { StockLedger } from './pages/StockLedger'
import { Team } from './pages/Team'

function NotFound() {
  return (
    <>
      <PageHeader title="Page not found" />
      <p>
        This page does not exist or your role cannot open it.{' '}
        <Link to="/">Go to the dashboard</Link>
      </p>
    </>
  )
}

/** Hides the screen. The API checks the role again on every request. */
function ManagerOnly({ children }: { children: ReactNode }) {
  return useSession().isManager ? children : <NotFound />
}

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        element={
          <RequireSession>
            <Layout />
          </RequireSession>
        }
      >
        <Route index element={<Dashboard />} />
        <Route path="orders" element={<Orders key="orders" />} />
        <Route path="orders/new" element={<NewOrder />} />
        <Route path="orders/:id" element={<OrderDetail />} />
        <Route
          path="approvals"
          element={
            <ManagerOnly>
              <Orders key="approvals" approvalsOnly />
            </ManagerOnly>
          }
        />
        <Route path="products" element={<Products />} />
        <Route
          path="stock"
          element={
            <ManagerOnly>
              <StockLedger />
            </ManagerOnly>
          }
        />
        <Route path="customers" element={<Customers />} />
        <Route
          path="team"
          element={
            <ManagerOnly>
              <Team />
            </ManagerOnly>
          }
        />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}
