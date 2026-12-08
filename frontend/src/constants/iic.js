export const PROBLEM_STATUSES = ['Reassignment needed', 'Submitted', 'Under review', 'Awaiting mentor']
export const LOW_CAPACITY = 2 // fewer recommended mentors than this suggests asking for more capacity
export const MENTOR_STATUSES = ['Pending verification', 'Verified – not activated', 'Active', 'Removed']

// Monitoring flags. hint() explains the rule using the live settings (I7).
export const FLAGS = {
  reassign: { label: 'Reassignment needed', hint: () => 'Also pinned in the problem queue' },
  firstSession: { label: 'First session overdue', hint: (s) => `${s.firstSessionDays}+ days since acceptance` },
  inactive: { label: 'Inactive', hint: (s) => `${s.inactiveDays}+ days without a held session` },
  feedback: { label: 'Feedback overdue', hint: (s) => `${s.feedbackOverdueDays}+ days past the checkpoint` },
  wellbeing: { label: 'Wellbeing check (AI)', hint: () => 'AI flagged a feedback comment for IIC to read' },
}

// IIC's decision on a case (US-18). The values are the API's. Removing a mentor is only for a
// concern, and only once IIC has recorded the mentor's side.
export const DECISIONS = [
  { value: 'no_change', label: 'No change', hint: 'The case is closed and the mentorship continues.' },
  { value: 'reassign', label: 'Reassign', hint: 'The mentorship ends and the problem returns to the queue for a new mentor.' },
  { value: 'end_mentorship', label: 'End the mentorship', hint: 'The mentorship ends and the problem is closed: no new mentor.' },
  {
    value: 'remove_mentor',
    label: 'Remove mentor',
    hint: 'Takes the mentor out of the pool and ends all of their mentorships. Their students return to the queue.',
    concernOnly: true,
  },
]

export const TIMING_FIELDS = [
  { name: 'acceptHours', max: 720, label: 'Mentor must accept or decline within', unit: 'hours' },
  { name: 'reminderHours', max: 720, label: 'Remind the mentor after', unit: 'hours' },
  { name: 'firstSessionDays', max: 90, label: 'Flag a missing first session after', unit: 'days' },
  { name: 'inactiveDays', max: 90, label: 'Flag as inactive after no held session for', unit: 'days' },
  { name: 'reassignDays', max: 90, label: 'Reassign if still inactive after a further', unit: 'days' },
  { name: 'feedbackDays', max: 90, label: 'Progress feedback every', unit: 'days' },
  { name: 'feedbackOverdueDays', max: 90, label: 'Flag feedback overdue after', unit: 'days' },
  { name: 'defaultCapacity', max: 20, label: 'Default mentor capacity', unit: 'students' },
]
