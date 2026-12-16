import { useState } from 'react'
import { Alert, Button, Col, Form, Row } from 'react-bootstrap'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { useForm, useWatch } from 'react-hook-form'
import { decideCase, getCase, saveOtherResponse } from '../../api/iic'
import AuditLog from '../../components/AuditLog'
import Details from '../../components/Details'
import Field from '../../components/Field'
import Loading from '../../components/Loading'
import Pill from '../../components/Pill'
import Section from '../../components/Section'
import { DECISIONS, FLAGS } from '../../constants/iic'
import useFetch from '../../hooks/useFetch'
import { showApiErrors } from '../../utils/apiErrors'
import { fmtDate, fmtDateTime } from '../../utils/format'
import { required } from '../../utils/rules'
import ProgressButton from '../../components/ProgressButton'

// I6: IIC reads a case, records the other participant's side, and decides (US-18).

const reasonRule = { ...required('A reason is required.', 500), minLength: { value: 10, message: 'Please give at least 10 characters.' } }
const DECISION_LABEL = Object.fromEntries(DECISIONS.map((d) => [d.value, d.label]))
const capital = (s) => s[0].toUpperCase() + s.slice(1)

export default function CaseDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [c, reload] = useFetch(getCase, id)
  const response = useForm({ values: c ? { text: c.otherResponse } : undefined })
  const decision = useForm()
  const chosen = useWatch({ control: decision.control, name: 'decision' })
  const [responseError, setResponseError] = useState('')
  const [decisionError, setDecisionError] = useState('')
  if (!c) return <Loading />

  const m = c.mentorship
  // Removing the mentor answers a student's concern about them, never a change or end request.
  const canRemove = c.caseType === 'misconduct' && c.reporter === 'student'
  const choices = DECISIONS.filter((d) => !d.concernOnly || canRemove)
  const responseMissing = chosen === 'remove_mentor' && !c.otherResponse

  // A refusal from the API is shown on its form: field errors under their fields, anything else
  // (such as "IIC has already decided this case.") above them.
  const saveResponse = async ({ text }) => {
    setResponseError('')
    try {
      await saveOtherResponse(id, text.trim())
    } catch (e) {
      setResponseError(showApiErrors(e, response.setError, { text: 'text' }))
      return
    }
    reload()
  }
  const decide = async (values) => {
    setDecisionError('')
    try {
      await decideCase(id, values)
    } catch (e) {
      setDecisionError(showApiErrors(e, decision.setError, { decision: 'decision', reason: 'reason' }))
      return
    }
    navigate('/iic/monitoring')
  }

  return (
    <>
      <Link to="/iic/monitoring" className="small text-decoration-none">
        <i className="bi bi-arrow-left me-1" />
        Monitoring
      </Link>
      <div className="d-flex flex-wrap align-items-center gap-2 mt-3 mb-1">
        <h1 className="h3 mb-0">
          {c.type}: {c.student} and {c.mentor}
        </h1>
        <Pill tone={c.open ? 'warning' : 'secondary'}>{c.status}</Pill>
      </div>
      <p className="text-muted">
        Case {c.id}, opened by {c.reporterName} ({c.reporter}) on {fmtDate(c.openedAt)}
      </p>

      <Row className="g-4">
        <Col lg={7}>
          <Section title={`${capital(c.reporter)}’s submission`}>
            <p className="mb-1">
              <strong>Request:</strong> {c.type}
            </p>
            <p className="mb-0">{c.details}</p>
          </Section>

          <Section title={`${capital(c.otherSide)}’s side`}>
            {c.open ? (
              <Form onSubmit={response.handleSubmit(saveResponse)} noValidate>
                {responseError && <Alert variant="danger">{responseError}</Alert>}
                <Field
                  label={`Recorded by IIC after speaking to ${c.otherName}`}
                  as="textarea"
                  rows={3}
                  error={response.formState.errors.text}
                  {...response.register('text', required(`Write what ${c.otherName} said.`, 1000))}
                />
                <ProgressButton
                  type="submit"
                  variant="outline-primary"
                  size="sm"
                  disabled={!response.formState.isDirty}
                  busy={response.formState.isSubmitting}
                  ok={response.formState.isSubmitSuccessful}
                  doneLabel="Saved"
                >
                  Save response
                </ProgressButton>
              </Form>
            ) : (
              <p className={c.otherResponse ? 'mb-0' : 'text-muted mb-0'}>{c.otherResponse || 'Not recorded.'}</p>
            )}
          </Section>

          {c.open ? (
            <Section title="Decision">
              <Form onSubmit={decision.handleSubmit(decide)} noValidate>
                {decisionError && <Alert variant="danger">{decisionError}</Alert>}
                {choices.map((d) => (
                  <Form.Check
                    key={d.value}
                    type="radio"
                    id={`decision-${d.value}`}
                    value={d.value}
                    className="mb-2"
                    label={
                      <>
                        <strong>{d.label}</strong>
                        <span className="d-block small text-muted">{d.hint}</span>
                      </>
                    }
                    {...decision.register('decision', { required: 'Choose a decision.' })}
                  />
                ))}
                {decision.formState.errors.decision && (
                  <div className="text-danger small mb-2">{decision.formState.errors.decision.message}</div>
                )}
                {responseMissing && (
                  <Alert variant="warning" className="small mt-2 mb-0">
                    Record {c.mentor}’s side above before removing them.
                  </Alert>
                )}
                <Field
                  label="Reason"
                  as="textarea"
                  rows={3}
                  className="mt-3"
                  error={decision.formState.errors.reason}
                  {...decision.register('reason', reasonRule)}
                />
                <p className="small text-muted">Both participants are told the decision and the reason, and it is logged.</p>
                <ProgressButton
                  type="submit"
                  variant={chosen === 'remove_mentor' ? 'danger' : 'primary'}
                  disabled={responseMissing}
                  busy={decision.formState.isSubmitting}
                  ok={!decisionError}
                  busyLabel="Recording…"
                  doneLabel="Recorded"
                >
                  Record decision
                </ProgressButton>
              </Form>
            </Section>
          ) : (
            <Section title="Decision">
              <Details
                items={[
                  ['Decision', DECISION_LABEL[c.decision] ?? c.decision],
                  ['Reason', c.decisionReason],
                  ['Decided by', c.decidedBy ?? '—'],
                  ['Decided on', c.resolvedAt ? fmtDateTime(c.resolvedAt) : '—'],
                ]}
              />
            </Section>
          )}
        </Col>

        <Col lg={5}>
          {m && (
            <Section title="Mentorship at a glance">
              <Details
                items={[
                  ['Started', fmtDate(m.startedAt)],
                  ['Sessions', `${m.logged} logged · ${m.confirmed} confirmed`],
                  ['Last session', m.lastSession ? fmtDate(m.lastSession) : '—'],
                  ['Latest progress', m.progress ? `${m.progress}${m.comment ? `: ${m.comment}` : ''}` : '—'],
                  ['Flags', m.flags.map((f) => FLAGS[f]?.label ?? f).join(', ') || 'None'],
                ]}
              />
              <Link to={`/iic/mentorships/${m.id}`} className="small">
                Open the mentorship’s feedback review
              </Link>
            </Section>
          )}
          <Section title="History">
            {c.history.length ? <AuditLog entries={c.history} /> : <p className="text-muted small mb-0">Nothing recorded yet.</p>}
          </Section>
        </Col>
      </Row>
    </>
  )
}
