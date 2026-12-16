import { useState } from 'react'
import { Alert, Button, Col, ListGroup, Row } from 'react-bootstrap'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { explainFit } from '../../api/ai'
import { assignMentor, closeProblem, getEligibleMentors, getProblem, getRecommendations } from '../../api/iic'
import Details from '../../components/Details'
import Loading from '../../components/Loading'
import ReasonModal from '../../components/ReasonModal'
import Section from '../../components/Section'
import StatusBadge from '../../components/StatusBadge'
import Tags from '../../components/Tags'
import { LOW_CAPACITY } from '../../constants/iic'
import useFetch from '../../hooks/useFetch'
import { fmtDate, fmtDateTime } from '../../utils/format'
import ProgressButton from '../../components/ProgressButton'

export default function ReviewAssign() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [showAll, setShowAll] = useState(false)
  const [p] = useFetch(getProblem, id)
  const [mentors] = useFetch(showAll ? getEligibleMentors : getRecommendations, id)
  const [error, setError] = useState('')
  const [closing, setClosing] = useState(false)
  // AI fit notes for the listed mentors: null | 'writing' | { challenges: [text], notes: { [mentorId]: note } }
  const [notes, setNotes] = useState(null)
  const [assigning, setAssigning] = useState(null) // the mentor being assigned, while the request runs
  if (!p || !mentors) return <Loading />

  const { student } = p
  const assigned = ['Awaiting mentor', 'Mentor assigned'].includes(p.status) // a student has one mentor at a time
  const notesShown = notes && notes !== 'writing'
  const assign = (mentorId) => {
    setAssigning(mentorId)
    setError('')
    assignMentor(id, mentorId)
      .then(() => navigate('/iic'))
      .catch((e) => {
        setAssigning(null)
        setError(e.message)
      })
  }
  const explain = () => {
    setNotes('writing')
    explainFit(
      id,
      mentors.map((m) => m.id),
    )
      .then(setNotes)
      .catch((e) => {
        setNotes(null)
        setError(e.message)
      })
  }
  // The notes belong to the list they were written for.
  const toggleList = () => {
    setShowAll(!showAll)
    setNotes(null)
  }

  return (
    <>
      <Link to="/iic" className="small text-decoration-none">
        <i className="bi bi-arrow-left me-1" />
        Problem queue
      </Link>
      <div className="d-flex align-items-center gap-3 my-3">
        <h1 className="h3 mb-0">Review {student.name}’s problem</h1>
        <StatusBadge status={p.status} />
      </div>

      <Row className="g-4">
        <Col lg={6}>
          <Section title={`Submitted ${fmtDate(p.submittedAt)}`}>
            {p.reassignReason && (
              <Alert variant="danger" className="small">
                Needs reassignment: {p.reassignReason}
              </Alert>
            )}
            <Details
              items={[
                ['Student', `${student.name} · ${student.roll}`],
                ['Institute email', student.email],
                ['Level', student.level],
                ['CGPA', `${student.cgpa} (IIC only)`],
                ['Career interest', student.careerInterest],
                ['Completed courses', student.courses],
                ['Problem', p.problem],
                ['Hopes to achieve', p.goal],
                ['Guidance preferences', p.guidance.length ? <Tags tags={p.guidance} /> : 'None chosen'],
              ]}
            />
            <div className="my-3">
              <Tags tags={p.tags} />
            </div>
            {p.status !== 'Mentor assigned' && (
              <Button variant="outline-danger" size="sm" onClick={() => setClosing(true)}>
                Close this problem
              </Button>
            )}
          </Section>
        </Col>

        <Col lg={6}>
          {assigned ? (
            <Section title="Assigned mentor">
              <Details
                items={[
                  ['Mentor', p.mentor],
                  ['Assigned', fmtDate(p.assignedAt)],
                  p.status === 'Awaiting mentor' ? ['Waiting for a response by', fmtDateTime(p.respondBy)] : ['Status', 'Accepted'],
                ]}
              />
            </Section>
          ) : (
            <Section
              title={showAll ? 'All eligible mentors' : 'Recommended mentors'}
              action={
                <div className="d-flex flex-wrap justify-content-end gap-2">
                  {notesShown ? (
                    <Button size="sm" variant="outline-secondary" onClick={() => setNotes(null)}>
                      Hide AI notes
                    </Button>
                  ) : (
                    <ProgressButton
                      size="sm"
                      variant="outline-primary"
                      disabled={!mentors.length}
                      busy={notes === 'writing'}
                      ok={notes !== null}
                      onClick={explain}
                      busyLabel="Writing notes…"
                    >
                      <i className="bi bi-stars" />
                      Explain fit with AI
                    </ProgressButton>
                  )}
                  <Button size="sm" variant="outline-primary" onClick={toggleList}>
                    {showAll ? 'Back to recommendations' : 'Browse all eligible mentors'}
                  </Button>
                </div>
              }
            >
              {notesShown && (
                <>
                  <p className="small text-muted">
                    <i className="bi bi-stars text-primary me-1" />
                    AI notes explain the ranking; they don’t change it. Check each mentor’s profile before you assign.
                  </p>
                  {notes.challenges.length > 0 && (
                    <div className="reveal-mask small bg-primary-subtle text-primary-emphasis rounded-4 p-3 mb-3">
                      <strong>Challenges {student.name} is likely to meet (AI):</strong>
                      <ul className="mb-0 mt-1">
                        {notes.challenges.map((c) => (
                          <li key={c}>{c}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </>
              )}
              {error && (
                <Alert variant="danger" className="small">
                  {error}
                </Alert>
              )}
              {mentors.length < LOW_CAPACITY && (
                <Alert variant="warning" className="small">
                  {mentors.length === 0 ? 'No mentors have spare capacity.' : 'Few mentors have spare capacity.'}{' '}
                  <Link to="/iic/mentors">Ask available mentors to take on more.</Link>
                </Alert>
              )}
              <ListGroup variant="flush">
                {mentors.map((m, i) => (
                  <ListGroup.Item key={m.id} className="px-0 d-flex justify-content-between align-items-start gap-3">
                    <div>
                      <strong>
                        {!showAll && `${i + 1}. `}
                        {m.name}
                      </strong>
                      <div className="small text-muted">{m.headline}</div>
                      <div className="small">
                        Shared tags: {m.shared} · {m.load} of {m.capacity} mentees
                      </div>
                      <div className="small text-muted">
                        {m.availability} · {m.timezone}
                      </div>
                      <div className="small">
                        Mentoring style: {m.mentoringStyle || 'Not stated'}
                        {p.guidance.length > 0 && <> · Student prefers: {p.guidance.join(', ')}</>}
                      </div>
                      {notesShown && notes.notes[m.id] && (
                        <div
                          className="reveal-mask small bg-primary-subtle text-primary-emphasis rounded-4 p-2 px-3 mt-2"
                          style={{ '--reveal-delay': `${120 + i * 90}ms` }}
                        >
                          <i className="bi bi-stars me-1" />
                          <strong>Why this mentor (AI):</strong> {notes.notes[m.id]}
                        </div>
                      )}
                    </div>
                    <ProgressButton
                      size="sm"
                      busy={assigning === m.id}
                      disabled={assigning !== null && assigning !== m.id}
                      onClick={() => assign(m.id)}
                      busyLabel="Assigning…"
                    >
                      Assign
                    </ProgressButton>
                  </ListGroup.Item>
                ))}
              </ListGroup>
            </Section>
          )}
        </Col>
      </Row>

      <ReasonModal
        show={closing}
        title="Close this problem?"
        submitLabel="Close problem"
        onClose={() => setClosing(false)}
        onConfirm={(reason) => closeProblem(id, reason).then(() => navigate('/iic'))}
      >
        {student.name} is notified with your reason and can submit a new problem.
      </ReasonModal>
    </>
  )
}
