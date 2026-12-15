import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useId, useState, type KeyboardEvent, type ReactNode } from 'react'
import { api } from '../lib/api'
import type { Page } from '../lib/types'

/** Type to search the API, then choose with the mouse or arrow keys and Enter. */
export function SearchPicker<T extends { id: number; name: string }>({
  label,
  path,
  excludeIds = [],
  describe,
  onPick,
}: {
  label: string
  path: '/customers' | '/products'
  excludeIds?: number[]
  describe: (item: T) => ReactNode
  onPick: (item: T) => void
}) {
  const id = useId()
  const [text, setText] = useState('')
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const { data, error } = useQuery({
    queryKey: [path, 'picker', text],
    queryFn: () => api.get<Page<T>>(path, { search: text, active_only: true, page_size: 8 }),
    enabled: open,
    placeholderData: keepPreviousData,
  })
  const options = data?.items.filter((item) => !excludeIds.includes(item.id)) ?? []

  function pick(item: T) {
    onPick(item)
    setText('')
    setOpen(false)
  }

  function handleKey(event: KeyboardEvent) {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault()
      setOpen(true)
      const step = event.key === 'ArrowDown' ? 1 : -1
      setActive((active + step + options.length) % Math.max(options.length, 1))
    } else if (event.key === 'Enter') {
      event.preventDefault() // Enter chooses an option, it must not submit the order
      if (open && options[active]) pick(options[active])
    } else if (event.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className="field picker">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        role="combobox"
        aria-expanded={open}
        aria-controls={`${id}-list`}
        aria-activedescendant={open && options[active] ? `${id}-${options[active].id}` : undefined}
        autoComplete="off"
        placeholder="Type a name to search"
        value={text}
        onChange={(event) => {
          setText(event.target.value)
          setActive(0)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKey}
      />
      {open && (
        <ul id={`${id}-list`} role="listbox" aria-label={label}>
          {options.map((item, index) => (
            <li
              key={item.id}
              id={`${id}-${item.id}`}
              role="option"
              aria-selected={index === active}
              onMouseEnter={() => setActive(index)}
              // mousedown runs before the input's blur closes the list
              onMouseDown={(event) => {
                event.preventDefault()
                pick(item)
              }}
            >
              <span>{item.name}</span>
              <small>{describe(item)}</small>
            </li>
          ))}
          {options.length === 0 && (
            <li className="picker-empty">
              {error ? error.message : data ? 'Nothing matches this search.' : 'Searching…'}
            </li>
          )}
        </ul>
      )}
    </div>
  )
}
