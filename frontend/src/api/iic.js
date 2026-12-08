// IIC-side API. Each call goes through the shared request() wrapper in client.js.
// The backend stays snake_case; this layer maps responses to the camelCase shapes the IIC
// pages expect, and request bodies to the backend's snake_case fields.
//
// The server owns: mentor ranking, monitoring flags, "who did it" (taken from the JWT) and
// audit logging. See BACKEND_CONTRACT.md for the routes.
import { camelize, snakeify } from './casing'
import { request } from './client'
import { CASE_TYPE, guidanceList, mapStep, PROBLEM_STATUS, PROGRESS_FEEDBACK, SESSION_STATUS } from './student'

// ---- Label maps (backend value -> what the pages compare against and render) ----

const reverse = (map) => Object.fromEntries(Object.entries(map).map(([label, value]) => [value, label]))
const PROGRESS_LABEL = reverse(PROGRESS_FEEDBACK)
const CASE_TYPE_LABEL = reverse(CASE_TYPE)

const MENTOR_STATUS = {
  pending_verification: 'Pending verification',
  verified: 'Verified – not activated',
  active: 'Active',
  removed: 'Removed',
}

const CASE_STATUS = {
  open: 'Open',
  under_review: 'Open',
  decided: 'Decided',
  resolved: 'Decided',
}

// Backend flag_type -> the flag keys the monitoring page uses.
const FLAG = {
  reassignment_needed: 'reassign',
  first_session_overdue: 'firstSession',
  inactive: 'inactive',
  feedback_overdue: 'feedback',
  wellbeing: 'wellbeing',
}

const progressLabel = (value) => PROGRESS_LABEL[value] ?? value ?? null

// ---- Mappers ----

const mapProblem = (p) => ({
  id: p.id,
  status: PROBLEM_STATUS[p.status] ?? p.status,
  submittedAt: p.submitted_at,
  problem: p.description,
  tags: p.tags,
  goal: p.desired_outcome,
  guidance: guidanceList(p.guidance_preferences), // list of chosen options (US-20), shown to IIC only
  closeReason: p.close_reason,
  student: camelize(p.student), // { name, roll, email, level, cgpa, careerInterest, courses }
  mentor: p.mentor, // the assigned mentor's name, if any
  assignedBy: p.assigned_by,
  assignedAt: p.assigned_at,
  reassignReason: p.reassign_reason,
  respondBy: p.respond_by,
})

const mapMentor = (m) => ({
  id: m.id,
  name: m.name,
  email: m.email,
  headline: m.headline ?? '',
  mentoringStyle: m.mentoring_style ?? '', // shown beside the student's guidance preferences (US-20)
  status: MENTOR_STATUS[m.status] ?? m.status,
  available: m.available,
  capacity: m.capacity,
  load: m.load,
  shared: m.shared_tags_count ?? 0, // tags shared with the problem (recommendations only)
  expertise: m.expertise ?? [],
  experience: m.experience ?? [],
  channel: m.channel,
  contact: m.contact,
  // A list of slots, such as ["Wednesday 19:00–20:00", "Sunday 11:00–12:00"], shown as one line.
  availability: Array.isArray(m.availability) ? m.availability.join(', ') : m.availability,
  timezone: m.timezone ?? m.time_zone,
  capacityRequested: !!m.capacity_requested,
  verifiedBy: m.verified_by,
  verifiedAt: m.verified_at,
})

const mapImport = (r) =>
  r && {
    file: r.file,
    by: r.imported_by,
    at: r.imported_at,
    added: r.added,
    updated: r.updated,
    errors: r.errors ?? [], // [{ row, reason }]
  }

const mapRow = (r) => ({
  id: r.id,
  student: r.student,
  mentor: r.mentor,
  startedAt: r.started_at,
  logged: r.logged,
  confirmed: r.confirmed,
  lastSession: r.last_session ?? null,
  progress: progressLabel(r.progress),
  comment: r.comment,
  flags: (r.flags ?? []).map((f) => FLAG[f] ?? f),
  caseId: r.case_id ?? null,
})

const mapAudit = (e) => ({
  id: e.id,
  at: e.created_at,
  text: `${e.actor?.email ?? 'System'} ${e.action.replace(/_/g, ' ')}${e.details ? `: ${e.details}` : ''}`,
})

// A case in the monitoring list, or the full case (I6). The student or the mentor can raise one
// (a mentor can report a concern), so "the other side" is whoever didn't raise it.
const mapCase = (c) => {
  const reporter = c.reporter ?? 'student'
  return {
    id: c.id,
    mentorshipId: c.mentorship_id,
    caseType: c.case_type, // change, end or misconduct
    type: CASE_TYPE_LABEL[c.case_type] ?? c.case_type,
    status: CASE_STATUS[c.status] ?? c.status,
    open: c.status === 'under_review',
    student: c.student,
    mentor: c.mentor,
    openedAt: c.opened_at,
    reporter,
    reporterName: reporter === 'mentor' ? c.mentor : c.student,
    otherSide: reporter === 'mentor' ? 'student' : 'mentor',
    otherName: reporter === 'mentor' ? c.student : c.mentor,
    details: c.details,
    otherResponse: c.other_party_response ?? '',
    decision: c.decision ?? null,
    decisionReason: c.decision_reason ?? null,
    decidedBy: c.decided_by ?? null,
    resolvedAt: c.resolved_at ?? null,
    mentorship: c.mentorship ? mapRow(c.mentorship) : null,
    history: (c.history ?? []).map(mapAudit),
  }
}

// ---- I1 / I2: problem queue and assignment ----

// Reassignments first, then oldest first.
export async function getQueue() {
  const d = await request('/api/problems/queue')
  return { problems: d.problems.map(mapProblem) }
}

// Opening a "submitted" problem moves it to "under_review".
export async function getProblem(id) {
  return mapProblem(await request(`/api/problems/${id}`))
}

// Up to 4 ranked mentors.
export async function getRecommendations(id) {
  const mentors = await request(`/api/matching/problems/${id}/recommendations`)
  return mentors.map(mapMentor)
}

// Every assignable mentor, ranked.
export async function getEligibleMentors(id) {
  const mentors = await request(`/api/matching/problems/${id}/eligible-mentors`)
  return mentors.map(mapMentor)
}

// The server enforces one mentor per student and the mentor's capacity (409 with a message).
export async function assignMentor(id, mentorId) {
  return request(`/api/problems/${id}/assign`, { method: 'POST', body: { mentor_id: mentorId } })
}

export async function closeProblem(id, reason) {
  return request(`/api/problems/${id}/close`, { method: 'POST', body: { reason } })
}

// ---- I3: mentor pool ----

// Every mentor, with load and capacity_requested.
export async function getMentors() {
  const mentors = await request('/api/mentors')
  return mentors.map(mapMentor)
}

// Asks an available mentor to take one more student; they answer from their dashboard.
export async function requestCapacity(mentorId) {
  return request(`/api/mentors/${mentorId}/capacity-requests`, { method: 'POST' })
}

// The server emails the 7-day activation link. In development it may also return it as
// `activation_link`, so the prototype can still open it.
export async function verifyMentor(id, expertise) {
  const d = await request(`/api/mentors/${id}/verify`, { method: 'POST', body: { expertise } })
  return { link: d?.activation_link }
}

// The previous link stops working.
export async function resendActivation(id) {
  const d = await request(`/api/mentors/${id}/resend-activation`, { method: 'POST' })
  return { link: d?.activation_link }
}

export async function addMentor({ name, email, headline }) {
  return request('/api/mentors', { method: 'POST', body: { name, email, headline } })
}

// The page parses the CSV; the rows are sent as JSON and the server validates each one.
export async function importMentors(rows, file) {
  const d = await request('/api/mentors/import', {
    method: 'POST',
    body: {
      file,
      rows: rows.map((r) => ({
        name: r.name,
        email: r.email,
        expertise_tags: r['expertise tags'],
        experience: r.experience,
      })),
    },
  })
  return mapImport(d)
}

// ---- I4: roster ----

export async function getRoster() {
  const d = await request('/api/students/roster')
  return {
    students: d.students.map((s) => ({
      id: s.id,
      name: s.name,
      roll: s.roll,
      email: s.email,
      signedUp: s.signed_up,
      profileComplete: s.profile_complete,
    })),
    lastImport: mapImport(d.last_import),
  }
}

export async function importRoster(rows, file) {
  const d = await request('/api/students/roster/import', {
    method: 'POST',
    body: {
      file,
      rows: rows.map((r) => ({
        name: r.name,
        roll_number: r['roll number'],
        institute_email: r['institute email'],
      })),
    },
  })
  return mapImport(d)
}

// Blocks sign-up and new problems for that student.
export async function removeStudent(id, reason) {
  return request(`/api/students/roster/${encodeURIComponent(id)}/remove`, { method: 'POST', body: { reason } })
}

// ---- I5: monitoring ----

// Flags are computed on the server from the live timing windows (I7), including "feedback"
// (Feedback overdue, 7 days). Returns { rows, cases, settings, dailyChecks }, flagged rows first.
export async function getMonitoring() {
  const d = await request('/api/monitoring')
  return {
    rows: d.rows.map(mapRow),
    cases: d.cases.map(mapCase),
    settings: camelize(d.settings),
    dailyChecks: camelize(d.daily_checks),
  }
}

// ---- I8: one mentorship's feedback from both sides, with the AI wellbeing flag ----

// Dates and durations only: IIC never sees what was discussed. The goal and next steps are
// included so IIC can read them (US-06).
export async function getMentorshipReview(id) {
  const m = await request(`/api/monitoring/mentorships/${id}/review`)
  return {
    id: m.id,
    status: m.status, // active, or ended (an ended mentorship stays listed while its wellbeing flag is open)
    student: m.student,
    mentor: m.mentor,
    startedAt: m.started_at,
    caseId: m.case_id ?? null,
    goal: m.goal ?? '',
    steps: (m.steps ?? []).map(mapStep),
    sessions: m.sessions.map((s) => ({
      id: s.id,
      date: s.date,
      duration: s.duration,
      status: SESSION_STATUS[s.status] ?? s.status,
      confirmed: s.confirmed,
    })),
    feedback: m.feedback.map((f) => ({
      id: f.id,
      date: f.date,
      from: f.from,
      progress: progressLabel(f.progress),
      comment: f.comment,
    })),
    flag: camelize(m.flag) ?? null, // { feedbackId, quote, why, source: model | rules, status: open | reviewed | dismissed }
    history: (m.history ?? []).map(mapAudit),
  }
}

// IIC's answer to the flag: 'reviewed' (will follow up) or 'dismissed' (not a concern).
// The AI never contacts anyone or changes the mentorship.
export async function resolveWellbeingFlag(id, outcome) {
  return request(`/api/monitoring/mentorships/${id}/wellbeing-flag/resolve`, { method: 'POST', body: { outcome } })
}

// ---- I6: cases ----

// Adds who raised it, the other side's response, the decision, the history and the mentorship at a glance.
export async function getCase(id) {
  return mapCase(await request(`/api/cases/${id}`))
}

// The other participant's side, as IIC recorded it after speaking to them: the mentor's, or the
// student's when the mentor raised the case.
export async function saveOtherResponse(id, text) {
  return request(`/api/cases/${id}/response`, { method: 'PUT', body: { text } })
}

// decision is one of DECISIONS (constants/iic.js): no_change, reassign, end_mentorship or
// remove_mentor. The server applies the consequences (end the mentorship, return the problem to the
// queue, remove the mentor), notifies both participants and writes the audit entry.
export async function decideCase(id, { decision, reason }) {
  return request(`/api/cases/${id}/decide`, { method: 'POST', body: { decision, reason } })
}

// ---- I7: settings ----

// Timing values include the checkpoint interval and the feedback-overdue window (US-12).
export async function getSettings() {
  const [values, domains, audit] = await Promise.all([
    request('/api/settings/timing'),
    request('/api/settings/domains'),
    request('/api/audit?page_size=50'),
  ])
  return { values: camelize(values), domains, audit: audit.map(mapAudit) }
}

export async function updateSettings(values) {
  return request('/api/settings/timing', { method: 'PUT', body: snakeify(values) })
}

export async function addDomain(domain) {
  return request('/api/settings/domains', { method: 'POST', body: { domain } })
}

export async function removeDomain(domain) {
  return request(`/api/settings/domains/${encodeURIComponent(domain)}`, { method: 'DELETE' })
}
