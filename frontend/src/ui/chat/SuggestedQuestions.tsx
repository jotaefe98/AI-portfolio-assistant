import { SUGGESTED_QUESTIONS } from '../../domain/conversation'
import { Chip } from '../design/Chip'

export function SuggestedQuestions({ onPick }: { onPick: (question: string) => void }) {
  return (
    <ul aria-label="Suggested questions" className="flex flex-wrap gap-2">
      {SUGGESTED_QUESTIONS.map((question) => (
        // On phones each question takes at most three quarters of the width, in smaller type.
        <li key={question} className="max-w-[75%] md:max-w-none">
          <Chip size="compact" onClick={() => onPick(question)}>
            {question}
          </Chip>
        </li>
      ))}
    </ul>
  )
}
