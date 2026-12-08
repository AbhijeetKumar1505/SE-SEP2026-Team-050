## Final Sprint Plan (Milestone 5)

The final sprint runs from **7 to 20 December 2026**. Milestone 5 is due on **20 December**. Sprint 2 finished the platform's features, so this sprint is for testing it end to end, fixing what that finds, deploying it, and the final deliverables. No new user story is planned.

### What Sprint 2 delivered

- **All fourteen Sprint 2 stories are done**, each with its backend, frontend and tests merged: US-06 to US-08, US-11 to US-13 and US-17 to US-24. With Sprint 1's ten, all 24 user stories from Milestone 1 are built. The board's Sprint 2 items are all Done ([project board](https://github.com/users/AbhijeetKumar1505/projects/2)).
- **The API** has 82 operations in `backend/openapi.yaml`, 42 of them for Sprint 2. Each operation names its user stories, and every one has at least one test case (see the [API test cases](01-api-test-cases.md)).
- **The tests** all pass in CI. The numbers and coverage are in the [pytest report](04-pytest-report.md).
- **Carried over from Sprint 1 and finished:** password reset (SCRUM-172).

### Final sprint backlog

These are the Milestone 5 items on the project board. Owners are agreed at the sprint planning meeting.

| Item | Goal | Depends on |
|---|---|---|
| SCRUM-171 | Decide where the demo is hosted and which email provider sends its notifications | — (first, because SCRUM-87 needs it) |
| SCRUM-86 | End-to-end testing across all roles, logging and fixing every defect found, including the known issues below and the feedback from the Milestone 4 session | — |
| SCRUM-87 | Deploy the working prototype with the seeded data, or at least a one-command local run | SCRUM-171 |
| SCRUM-88 | README with full setup and run instructions, and a demo login for each role | SCRUM-87 |
| SCRUM-89 | Final PDF report covering all milestones | SCRUM-86 |
| SCRUM-90 | Presentation slides | SCRUM-87 |
| SCRUM-91 | Demo video of each role's main workflow | SCRUM-87 |
| SCRUM-92 | Code ZIP, and `team-050-milestone-3-5.zip` checked with the validity form | SCRUM-89 |
| SCRUM-93 | Submit Milestone 5 on the portal | All of the above |

### Known issues to fix in SCRUM-86

These were found during Sprint 2 and are not fixed yet. Each becomes an issue on the board when SCRUM-86 starts. The problems that were fixed are in the [issue log](05-issue-log.md).

| Issue | Where | Effect |
|---|---|---|
| A held session is sent as a date only, and the API reads it as midnight UTC | Session form, `POST /api/sessions` | In India, a session logged as "today" before 05:30 is refused as being in the future |
| The student's feedback request waits for the AI wellbeing check | `POST /api/feedback` | Sending feedback took about 8 seconds with the real model. The check could run after the response |
| The Inactive flag stays until the next scheduled check, even after a session is logged | Monitoring (US-17) | IIC can see "Inactive" beside a session held the day before |
| A planned session whose date has passed stays "Planned" | Sessions (US-11) | The participants are not asked to mark it held or cancelled |
| The web app has no automated tests, and ESLint and Prettier do not run in CI | `frontend/` | Frontend mistakes are caught only by hand (the issues in the issue log were found that way). Prettier also reports line-ending differences on Windows checkouts |
| Existing databases need three new migrations | `backend/migrations/` | Run `flask db upgrade` on every database, including the hosted one: `c4e457a351e5` (wellbeing flag), `ebdd4dffd264` (no feedback rating) and `629e40344136` (mentor availability note) |

### Changes from user feedback

The Milestone 4 feedback session (SCRUM-84) shows the Sprint 2 features to S01, S02, M01 and a TA acting as IIC. Its guide is in [`feedback-session-guide.md`](feedback-session-guide.md). The changes it leads to are added here, and on the board, once the session is recorded in `02-interview-report.md` and `02-user-feedback.md`.

### Order of work

1. **Week 1 (7–13 Dec):** SCRUM-171 first. Then SCRUM-86: walk the whole journey as each role, fix the known issues and the feedback, and start the README (SCRUM-88).
2. **Week 2 (14–20 Dec):** deploy (SCRUM-87), then the final report, slides and video (SCRUM-89 to 91). Build the ZIPs and run the validity check (SCRUM-92) early enough to resubmit if it fails, then submit (SCRUM-93) by 20 Dec.

### Risks

- **Hosting is not decided yet.** Deploying, the README's demo logins, the slides and the video all wait for it. SCRUM-171 is reviewed at every scrum meeting until it is closed.
- **The AI features need an OpenRouter key on the host.** It goes in the host's environment variables, never in git or the frontend. Without it, the platform falls back to the rule-based answers, so the demo still works.
- **Feedback may arrive late in the sprint.** Fixes from it go in week 1 where possible; anything larger is recorded in the final report as future work.
