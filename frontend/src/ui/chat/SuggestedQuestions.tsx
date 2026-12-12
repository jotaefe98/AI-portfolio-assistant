import { SUGGESTED_QUESTIONS } from '../../domain/conversation'
import { Chip } from '../design/Chip'

export function SuggestedQuestions({ onPick }: { onPick: (question: string) => void }) {
  return (
    <ul aria-label="Suggested questions" className="flex flex-wrap gap-2">
      {SUGGESTED_QUESTIONS.map((question) => (
        <li key={question}>
          <Chip onClick={() => onPick(question)}>{question}</Chip>
        </li>
      ))}
    </ul>
  )
}
