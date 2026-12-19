## 10. Limitations and future work

The platform does what the 24 user stories ask, and it runs. This chapter lists, as plainly as the rest of the report, what is missing or weaker than it should be, and what the team would do next.

### 10.1 Known limitations

| Limitation | Effect | What would fix it |
|---|---|---|
| The web app has no automated tests, and ESLint, Prettier and the production build do not run in CI | Frontend mistakes are caught only by hand: the browser checks of every page, and the people testing | Component tests (for example Vitest with React Testing Library), a few end-to-end browser tests of each role's main journey, and a frontend CI job that runs them with ESLint and the build |
| A student removed from IIC's roster, or a mentor removed after a misconduct case, can still log in until their token expires, up to 8 hours (issue #183) | US-15 is met (a removed student cannot sign up or submit a new problem), but a removed person can still see their own records | Refuse the login, and the token on its next use, for a removed student or mentor. First the team must decide what happens to an active mentorship when either side is removed |
| US-11's optional private note is not built. The session table has the column, and a test checks that a note would never be shown to anyone else, but no page or endpoint lets a user write one | One acceptance criterion of US-11 is not met; the rest of the story is | An optional field on the session form, saved and shown only to its author |
| Formal code review was thin | 53 pull requests, but recorded approvals on only 4; most were merged through the admin bypass after CI passed (Chapter 8) | Every pull request approved by a second member before it merges, with the admin bypass kept for emergencies |
| Free hosting | The API sleeps after 15 idle minutes and takes up to a minute to wake; scheduled checks run every 3 to 11 hours, not hourly; emails take a few minutes | A host that does not sleep and runs its own cron job, and a transactional email service with the programme's own domain |
| The free AI model | It can be slow or rate-limited, and its answers vary. The coach, fit notes and next steps then fall back to rules; the feedback summary has no rule-based version and simply does not appear | A paid model with a service level, and a rule-based summary of the feedback counts and session dates |
| Demo data with a public password | The hosted app must never hold real student data | Reseed before the showcase; in a real deployment, IIC accounts created by an administrator and no demo logins |
| The research sample | Five students and one alumnus, recruited through the team's own network; programme leadership was never interviewed, so US-19 is only partially validated | More interviews, including leadership, before a real roll-out |

### 10.2 Decided against, on purpose

| Idea | Why it was not built |
|---|---|
| A session summariser (F-24, Milestone 4 feedback) | The client asked that conversations stay confidential and that the platform store no record of what was said (US-11). A summary needs that content. IIC's AI summary of the feedback comments and session dates (US-24) is the closest safe alternative |
| Students choosing their own mentor, or an automatic match | The client requires IIC to approve every match ("automatic won't work"). The AI fit notes explain the ranking but never change it |
| Mentor ratings | The client ruled out a rating system; feedback is a progress status and a comment instead |

### 10.3 Future work

1. **Frontend testing and CI**, as in the first row above, because it is the largest gap.
2. **Close issue #183** once the team has agreed what removal means for an active mentorship.
3. **The private session note** for US-11.
4. **A second reviewer on every pull request.**
5. **Production hosting** for a real roll-out: an always-on API, its own scheduled job, a proper email domain, and backups of the database.
6. **Further AI help, still advisory:** suggestions for IIC on which expertise to recruit next, from the demand that the insights report already records (US-19).
7. **A pilot with IIC:** one mentoring cycle with real students and mentors, measured with the insights report, to check whether mentorships last longer and help more than the WhatsApp groups they replace.

<div class="page-break"></div>
