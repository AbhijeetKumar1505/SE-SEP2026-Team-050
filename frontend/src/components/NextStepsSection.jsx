import { useState } from 'react'
import { Alert, Button, ListGroup } from 'react-bootstrap'
import { suggestNextSteps } from '../api/ai'
import { addStep, deleteStep, toggleStep } from '../api/mentorship'
import NextSteps from './NextSteps'
import Pill from './Pill'
import ProgressButton from './ProgressButton'
import Section from './Section'

// Next steps card, shared by mentor and student. "Suggest next steps" asks the AI for ideas (SCRUM-190):
// they stay optional, and nothing is saved until someone adds one.
export default function NextStepsSection({ mentorshipId, steps, onChange }) {
  const [suggestions, setSuggestions] = useState(null) // null | 'thinking' | [text]
  const [error, setError] = useState('')
  const act = (fn, ...args) => fn(mentorshipId, ...args).then(onChange)

  const suggest = () => {
    setSuggestions('thinking')
    setError('')
    suggestNextSteps(mentorshipId)
      .then((d) => setSuggestions(d.steps))
      .catch((e) => {
        setSuggestions(null)
        setError(e.message)
      })
  }
  const addSuggestion = (text) =>
    act(addStep, text)
      .then(() => setSuggestions((list) => (Array.isArray(list) ? list.filter((t) => t !== text) : list)))
      .catch((e) => setError(e.message))

  return (
    <Section
      title={`Next steps · ${steps.filter((s) => s.done).length} of ${steps.length} done`}
      action={
        <ProgressButton
          size="sm"
          variant="outline-primary"
          busy={suggestions === 'thinking'}
          ok={!error}
          onClick={suggest}
          busyLabel="Thinking…"
          doneLabel="Suggested"
        >
          <i className="bi bi-stars" />
          Suggest next steps
        </ProgressButton>
      }
    >
      <NextSteps
        steps={steps}
        onToggle={(sid) => act(toggleStep, sid)}
        onAdd={(text) => act(addStep, text)}
        onDelete={(sid) => act(deleteStep, sid)}
      />
      {error && (
        <Alert variant="danger" className="small mt-3 mb-0">
          {error}
        </Alert>
      )}
      {Array.isArray(suggestions) && (
        <div className="reveal-mask border border-primary-subtle bg-primary-subtle rounded-4 p-3 mt-3">
          <div className="d-flex align-items-center gap-2">
            <Pill tone="primary">
              <i className="bi bi-stars me-1" />
              AI
            </Pill>
            <strong className="small">Suggested next steps</strong>
            <Button variant="link" size="sm" className="ms-auto p-0 text-decoration-none" onClick={() => setSuggestions(null)}>
              Dismiss
            </Button>
          </div>
          <p className="small text-muted mt-1 mb-2">
            Optional ideas from the goal, the problem and the steps so far. Nothing is saved until you add one.
          </p>
          {suggestions.length ? (
            <ListGroup variant="flush">
              {suggestions.map((text) => (
                <ListGroup.Item key={text} className="px-0 bg-transparent d-flex justify-content-between align-items-center gap-3">
                  <span className="small">{text}</span>
                  <Button size="sm" variant="outline-primary" onClick={() => addSuggestion(text)}>
                    Add
                  </Button>
                </ListGroup.Item>
              ))}
            </ListGroup>
          ) : (
            <p className="small mb-0">Every suggestion is on your list now.</p>
          )}
        </div>
      )}
    </Section>
  )
}
