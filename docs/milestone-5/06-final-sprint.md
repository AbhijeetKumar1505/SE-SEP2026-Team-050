## 6. The final sprint (Milestone 5)

The final sprint ran from 7 to 20 December 2026. Its backlog came from the Milestone 4 review and feedback (F-18 to F-25, Chapter 5): test the whole journey as every role and fix what is found, deploy the prototype, improve the interface, write the README, and prepare the report, slides, video and ZIPs. The plan was re-made on 15 December, with five days left, and code was frozen on 18 December at 18:00 IST. The last feature was merged on 16 December. After the freeze, on 20 December, two small fixes followed: a student or mentor whom IIC has removed can no longer log in (issue #183), and the demo role drop-down was taken out of the header (#185). The hosted app, the code ZIP and this report all describe that final version of main.

### 6.1 What was delivered

| Item | What was done | Pull request, merged |
|---|---|---|
| SCRUM-86, known issues | Four of the six known issues from Sprint 2 fixed (6.2) | #175, 16 Dec |
| SCRUM-171, SCRUM-87 | Hosting chosen and the prototype deployed: web app on Vercel, API on Render, database on Neon, hourly checks on GitHub Actions (6.3) | #176, 15 Dec |
| SCRUM-191 | The hosted demo's emails sent through Gmail from GitHub Actions (6.4) | #178, 16 Dec |
| SCRUM-189, SCRUM-190 | The AI fit notes name the challenges a student is likely to meet; suggested next steps on the goal card (6.5) | #179, 16 Dec |
| SCRUM-88 | The READMEs brought up to date: live addresses, demo logins, run instructions | #180 and #181, 16 Dec |
| SCRUM-188 | A new look for every page and a public homepage (6.6) | #182, 16 Dec |
| SCRUM-89, SCRUM-90, SCRUM-92 | This report, the slides, the code ZIP and team-050-milestone-3-5.zip | #184, 19 Dec |
| Issue #183 and the header | Removed students and mentors can no longer log in; the role drop-down is gone from the header (6.2) | #185, 20 Dec |

Two items planned as "only if time allows", SCRUM-189 and SCRUM-190, were also built.

### 6.2 End-to-end testing and the defects found (SCRUM-86)

**The known issues from Sprint 2.** The Milestone 4 plan listed six. Their state at the end of the sprint:

| Known issue | Effect | Outcome |
|---|---|---|
| A held session was sent as a date only and read as midnight UTC | In India, a session logged as "today" before 05:30 was refused as being in the future | Fixed: the web app sends the local date with its time zone, and shows it back as a local date (#175) |
| The student's feedback request waited for the AI wellbeing check | Sending feedback took about 8 seconds with the real model | Fixed: the check runs in the background after the response (#175) |
| The Inactive flag stayed until the next scheduled check, even after a session was logged | IIC could see "Inactive" beside a session held the day before | Fixed: logging a held session clears the Inactive and First session overdue flags at once (#175) |
| A planned session whose date had passed stayed "Planned" | Nobody was asked to mark it held or cancelled | Fixed: a banner and Mark as held and Cancel buttons on past planned sessions (#175) |
| Existing databases needed three new migrations | Older databases would fail on the new columns | Done: every deploy of the API runs flask db upgrade before it starts, so the hosted database has all 17 migrations. It was seeded on 15 Dec |
| The web app has no automated tests, and ESLint and Prettier do not run in CI | Frontend mistakes are caught by hand | Partly open. ESLint, Prettier and a production build were run by hand on the final sprint's frontend changes (#175, #182). Automated frontend tests remain future work (Chapter 10) |

**Testing the whole journey.** The journey runs: IIC imports students, a student signs up and completes the profile, submits a problem, IIC assigns a recommended mentor, the mentor accepts, sessions and feedback follow, then change or end, and the insights. It was tested in three ways. The automated suite covers every step through the API (Chapter 9). Before the new look was merged, all 24 routes of the web app, for every role and the public pages, were opened in a browser against a freshly seeded API, with no console errors (#182). And the team tested the hosted app by hand: Shreya tested the IIC role on 16 December. Two defects came out of this testing:

| Defect | Found by | Outcome |
|---|---|---|
| The notification bell asked the API for notifications twice on every page load, which made pages feel slower on the free host | Checking why data took long to appear, 16 Dec | Fixed: one request on load and one per navigation (#182) |
| A student removed from IIC's roster could still log in until their token expired (up to 8 hours), and a removed mentor likewise | Shreya, as IIC, 16 Dec (issue #183) | Fixed on 20 Dec, after the code freeze (#185): the login is refused with the reason, and a token issued before the removal stops working at its next request. A removed student's active mentorship is not yet ended automatically (Chapter 10) |

**The header's role drop-down was removed.** Since the Milestone 3 prototype, a drop-down in the header signed in to another role's demo account, so the four roles could be shown without logging out. A real user should see only their own role, so it was removed on 20 Dec (#185). The login page keeps a shortcut for each demo account.

The slow loading on the hosted app had a second cause that is not a defect: the API runs on Render's free plan, which sleeps after 15 minutes without requests. The first request after that waited 50 seconds on 19 Dec; once awake, the API answered in 0.3 to 0.5 seconds on 16 Dec. The README and the demo plan tell the presenter to open the site a minute early.

**A final check of the hosted app.** On 19 December, after the freeze, the four demo accounts were signed in to on the live web app in a scripted browser. Each reached its dashboard within 3 seconds of pressing Log in, and the student's mentorship, the mentor's availability, IIC's monitoring and the leadership insights pages loaded with no error. The screenshots in this chapter are from that run.

<div class="single"><img src="../images/app-iic-monitoring.png" alt="IIC's monitoring page on the hosted app, listing three active mentorships with filters for flags"><figcaption>Figure 6.1. IIC's monitoring page on the hosted app (US-17, US-21, US-24), 19 Dec 2026.</figcaption></div>

### 6.3 Hosting (SCRUM-171, SCRUM-87)

At the Milestone 4 review the team had told the TA the platform would be deployed on Cloudflare (F-22). On 15 December the options were compared again:

| Option | Why it was or was not chosen |
|---|---|
| Web app on Cloudflare Pages, API and database elsewhere | Possible, but no better than Vercel for a static Vite build |
| Everything on Cloudflare: a Worker with a Cloudflare Container running the Flask app | Needs the Workers Paid plan ($5 a month), Docker, and a product still in beta |
| Port the API to Python Workers | Would need a new database driver, email and AI calls: several days of rewriting |
| Chosen: web app on Vercel, API on Render, PostgreSQL on Neon, scheduled checks on GitHub Actions | Free plans; the Flask code runs unchanged under gunicorn; the database and the API are both in Singapore, so each query is a short trip |

Render's free plan has no cron jobs, so GitHub Actions runs flask run-checks against the database every hour, at minute 17. GitHub starts scheduled workflows on a best-effort basis: between 16 and 19 December the 12 scheduled runs all succeeded, but they came every 3 to 11 hours rather than every hour. This does not affect the escalations, whose windows are 48 and 72 hours, and a reminder due 24 hours before a session can arrive a few hours late. docs/deployment.md has every step of the set-up.

### 6.4 Emails on the hosted app (SCRUM-191)

Render's free plan blocks the ports email servers use (25, 465 and 587), so the hosted API cannot send email itself. It saves each email in an outbox table in the database and asks GitHub to run the "Send emails" workflow, which sends it through Gmail. Sign-up verification, password reset and mentor activation links arrive within a few minutes. Locally, emails are written to the log, or caught by Mailpit in the WSL set-up.

### 6.5 The AI extensions (SCRUM-189, SCRUM-190)

Both come from the Milestone 4 feedback and keep the AI advisory:

- **Likely challenges (F-23).** IIC's fit notes now begin with the challenges the student is likely to meet, judged from the problem's tags and guidance preference, and say which of them each recommended mentor covers. The ranking from US-04 does not change, and IIC still assigns.
- **Suggested next steps (F-25).** The goal and next steps card (US-06) has a "Suggest next steps" action that proposes up to 4 steps from the goal, the problem and the steps already on the list. Nothing is saved until the student or mentor adds a step. No session content is used, because none is recorded.

The API gained one operation for this (83 in total), and 21 tests in tests/test_ai.py were added or extended, bringing the suite to 841 (#179).

### 6.6 A new look and a homepage (SCRUM-188)

The TA's Milestone 4 advice was to improve the interface's appearance and usability (F-21). Every page kept its behaviour and its API calls, and got a new design system: a palette of sky blue (#8db9f0), mist (#e9e8f8) and apricot (#f5b69e), with deeper tones of the same hues for text so that every text colour meets WCAG AA contrast; Lexend for headings and Atkinson Hyperlegible Next for reading; and 44-pixel touch targets. Motion is used only in answer to a user's action (a button that turns into a progress bar, a pulse to confirm, skeletons while data loads), and it stops for users who ask their system to reduce motion. Pages now load on demand, and the charts library loads only for leadership.

A public homepage explains the service to a first-time visitor: how it works in three steps, a section for mentors and IIC, and the way in for students on IIC's roster. Its photos are public domain. The design is documented in frontend/DESIGN.md.

<div class="single"><img src="../images/app-home.jpg" alt="The public homepage: a headline, two buttons, and a photo framed by a student's problem and a mentor's next step"><figcaption>Figure 6.2. The public homepage of the hosted app, 19 Dec 2026.</figcaption></div>

### 6.7 What the sprint changed in the plan

The Milestone 5 plan of 15 December had moved SCRUM-189 and SCRUM-190 to future work; both were built. It also proposed a frontend CI job, which was not added before the freeze. Everything else on the plan was done, except the demo video, which is recorded last on the final app (SCRUM-91), and the portal submission (SCRUM-93).

<div class="page-break"></div>
