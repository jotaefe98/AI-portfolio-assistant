/** A source an answer cites: which document, and the exact words it relied on. */
export interface Source {
  chunkId: string
  documentTitle: string
  source: string
  quote: string
  /** The document's kind (career, project, job_ad, company); empty in older answers. */
  kind: string
  /** The section the quote comes from, as a heading path ("Results > Distance"). */
  section: string
  /** That section's text, which holds the quote. Empty in older answers. */
  context: string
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

/** How many earlier messages of a chat the assistant reads. Mirrors HISTORY_TURNS in the backend. */
export const REMEMBERED_MESSAGES = 20

/** Questions a hiring team often starts with. Picked by hand; not tailored per company yet. */
export const SUGGESTED_QUESTIONS = [
  'Tell me about the personal projects the candidate has built.',
  'What were the candidate’s responsibilities at their last startup?',
  'How does this assistant keep model costs under control?',
  'How is each company’s data kept separate?',
] as const
