import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useContext, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { ErrorNote, Loading } from '../components/Feedback'
import { ApiError, api } from './api'
import type { Session } from './types'

const SessionContext = createContext<Session | null>(null)

export function useSession() {
  const session = useContext(SessionContext)
  if (!session) throw new Error('useSession must be used inside RequireSession')
  return { ...session, isManager: session.user.role === 'manager' }
}

export function useSessionQuery() {
  return useQuery({
    queryKey: ['session'],
    queryFn: () =>
      api.get<Session>('/auth/me').catch((error) => {
        if (error instanceof ApiError && error.status === 401) return null
        throw error
      }),
    staleTime: 5 * 60_000,
  })
}

export function useSignOut() {
  const queryClient = useQueryClient()
  return async () => {
    await api.post('/auth/logout')
    queryClient.setQueryData(['session'], null) // sends every screen to the sign-in page
    // The next person on this computer must not see cached data.
    queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== 'session' })
  }
}

export function RequireSession({ children }: { children: ReactNode }) {
  const { data, error, refetch } = useSessionQuery()
  const location = useLocation()
  if (error) return <ErrorNote error={error} onRetry={refetch} />
  if (data === undefined) return <Loading />
  // Remember the page, so a link from an email still opens after signing in.
  if (data === null) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  }
  return <SessionContext value={data}>{children}</SessionContext>
}
