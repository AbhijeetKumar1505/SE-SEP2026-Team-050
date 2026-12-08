// Session actions shared by the student and mentor workspaces. Each call goes through the
// shared request() wrapper in client.js. Backend stays snake_case; this layer maps request
// bodies to backend fields and responses to the camelCase display labels the pages render.
import { request } from './client'
import { SESSION_STATUS } from './student'

const sessionStatusValue = (label) => {
  for (const [key, value] of Object.entries(SESSION_STATUS)) {
    if (value === label) return key
  }
  return label
}

// A planned session's date and time are the user's local time. The API stores UTC, so they are sent as
// one timestamp with its offset (scheduled_at); sending "18:00" alone would be read as 18:00 UTC, which is
// 23:30 in India, and the reminder and the "must be in the future" check would be 5½ hours off.
// A held session is sent as its date and duration.
const sessionBody = (entry) => {
  const { status, date, time, ...rest } = entry
  const value = sessionStatusValue(status)
  if (value === 'planned' && date && time) {
    return { status: value, scheduled_at: new Date(`${date}T${time}`).toISOString(), ...rest }
  }
  return { status: value, date, ...rest }
}

// ---- Next steps ----

export async function addStep(id, text) {
  return request(`/api/mentorships/${id}/steps`, { method: 'POST', body: { text } })
}

export async function toggleStep(id, stepId) {
  return request(`/api/mentorships/${id}/steps/${stepId}/toggle`, { method: 'POST' })
}

export async function deleteStep(id, stepId) {
  return request(`/api/mentorships/${id}/steps/${stepId}`, { method: 'DELETE' })
}

// ---- Sessions ----

export async function addSession(id, entry, role) {
  void role // the server records the actor from the JWT
  return request('/api/sessions', {
    method: 'POST',
    body: { mentorship_id: id, ...sessionBody(entry) },
  })
}

export async function updateSession(id, sessionId, values, role) {
  void role // the server records the actor from the JWT
  return request(`/api/sessions/${sessionId}`, {
    method: 'PUT',
    body: sessionBody(values),
  })
}

export async function confirmSession(id, sessionId) {
  return request(`/api/sessions/${sessionId}/confirm`, { method: 'POST' })
}

export async function cancelSession(id, sessionId) {
  return request(`/api/sessions/${sessionId}/cancel`, { method: 'POST' })
}
