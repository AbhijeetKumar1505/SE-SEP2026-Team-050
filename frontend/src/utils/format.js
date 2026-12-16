const toDate = (d) => new Date(d.length === 10 ? `${d}T00:00` : d)

export const fmtDate = (d) => toDate(d).toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })

export const fmtTime = (t) => new Date(`1970-01-01T${t}`).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit' })

export const hoursLeft = (deadline) => Math.max(0, Math.ceil((new Date(deadline) - Date.now()) / 36e5))
export const today = () => new Date().toLocaleDateString('en-CA') // YYYY-MM-DD, local time
export const nowTime = () => new Date().toTimeString().slice(0, 5) // HH:MM, local time

export const isPastDuePlanned = (session) => {
  if (session.status !== 'Planned') return false
  if (session.plannedAt) return new Date(session.plannedAt).getTime() <= Date.now()
  const curDate = today()
  return session.date < curDate || (session.date === curDate && !!session.time && session.time <= nowTime())
}

// A UTC timestamp from the API as the local date (YYYY-MM-DD) and time (HH:MM) the forms use.
export const localDateTime = (iso) => {
  const d = new Date(iso)
  return { date: d.toLocaleDateString('en-CA'), time: d.toTimeString().slice(0, 5) }
}
// "Dr. Priya Sharma" -> "Priya": a title is not a first name.
const TITLES = new Set(['dr', 'prof', 'mr', 'mrs', 'ms', 'mx'])
export const firstName = (name) => {
  const words = name.trim().split(/\s+/)
  const first = words.find((w) => !TITLES.has(w.replace(/\.$/, '').toLowerCase()))
  return first ?? words[0]
}
export const daysSince = (d) => Math.max(0, Math.round((Date.now() - toDate(d)) / 864e5))
export const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`
export const fmtDateTime = (d) =>
  new Date(d).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit' })
export const initials = (name) =>
  name
    .split(' ')
    .map((w) => w[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()
