import type { z } from 'zod'
import { Problem, defaultMessage, type ProblemKind } from '../../domain/problems'

export interface RequestOptions<T> {
  /** Checks the response body; a mismatch is an 'unexpected' problem. */
  schema?: z.ZodType<T>
  body?: unknown
  signal?: AbortSignal
  /** Statuses whose body is a valid answer. Default: any 2xx. */
  accept?: readonly number[]
}

export interface HttpClient {
  request<T>(method: 'GET' | 'POST' | 'DELETE', path: string, options?: RequestOptions<T>): Promise<T>
}

type Fetch = (input: string, init: RequestInit) => Promise<Response>

function kindOf(status: number): ProblemKind {
  if (status === 401) return 'not-logged-in'
  if (status === 404) return 'not-found'
  if (status === 429) return 'limit-reached'
  if (status === 400 || status === 422) return 'invalid'
  if (status === 502 || status === 503 || status === 504) return 'unavailable'
  return 'unexpected'
}

async function detailOf(response: Response): Promise<string | undefined> {
  try {
    const body: unknown = await response.json()
    if (body && typeof body === 'object' && 'detail' in body && typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    // No JSON body: fall back to the default message.
  }
  return undefined
}

/**
 * The one place that talks HTTP. It sends the login cookie, checks every response
 * against its schema and turns failures into domain problems.
 */
export function createHttpClient(baseUrl: string, fetchFn?: Fetch): HttpClient {
  const send: Fetch = fetchFn ?? ((input, init) => globalThis.fetch(input, init))

  return {
    async request<T>(method: 'GET' | 'POST' | 'DELETE', path: string, options: RequestOptions<T> = {}) {
      let response: Response
      try {
        response = await send(`${baseUrl}${path}`, {
          method,
          credentials: 'include',
          signal: options.signal,
          headers: options.body === undefined ? undefined : { 'Content-Type': 'application/json' },
          body: options.body === undefined ? undefined : JSON.stringify(options.body),
        })
      } catch (error) {
        if (options.signal?.aborted) throw error
        throw new Problem('unavailable', defaultMessage('unavailable'))
      }

      const accepted = options.accept ? options.accept.includes(response.status) : response.ok
      if (!accepted) {
        const kind = kindOf(response.status)
        // Limits carry a message written for the person; other details are for developers.
        const detail = kind === 'limit-reached' ? await detailOf(response) : undefined
        throw new Problem(kind, detail ?? defaultMessage(kind))
      }
      if (!options.schema || response.status === 204) return undefined as T

      let body: unknown
      try {
        body = await response.json()
      } catch {
        throw new Problem('unexpected', defaultMessage('unexpected'))
      }
      const parsed = options.schema.safeParse(body)
      if (!parsed.success) throw new Problem('unexpected', defaultMessage('unexpected'))
      return parsed.data
    },
  }
}
