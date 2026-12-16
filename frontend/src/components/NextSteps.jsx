import { useState } from 'react'
import { Button, Form, InputGroup, ListGroup } from 'react-bootstrap'
import { useForm } from 'react-hook-form'
import { fmtDate } from '../utils/format'
import { required } from '../utils/rules'
import EmptyState from './EmptyState'

// Each step's ID and whether it is done, to spot what just changed.
const snapshot = (steps) => steps.map((s) => `${s.id}:${s.done}`).join('|')

// Checklist of agreed next steps, each with its completion date once done. Omit onToggle and onAdd for a
// read-only list (IIC); onDelete removes unchecked steps. A step that was just added, or ticked or
// unticked, pulses once to confirm the change was saved.
export default function NextSteps({ steps, onToggle, onAdd, onDelete }) {
  const [seen, setSeen] = useState(() => snapshot(steps))
  const [changed, setChanged] = useState([])
  const current = snapshot(steps)
  if (current !== seen) {
    const before = new Set(seen.split('|'))
    setChanged(steps.filter((s) => !before.has(`${s.id}:${s.done}`)).map((s) => s.id))
    setSeen(current)
  }
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm()
  const add = ({ text }) => {
    onAdd(text.trim())
    reset()
  }
  return (
    <>
      {!steps.length &&
        (onAdd ? (
          <EmptyState art="checklist" title="No next steps yet">
            Add the first thing you’ve agreed to do, or ask for suggestions.
          </EmptyState>
        ) : (
          <p className="text-muted">No next steps agreed yet.</p>
        ))}
      <ListGroup variant="flush">
        {steps.map((s) => (
          <ListGroup.Item
            key={s.id}
            className={`px-2 d-flex justify-content-between align-items-center ${changed.includes(s.id) ? 'pulse-confirm' : ''}`}
          >
            <div>
              <Form.Check
                id={s.id}
                checked={s.done}
                disabled={!onToggle}
                onChange={() => onToggle?.(s.id)}
                label={s.text}
                className={s.done ? 'text-muted text-decoration-line-through' : ''}
              />
              {s.done && s.completedAt && <div className="small text-muted ms-4">Done {fmtDate(s.completedAt)}</div>}
            </div>
            {onDelete && !s.done && (
              <Button variant="link" className="btn-icon text-danger" aria-label={`Delete “${s.text}”`} onClick={() => onDelete(s.id)}>
                <i className="bi bi-trash" />
              </Button>
            )}
          </ListGroup.Item>
        ))}
      </ListGroup>
      {onAdd && (
        <Form onSubmit={handleSubmit(add)} noValidate>
          <InputGroup className="mt-2" hasValidation>
            <Form.Control
              placeholder="Add a next step"
              aria-label="New next step"
              isInvalid={!!errors.text}
              {...register('text', required('Write a next step.', 200))}
            />
            <Button type="submit" variant="outline-primary">
              Add
            </Button>
            <Form.Control.Feedback type="invalid">{errors.text?.message}</Form.Control.Feedback>
          </InputGroup>
        </Form>
      )}
    </>
  )
}
