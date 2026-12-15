export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public details: Record<string, unknown> | null = null,
  ) {
    super(message)
  }

  /** Messages keyed by form field, when the server knows which field is wrong. */
  get fields(): Record<string, string> {
    return (this.details?.fields as Record<string, string>) ?? {}
  }
}

/** Splits an error into messages for single fields and one for the whole form. */
export function formErrors(error: Error | null) {
  const fields = error instanceof ApiError ? error.fields : {}
  // Rules that involve more than one field come back under "body".
  const general = fields.body ?? (Object.keys(fields).length > 0 ? undefined : error?.message)
  return { fields, general }
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(
      0,
      'network',
      'Cannot reach the server. Check your connection and try again.',
    )
  }

  if (response.status === 204) return undefined as T
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const error = data?.error
    throw new ApiError(
      response.status,
      error?.code ?? 'unknown',
      error?.message ?? 'The server is not responding properly. Try again in a minute.',
      error?.details,
    )
  }
  return data as T
}

/** Screens about orders check for changes this often, so nobody acts on an old status. */
export const LIVE_REFRESH = 5000

export const api = {
  get: <T>(path: string, params: Record<string, string | number | boolean | undefined> = {}) => {
    const query = new URLSearchParams()
    for (const [key, value] of Object.entries(params)) {
      if (value !== undefined && value !== '') query.set(key, String(value))
    }
    return request<T>('GET', query.size ? `${path}?${query}` : path)
  },
  post: <T>(path: string, body: unknown = {}) => request<T>('POST', path, body),
  put: <T>(path: string, body: unknown) => request<T>('PUT', path, body),
}
