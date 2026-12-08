## Final Sprint Plan (Milestone 5)

The final sprint runs from **7 to 20 December 2026**. Milestone 5 is due on **20 December**. Sprint 2 finished the platform's features, so this sprint is for testing it end to end, fixing what that finds, deploying it, and the final deliverables. No new user story is planned.

### What Sprint 2 delivered

- **All fourteen Sprint 2 stories are done**, each with its backend, frontend and tests merged: US-06 to US-08, US-11 to US-13 and US-17 to US-24. With Sprint 1's ten, all 24 user stories from Milestone 1 are built. The board's Sprint 2 items are all Done ([project board](https://github.com/users/AbhijeetKumar1505/projects/2)).
- **The API** has 82 operations in `backend/openapi.yaml`, 42 of them for Sprint 2. Each operation names its user stories, and every one has at least one test case (see the [API test cases](01-api-test-cases.md)).
- **The tests** all pass in CI. The numbers and coverage are in the [pytest report](04-pytest-report.md).
- **Carried over from Sprint 1 and finished:** password reset (SCRUM-172).

### Final sprint backlog

These are the Milestone 5 items on the project board. Owners are agreed at the sprint planning meeting. SCRUM-188 to SCRUM-190 were added from the Milestone 4 feedback (see below).

| Item | Goal | Depends on |
|---|---|---|
| SCRUM-171 | Settle the hosting plan on Cloudflare (decided at the Milestone 4 review, F-22) and choose the email provider for the demo's notifications | — (first, because SCRUM-87 needs it) |
| SCRUM-86 | End-to-end testing across all roles, logging and fixing every defect found, including the known issues below | — |
| SCRUM-87 | Deploy the working prototype with the seeded data, or at least a one-command local run | SCRUM-171 |
| SCRUM-188 | Improve the overall UI of the main pages, for appearance and usability (F-21) | SCRUM-86 |
| SCRUM-88 | README with full setup and run instructions, and a demo login for each role | SCRUM-87 |
| SCRUM-89 | Final PDF report covering all milestones | SCRUM-86 |
| SCRUM-90 | Presentation slides and a demo script for the 15-minute round: 2 minutes of overview, 7–8 of live demo, the rest for questions, rehearsed beforehand (F-18 to F-20) | SCRUM-87 |
| SCRUM-91 | Demo video of each role's main workflow | SCRUM-87 |
| SCRUM-189 | AI fit notes also name the challenges a student is likely to meet, and which recommended mentor covers them (F-23). Only if time allows | SCRUM-87 |
| SCRUM-190 | AI-suggested next steps on the goal and next steps card, optional until the student adds them (F-25). Only if time allows | SCRUM-87 |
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

Each change below comes from the [user feedback report](02-user-feedback.md). The new items are on the [project board](https://github.com/users/AbhijeetKumar1505/projects/2).

| Feedback | Change to the backlog | Board |
|---|---|---|
| F-18 to F-20: the TA's advice for the 15-minute presentation round | The slides come with a demo script timed to 7–8 minutes, rehearsed at least once. The demo runs on the deployed app with the seeded accounts, after the end-to-end test | SCRUM-90, SCRUM-91, SCRUM-86 |
| F-21: improve the overall UI | New item, after the end-to-end test so that fixes come first | SCRUM-188 |
| F-22: deployment on Cloudflare | SCRUM-171 now settles how the platform runs on Cloudflare, rather than where to host it | SCRUM-171, SCRUM-87 |
| F-23: a smart mentor recommendation that anticipates challenges (the mentors agreed) | New item: the AI fit notes name the likely challenges and which mentor covers them. The ranking stays deterministic and IIC still assigns | SCRUM-189 |
| F-25: AI-suggested next steps and goals, optional by default | New item: "Suggest next steps" on the goal and next steps card; nothing is added unless the student picks it | SCRUM-190 |
| F-24: an AI session summarizer | No change: the platform does not record what was said in sessions (Milestone 1, US-11) | — |

### Order of work

1. **Week 1 (7–13 Dec):** SCRUM-171 first. Then SCRUM-86: walk the whole journey as each role and fix the known issues. Start the UI improvements (SCRUM-188) and the README (SCRUM-88).
2. **Week 2 (14–20 Dec):** deploy (SCRUM-87), then the final report, slides, demo script and video (SCRUM-89 to 91), with a timed rehearsal of the presentation. Build the ZIPs and run the validity check (SCRUM-92) early enough to resubmit if it fails, then submit (SCRUM-93) by 20 Dec.
3. **If time allows,** after the deployment: the two AI extensions (SCRUM-189, SCRUM-190). Whatever is not built goes into the final report as future work.

### Risks

- **How the API runs on Cloudflare is still open.** The web app is static files, but the API is a Python Flask application with a database and an hourly `flask run-checks`. SCRUM-171 has to settle where each part runs before SCRUM-87. Deploying, the README's demo logins, the slides and the video all wait for it, so it is reviewed at every scrum meeting until it is closed.
- **The AI features need an OpenRouter key on the host.** It goes in the host's environment variables, never in git or the frontend. Without it, the platform falls back to the rule-based answers, so the demo still works.
- **New features compete with the final deliverables.** The UI work and the two AI extensions come after testing and deployment. The AI extensions are dropped to future work if they would put the submission at risk.
