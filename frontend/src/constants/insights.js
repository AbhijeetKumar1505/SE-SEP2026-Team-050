export const RANGES = [
  { value: '3m', label: 'Last 3 months' },
  { value: '6m', label: 'Last 6 months' },
  { value: '12m', label: 'Last 12 months' },
]

// Blue vs orange, so the two series stay distinguishable for colour-blind readers, in the brand's deep
// sky and deep apricot: both reach the 3:1 contrast that chart marks need on white (7.0:1 and 3.8:1),
// and they differ in lightness too.
export const SERIES = {
  problems: { label: 'Problems submitted', color: '#275a96' },
  mentors: { label: 'Mentors available', color: '#c86a46' },
}

export const OUTCOMES = [
  { key: 'goalMet', label: 'Goal met', tone: 'success' },
  { key: 'someProgress', label: 'Some progress', tone: 'primary' },
  { key: 'noProgress', label: 'No progress', tone: 'secondary' },
  { key: 'noFeedback', label: 'No feedback given', tone: 'warning' }, // ended before any progress feedback
]
