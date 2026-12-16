// [path, label, pages under it] per role. A link also counts as current on its pages, so the
// navigation shows where a detail page belongs: a problem under "Problem queue", for example.
export const NAV_LINKS = {
  student: [
    ['/student', 'My problem', ['/student/problem']],
    ['/student/mentorship', 'Mentorship'],
    ['/student/profile', 'Profile'],
  ],
  mentor: [
    ['/mentor', 'Dashboard', ['/mentor/mentorships']],
    ['/mentor/availability', 'Availability & contact'],
  ],
  iic: [
    ['/iic', 'Problem queue', ['/iic/problems']],
    ['/iic/mentors', 'Mentor pool'],
    ['/iic/students', 'Registered students'],
    ['/iic/monitoring', 'Monitoring', ['/iic/mentorships', '/iic/cases']],
    ['/iic/settings', 'Settings'],
  ],
  leadership: [['/leadership', 'Programme insights']],
}

export const ROLE_LABELS = { student: 'Student', mentor: 'Mentor', iic: 'IIC', leadership: 'Leadership' }
