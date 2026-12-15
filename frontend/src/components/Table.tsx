import { useEffect, useState, type ReactNode } from 'react'
import { useSearchParams } from 'react-router-dom'
import { plural } from '../lib/format'
import type { OrderStatus, Page } from '../lib/types'

const STATUS_LABEL: Record<OrderStatus, string> = {
  pending_approval: 'Waiting for approval',
  completed: 'Completed',
  rejected: 'Rejected',
  cancelled: 'Cancelled',
}

export const STATUSES = Object.entries(STATUS_LABEL) as [OrderStatus, string][]

export function StatusTag({ status }: { status: OrderStatus }) {
  return <span className={`tag tag-${status}`}>{STATUS_LABEL[status]}</span>
}

export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  useEffect(() => {
    document.title = `${title} | Godown`
  }, [title])
  return (
    <header className="page-header">
      <h1>{title}</h1>
      {children}
    </header>
  )
}

/** Search, filters and page number live in the URL, so Back and shared links work. */
export function useListParams() {
  const [params, setParams] = useSearchParams()
  return {
    get: (key: string) => params.get(key) ?? '',
    page: Math.max(1, Number(params.get('page')) || 1),
    set: (key: string, value: string) =>
      setParams(
        (previous) => {
          const next = new URLSearchParams(previous)
          if (value) next.set(key, value)
          else next.delete(key)
          if (key !== 'page') next.delete('page')
          return next
        },
        { replace: key !== 'page' },
      ),
  }
}

export function SearchBox({
  value,
  label,
  onChange,
}: {
  value: string
  label: string
  onChange: (value: string) => void
}) {
  const [text, setText] = useState(value)
  useEffect(() => {
    if (text === value) return
    const timer = setTimeout(() => onChange(text), 300) // wait until typing stops
    return () => clearTimeout(timer)
  }, [text, value, onChange])
  return (
    <input
      type="search"
      className="search"
      aria-label={label}
      placeholder={label}
      value={text}
      onChange={(event) => setText(event.target.value)}
    />
  )
}

export function Pager({
  data,
  noun,
  onPage,
}: {
  data: Page<unknown>
  noun: string
  onPage: (page: string) => void
}) {
  const pages = Math.max(1, Math.ceil(data.total / data.page_size))
  return (
    <div className="pager">
      <span>{plural(data.total, noun)}</span>
      {pages > 1 && (
        <nav aria-label="Pages">
          <button
            type="button"
            className="button button-quiet"
            disabled={data.page <= 1}
            onClick={() => onPage(String(data.page - 1))}
          >
            Previous
          </button>
          <span>
            Page {data.page} of {pages}
          </span>
          <button
            type="button"
            className="button button-quiet"
            disabled={data.page >= pages}
            onClick={() => onPage(String(data.page + 1))}
          >
            Next
          </button>
        </nav>
      )}
    </div>
  )
}
