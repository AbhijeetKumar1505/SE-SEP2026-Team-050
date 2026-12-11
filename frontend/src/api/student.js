// Student-side API. Each call goes through the shared request() wrapper in client.js.
// The backend stays snake_case; this layer maps responses to the camelCase shapes the
// student pages expect, and request bodies to the backend's snake_case fields.
import { camelize } from './casing'
import { request } from './client'
import { localDateTime } from '../utils/format'

// Backend status short names -> the display labels the pages render (see constants/status.js).
export const PROBLEM_STATUS = {
  submitted: 'Submitted',
  under_review: 'Under review',
  awaiting_mentor: 'Awaiting mentor',
  mentor_assigned: 'Mentor assigned',
  reassignment_needed: 'Reassignment needed',
  closed: 'Closed by IIC',
  withdrawn: 'Withdrawn',
}

// Progress feedback labels -> backend values (and back when reading).
export const PROGRESS_FEEDBACK = {
  'No progress': 'no_progress',
  'Some progress': 'some_progress',
  'Goal met': 'goal_met',
}

export const CASE_TYPE = {
  'Request a different mentor': 'change',
  'End the mentorship': 'end',
  'Report a concern': 'misconduct',
}

// Session status short names -> display labels.
export const SESSION_STATUS = {
  planned: 'Planned',
  held: 'Held',
  cancelled: 'Cancelled',
}

const problemStatusLabel = (status) => PROBLEM_STATUS[status] ?? status

const sessionStatusLabel = (status) => SESSION_STATUS[status] ?? status

// US-20: guidance preferences are a list of options from a fixed list. Older records may still
// hold free text, so a string becomes a one-item list and nothing becomes [].
export const guidanceList = (value) => (Array.isArray(value) ? value : value ? [value] : [])

// US-06: a next step is open or done, and carries the date it was completed.
// Returns { id, text, status, done, completedAt, ... }. `done` stays for the pages that read it.
export const mapStep = (s) => {
  const step = camelize(s)
  return { ...step, done: step.status ? step.status === 'done' : !!step.done, completedAt: step.completedAt ?? null }
}

const mapProblem = (p) => ({
  id: p.id,
  status: problemStatusLabel(p.status),
  submittedAt: p.submitted_at,
  problem: p.description,
  tags: p.tags,
  goal: p.desired_outcome,
  guidance: guidanceList(p.guidance_preferences),
  closeReason: p.close_reason,
})

const mapMentor = (mentor) => ({
  name: mentor.name,
  headline: mentor.headline,
  channel: mentor.channel,
  contact: mentor.contact,
  availability: mentor.availability,
  timezone: mentor.timezone ?? mentor.time_zone,
  expertise: mentor.expertise,
  experience: mentor.experience,
})

// ---- Home ----

export async function getHome() {
  const data = await request('/api/students/me/home')
  return {
    problem: data.problem ? mapProblem(data.problem) : null,
    mentorship: data.mentorship ? { reachedOut: !!data.mentorship.reached_out, mentor: data.mentorship.mentor } : null,
    profile: data.profile
      ? {
          level: data.profile.level,
          careerInterest: data.profile.career_interest,
          courseCount: data.profile.course_count,
        }
      : null,
    acceptHours: data.accept_hours,
  }
}

// ---- S1: profile ----

export async function getProfile() {
  const p = await request('/api/students/me')
  return {
    name: p.name,
    roll: p.student_number,
    email: p.email,
    complete: p.complete,
    level: p.programme,
    cgpa: p.cgpa,
    courses: p.completed_courses,
    careerInterest: p.career_interest,
  }
}

export async function saveProfile({ level, cgpa, courses, careerInterest }) {
  return request('/api/students/me', {
    method: 'PUT',
    body: { programme: level, cgpa, completed_courses: courses, career_interest: careerInterest },
  })
}

// ---- S2 / S3: problem ----

export async function getSubmitStatus() {
  return request('/api/problems/me/status')
}

// US-20: the fixed list of guidance preferences a student can choose from, as plain labels.
// Route: GET /api/guidance-options -> { options: ["...", ...] } (strings or { id, label }).
export async function getGuidanceOptions() {
  const d = await request('/api/guidance-options')
  return (d.options ?? d).map((o) => (typeof o === 'string' ? o : (o.label ?? o.name)))
}

// `guidance` is an array of chosen options. An empty array (or none) is valid.
export async function submitProblem({ problem, tags, goal, guidance }) {
  return request('/api/problems', {
    method: 'POST',
    body: { description: problem, tags, desired_outcome: goal, guidance_preferences: guidanceList(guidance) },
  })
}

export async function updateProblem(id, values) {
  return request(`/api/problems/${id}`, {
    method: 'PUT',
    body: {
      description: values.problem,
      tags: values.tags,
      desired_outcome: values.goal,
      guidance_preferences: guidanceList(values.guidance),
    },
  })
}

export async function withdrawProblem(id) {
  return request(`/api/problems/${id}/withdraw`, { method: 'POST' })
}

// ---- S4 / S5: mentorship ----

// Shared by the student and mentor workspaces. Planned and held timestamps come from the API in UTC
// and are shown in the user's own time zone.
export const mapSession = (s) => ({
  id: s.id,
  date: s.date,
  time: s.time,
  plannedAt: s.status === 'planned' ? (s.planned_at ?? null) : null,
  ...(s.status === 'planned' && s.planned_at ? localDateTime(s.planned_at) : {}),
  ...(s.status === 'held' && s.held_at ? { date: localDateTime(s.held_at).date } : {}),
  duration: s.duration,
  topic: s.topic,
  channel: s.channel,
  link: s.link,
  status: sessionStatusLabel(s.status),
  confirmed: s.confirmed,
  loggedBy: s.logged_by,
})

export async function getMyMentorship() {
  const data = await request('/api/mentorships/me')
  if (!data.mentorship) return { mentorship: null }
  const m = data.mentorship
  return {
    mentorship: {
      id: m.id,
      startedAt: m.answered_at ?? m.assigned_at, // when the mentor accepted, as the mentor's page shows
      reachedOutAt: m.reached_out_at,
      goal: m.goal,
      steps: (m.steps ?? []).map(mapStep),
      sessions: m.sessions.map(mapSession),
      checkpointDue: m.checkpoint_due,
      caseOpen: m.case_open,
      topics: m.topics,
      mentor: mapMentor(m.mentor),
    },
  }
}

export async function markReachedOut(id) {
  return request(`/api/mentorships/${id}/reached-out`, { method: 'POST' })
}

export async function saveGoal(id, goal) {
  return request(`/api/mentorships/${id}`, { method: 'PUT', body: { goal } })
}

export async function submitFeedback(id, progress, comment) {
  return request('/api/feedback', {
    method: 'POST',
    body: { mentorship_id: id, progress_status: PROGRESS_FEEDBACK[progress], comment },
  })
}

// ---- S7: asks IIC to change or end the mentorship ----

export async function openCase(id, requestType, reason) {
  return request('/api/cases', {
    method: 'POST',
    body: { mentorship_id: id, case_type: CASE_TYPE[requestType], details: reason },
  })
}
