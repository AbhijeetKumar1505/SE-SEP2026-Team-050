import { camelize } from './casing'
import { request } from './client'
import { ruleBasedCoach } from './problemCoach'
import { getTags } from './tags'

// The AI features. AI output only advises: the user decides what to do with it.
// The server holds the model call, so nothing but the fields below leaves the browser.

const tagName = (t) => (typeof t === 'string' ? t : t?.name)

// Names of IIC's active tags, or null if the list can't be loaded.
async function activeTagNames() {
  try {
    const tags = await getTags()
    return tags.filter((t) => t.active).map((t) => t.name)
  } catch {
    return null
  }
}

// S2 Problem coach: suggested tags (from IIC's active list) and hints. Only the description is sent;
// the server knows which tags are active.
// Route: POST /api/ai/problem-coach -> { tags, hints }
export async function checkProblemFromApi(text) {
  return camelize(await request('/api/ai/problem-coach', { method: 'POST', body: { description: text } }))
}

// What the submit page calls. If the AI call fails, is rate-limited or isn't configured
// (any error, or an unusable answer), the rule-based suggestions are returned instead, so the
// student can always go on. Results are limited to active tags and at most 5.
export async function checkProblem(text) {
  const active = await activeTagNames()
  try {
    const result = await checkProblemFromApi(text)
    if (!result || !Array.isArray(result.tags) || !Array.isArray(result.hints)) throw new Error('Unusable answer')
    const allowed = active && new Set(active.map((n) => n.toLowerCase()))
    const tags = result.tags.filter((t) => !allowed || allowed.has(String(tagName(t)).toLowerCase())).slice(0, 5)
    return { ...result, tags }
  } catch {
    return ruleBasedCoach(text, active ?? [])
  }
}

// I2 mentor fit notes: the challenges the student is likely to meet (SCRUM-189), and { [mentorId]: note }.
// They explain the ranking; they never change it.
// Route: POST /api/ai/mentor-fit -> { challenges: ["..."], notes: { "<mentor_id>": "..." } }
// The API takes whole numbers only (a string ID gets 422), and the page's ID comes from the URL as text.
export async function explainFit(problemId, mentorIds) {
  const d = await request('/api/ai/mentor-fit', {
    method: 'POST',
    body: { problem_id: Number(problemId), mentor_ids: mentorIds.map(Number) },
  })
  // notes are keyed by mentor id: deliberately not run through camelize()
  return { challenges: d.challenges ?? [], notes: d.notes }
}

// Suggested next steps for a mentorship (SCRUM-190). Nothing is saved: the student or mentor adds the
// ones they want with addStep(). Only the mentorship's participants can ask.
// Route: POST /api/ai/mentorships/<id>/next-steps -> { steps: ["..."], source }
export async function suggestNextSteps(mentorshipId) {
  return request(`/api/ai/mentorships/${mentorshipId}/next-steps`, { method: 'POST' })
}

// I8 summary of both sides' feedback and the session pattern.
// Route: POST /api/ai/mentorships/<id>/summary -> { summary, feedback_count }
export async function summariseMentorship(id) {
  const d = await request(`/api/ai/mentorships/${id}/summary`, { method: 'POST' })
  return { summary: d.summary, feedbackCount: d.feedback_count }
}
