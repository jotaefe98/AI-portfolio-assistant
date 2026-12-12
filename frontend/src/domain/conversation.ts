/** A source an answer cites: which document, and the exact words it relied on. */
export interface Source {
  chunkId: string
  documentTitle: string
  source: string
  quote: string
}

export type Confidence = 'low' | 'medium' | 'high'

export interface Question {
  role: 'user'
  text: string
}

export interface Answer {
  role: 'assistant'
  text: string
  /** False when the documents did not hold the answer, and it says so. */
  answered: boolean
  confidence: Confidence
  sources: Source[]
}

export type Message = Question | Answer

export interface ChatSummary {
  id: string
  title: string
  updatedAt: Date
}

export interface Chat {
  id: string
  title: string
  messages: Message[]
}

export interface Asked {
  chatId: string
  answer: Answer
}

/** The API refuses longer questions; the composer counts down near this limit. */
export const MAX_QUESTION_CHARS = 1000
export const COUNTER_FROM_CHARS = 900

export function canSend(text: string): boolean {
  const length = text.trim().length
  return length > 0 && length <= MAX_QUESTION_CHARS
}

/** A new chat's title before the API names it: the question on one line, shortened. */
export function titleFor(question: string, max = 80): string {
  const line = question.split(/\s+/).filter(Boolean).join(' ')
  if (line.length <= max) return line
  return `${line.slice(0, max - 1).replace(/\s+\S*$/, '')}…`
}

/** "just now", "5 minutes ago", "yesterday", "3 weeks ago". */
export function timeAgo(date: Date, now: Date = new Date()): string {
  const seconds = Math.round((date.getTime() - now.getTime()) / 1000)
  if (Math.abs(seconds) < 60) return 'just now'
  const format = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })
  const units: Array<[Intl.RelativeTimeFormatUnit, number]> = [
    ['minute', 60],
    ['hour', 60],
    ['day', 24],
    ['week', 7],
    ['month', 4.35],
    ['year', 12],
  ]
  let value = seconds / 60
  for (let i = 0; i < units.length; i++) {
    const [unit] = units[i]
    const next = units[i + 1]
    if (!next || Math.abs(value) < next[1]) return format.format(Math.round(value), unit)
    value /= next[1]
  }
  return format.format(Math.round(value), 'year')
}

/** Questions a hiring team often starts with. Picked by hand; not tailored per company yet. */
export const SUGGESTED_QUESTIONS = [
  'What has the candidate built with AI in production?',
  'Which project best shows backend and API skills?',
  'How does this assistant keep model costs under control?',
  'How is each company’s data kept separate?',
] as const
