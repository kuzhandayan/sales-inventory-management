import { createContext, useCallback, useContext, useRef, useState, type ReactNode } from 'react'

export function Loading() {
  return (
    <p className="note" role="status">
      Loading…
    </p>
  )
}

export function ErrorNote({ error, onRetry }: { error: Error; onRetry?: () => void }) {
  return (
    <div className="note note-error" role="alert">
      <p>{error.message}</p>
      {onRetry && (
        <button type="button" className="button button-quiet" onClick={() => onRetry()}>
          Try again
        </button>
      )}
    </div>
  )
}

const ToastContext = createContext<(message: string) => void>(() => {})

export const useToast = () => useContext(ToastContext)

export function ToastProvider({ children }: { children: ReactNode }) {
  const [message, setMessage] = useState('')
  const timer = useRef<number>(undefined)
  const show = useCallback((text: string) => {
    clearTimeout(timer.current)
    setMessage(text)
    timer.current = window.setTimeout(() => setMessage(''), 4000)
  }, [])
  return (
    <ToastContext value={show}>
      {children}
      <div className="toast" role="status" data-visible={message !== ''}>
        {message}
      </div>
    </ToastContext>
  )
}
