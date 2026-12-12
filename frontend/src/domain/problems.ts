/**
 * Why a request to the API did not succeed, in terms the app can act on. Nothing above the
 * adapters knows about HTTP status codes.
 */
export type ProblemKind =
  | 'not-logged-in' // the session is missing, ended or expired
  | 'not-found' // it does not exist, or is not yours
  | 'limit-reached' // a rate limit or spend cap: the message says which, kindly
  | 'invalid' // the request was refused as invalid
  | 'unavailable' // the network, the API or the model is down: worth retrying
  | 'unexpected' // anything else, including a response that broke the contract

export class Problem extends Error {
  readonly kind: ProblemKind

  constructor(kind: ProblemKind, message: string) {
    super(message)
    this.name = 'Problem'
    this.kind = kind
  }
}

const DEFAULT_MESSAGES: Record<ProblemKind, string> = {
  'not-logged-in': 'Your session has ended. Open your login link again.',
  'not-found': 'That could not be found.',
  'limit-reached': 'You have reached a limit. Please try again later.',
  invalid: 'That request was not accepted.',
  unavailable: 'Jotabot is not reachable right now. Please try again in a moment.',
  unexpected: 'Something went wrong. Please try again.',
}

export function defaultMessage(kind: ProblemKind): string {
  return DEFAULT_MESSAGES[kind]
}

/** The problem behind any thrown value: unknown errors count as unexpected. */
export function asProblem(error: unknown): Problem {
  return error instanceof Problem ? error : new Problem('unexpected', defaultMessage('unexpected'))
}
