## 5. Sprint 2 (Milestone 4)

Sprint 2 built what keeps a mentorship going once a student has a mentor, gave IIC and leadership a view of it, and added the platform's three AI features. This chapter condenses the Milestone 4 submission.

### 5.1 Sprint goal, dates and stories

The sprint's theme was **tracking**. Sprint 1 ended when a mentor accepted a student. Sprint 2 helps both sides keep the mentorship moving, lets IIC monitor it and decide cases, and gives leadership programme insights.

- **Dates.** Planned for 23 November to 6 December 2026. Milestone 3 was extended to 25 November, so the sprint started late. The Milestone 4 deadline moved from 6 to 8 December 2026, and the last fixes and test run are from 7 and 8 December. Milestone 4 was submitted on the portal.
- **Tracking** moved from Jira to GitHub Projects on 3 December 2026, during this sprint (see the chapter on code review and issue tracking).
- **Scope.** Fourteen stories: eleven from Milestone 1, and US-22 to US-24, added at Sprint 2 planning to turn the three AI features of the Milestone 2 design into user stories.

| Story | Role | Title | Status |
|---|---|---|---|
| US-06 | Student | Keep track of our goal and next steps | Done |
| US-07 | Student | Ask to change or end my mentorship | Done |
| US-08 | Student | Give feedback on my mentorship | Done |
| US-20 | Student | Say how I like to be guided | Done |
| US-22 | Student | Get help making my problem clear (AI problem coach) | Done (new in Sprint 2) |
| US-11 | Mentor | Schedule and log sessions without recording what was said | Done |
| US-12 | Mentor | Send progress feedback on my mentee | Done |
| US-13 | Mentor | End a mentorship from my side | Done |
| US-17 | IIC | Monitor active mentorships | Done |
| US-18 | IIC | Resolve change, termination and misconduct cases | Done |
| US-21 | IIC | Stop assignments and mentorships from stalling | Done |
| US-23 | IIC | See why each recommended mentor fits (AI mentor fit notes) | Done (new in Sprint 2) |
| US-24 | IIC | Review a mentorship's feedback with an AI summary and a wellbeing flag | Done (new in Sprint 2) |
| US-19 | Leadership | See demand, supply and outcomes | Done |

Password reset (SCRUM-172, carried over from Sprint 1) and IIC's approved email domains for sign-up (US-01) were also finished. With Sprint 1's ten stories, all 24 user stories were built, each with its backend, pages and tests merged.

### 5.2 What was built

The API reached 82 operations in `backend/openapi.yaml`. 42 serve a Sprint 2 story: 24 were added in Sprint 2, and 18 already existed. Each operation names its user stories.

| Area | Stories | What it does |
|---|---|---|
| Goal and next steps | US-06 | A shared goal and next steps, each open or done |
| Sessions | US-11 | One side plans or logs a session, the other confirms it. 5 to 240 minutes, nothing recorded about what was said, a reminder 24 hours before |
| Progress feedback | US-08, US-12 | A progress status and a comment, no rating, read only by IIC. Checkpoint reminders every two weeks; *Feedback overdue* 7 days after a missed checkpoint |
| Guidance preferences | US-20 | Shown to IIC beside each mentor's style |
| Cases | US-07, US-18 | Requests to change or end a mentorship, and concerns. IIC records the other side and decides: no change, reassign, end, or remove the mentor |
| Ending a mentorship | US-13 | The mentor ends it with a reason; the problem returns to IIC |
| Capacity requests | US-10, US-18 | A mentor's capacity rises only if they accept IIC's request |
| Monitoring | US-17, US-21 | Active mentorships and their flags, including the wellbeing flag |
| Insights | US-19 | Aggregate demand, supply and outcomes, compared with the previous period, with a CSV export |
| Settings | US-21, US-01 | Timing windows, default capacity, topic tags, approved email domains |
| AI features | US-22 to US-24 | Section 5.3 |

Each area has its pages: the student's mentorship page, the mentor's dashboard and workspace, IIC's monitoring, case, feedback review and Settings pages, and leadership's Insights. Reminders and flags arrive as a dashboard notice and an email.

**Escalations.** The `flask run-checks` command sends the reminders and raises the flags that are due. It is safe to repeat, so a scheduler can run it every hour, and it can run as if at a given time, which lets a demo move time forward. IIC can change every window; the defaults come from the Milestone 1 report:

- **Assignment unanswered:** a reminder to the mentor at 48 hours. At 72 hours the assignment expires, the mentor's capacity is freed, and the problem returns to the top of IIC's queue as *Reassignment needed*.
- **No first session:** reminders to both sides at 7 days, and *First session overdue* at 10 days.
- **No recent session:** *Inactive* after 14 days, and *Reassignment needed* 7 days later.

A held session clears *First session overdue* and *Inactive*. In the hosted app, GitHub Actions runs the checks every hour (see the final-sprint chapter).

### 5.3 The AI features

The three features share one design: the model only advises and a person decides, personal details never reach the model, and the platform keeps working when the model cannot answer.

| Feature | Where | What it does | Who decides |
|---|---|---|---|
| Problem coach (US-22) | Problem form | Suggests up to 5 topic tags from IIC's active list, and up to 4 hints on what the description lacks, such as a target role or a timeframe | The student. The coach never changes the problem |
| Mentor fit notes (US-23) | Review and assign page | A note on each recommended mentor: tags covered and missed, and how their style fits the student's guidance preference | IIC. Notes are keyed by mentor ID, so the ranking (US-04) never changes |
| Feedback summary (US-24) | Feedback review page | A short, neutral summary of how each side sees progress and the session pattern | IIC. It never recommends an action |
| Wellbeing flag (US-24) | Monitoring and feedback review | Checks each student's feedback comment when saved, and flags one that may need a wellbeing check, quoting the words | IIC records "I'll follow up" or "Not a concern". The AI never contacts anyone or changes the mentorship |

**Model.** OpenRouter's chat completions API with a free model, chosen at Sprint 2 planning. The key is set only in the server's environment, never in git or the web app.

**Privacy.** Emails, roll numbers and phone numbers are replaced with placeholders before any text is sent. Each feature sends only what it needs: the coach, the description and tag list; the fit notes, the tags, the guidance preference and the mentoring styles, with mentors called "Mentor 1", "Mentor 2" and so on; the summary, the feedback and session dates, without names; the wellbeing check, only the comment.

**Fallback.** Free models can be slow or rate-limited. When the model times out, fails, gives an unusable reply, or no key is set:

- The coach and the fit notes answer with rule-based versions, and each answer says whether the model or the rules produced it.
- The wellbeing check always runs its keyword rules too. They decide when the model cannot, and they still raise the flag for a mention of self-harm or hopelessness even if the model sees no concern.
- The summary has no rule-based version. IIC is told it is unavailable (HTTP 503), and the page still shows all the feedback.

No test calls the network: a fake provider gives scripted replies, so tests check what would be sent and how each failure falls back.

### 5.4 API test cases

The test-case document was generated from a real pytest run. A small plugin recorded each request the tests sent and the response the API returned, and a script wrote them into the tables, so every actual output is real. The run used the Flask application with an in-memory SQLite database and a fake AI provider.

| | |
|---|---|
| Tests in the suite | 793 |
| Sprint 2 API test cases (tests that call a Sprint 2 operation) | 395 |
| HTTP requests made by those test cases | 882 |
| Other Sprint 2 tests, with no HTTP request (scheduled checks, rules, models) | 76 |
| Sprint 1 and platform tests run again | 322 |
| Sprint 2 operations with at least one test case | 42 of 42 |
| Result | **395 of 395 test cases succeed; 793 of 793 tests pass** |
| Run | The main branch of 8 Dec 2026, commit 8197dc9 |

| Area | Stories | Test cases | Succeeded |
|---|---|---|---|
| Goal and next steps | US-06 | 37 | 37 |
| Change, end or concern requests | US-07 | 30 | 30 |
| Progress feedback and checkpoint reminders | US-08, US-12 | 47 | 47 |
| Sessions | US-11 | 47 | 47 |
| Ending a mentorship, mentor dashboard and profile | US-13 | 35 | 35 |
| Monitoring view | US-17 | 15 | 15 |
| Case decisions and capacity requests | US-18, US-10 | 39 | 39 |
| Insights | US-19 | 14 | 14 |
| Guidance preferences | US-20 | 5 | 5 |
| Escalation rules and IIC settings | US-21, US-01 | 40 | 40 |
| Problem coach and fit notes | US-22, US-23 | 32 | 32 |
| Feedback review, summary, wellbeing | US-24 | 30 | 30 |
| Password reset | US-01 | 14 | 14 |
| Across roles, and the audit log | | 10 | 10 |
| **Total** | | **395** | **395** |

Most escalation tests (22 of 24) run the checks directly, without an HTTP request, so they are among the 76 other tests.

**Where the actual output differed from the expected.** Sixteen times during Sprint 2, a request's actual output differed from the expected one. Each fix is now held in place by a test. D-11 to D-16 were found on 8 December by testing every role in the web app.

| # | Request | Expected | Actual before the fix | Fix |
|---|---|---|---|---|
| <span class="id">D-1</span> | Accept an assignment on a withdrawn problem | 409 | 200: the mentorship became active | Check the problem's status (PR #85) |
| <span class="id">D-2</span> | A planned session in the past, a held one in the future | 422 | 201 | Date rules (PR #85) |
| <span class="id">D-3</span> | A 300-minute session | 422 | 201 | Limit of 5 to 240 minutes (PR #85) |
| <span class="id">D-4</span> | A session planned for 18:00 in India | Stored as 12:30 UTC | Stored as 18:00 UTC; the 24-hour reminder came about 18½ hours before | Times sent and read with their offset (PR #165) |
| <span class="id">D-5</span> | Mentor dashboard | 200 | 500: times with and without a zone compared | Compare in UTC (PR #166) |
| <span class="id">D-6</span> | Feedback table | No rating | A leftover rating column | Migration drops it (PR #166) |
| <span class="id">D-7</span> | OpenAPI document | Valid | Invalid after documenting the CSV export | Response key fixed (PR #162) |
| <span class="id">D-8</span> | Case response and decision | 200 | 404 and 422: the page used the planned contract | Real endpoint and the API's four decisions (PR #164) |
| <span class="id">D-9</span> | Approved email domains | The list | Settings page crashed | Each domain with its account count (PR #165) |
| <span class="id">D-10</span> | Swagger "Try it out" | Reaches the API | Blocked by CORS | First server is the page's own origin (PR #163) |
| <span class="id">D-11</span> | Mentor dashboard | Next session still to come | A past session, in UTC | Soonest future session, in local time (PR #169) |
| <span class="id">D-12</span> | Mentor's checkpoint | Two weeks after their latest feedback | Wrong date; 500 with two mentees | The reminder's rule (PR #169) |
| <span class="id">D-13</span> | Mentor's session list | ISO dates | Text dates, sorted by weekday | Shared session format (PR #169) |
| <span class="id">D-14</span> | Mentor's availability | Saved on its own | Replaced the mentoring style | Separate column (PR #169) |
| <span class="id">D-15</span> | Recommendations after a mentor ended | Previous mentor left out | Ranked first | Left out; IIC can still choose them (PR #169) |
| <span class="id">D-16</span> | AI fit notes from the page | 200 | 422 every time | IDs sent as numbers (PR #169) |

### 5.5 pytest results

The full suite, Sprint 1 and Sprint 2 together (SCRUM-83):

| | |
|---|---|
| Tests | **793** |
| Passed | **793** |
| Failed, errors, skipped | 0 |
| Duration | 17 min 54 s |
| Line coverage of `backend/app/` | **99%** (4,504 statements, 56 not run) |
| Date | 8 Dec 2026, on the main branch (commit 8197dc9) |
| Environment | Linux (WSL2), Python 3.12.16, pytest 9.2.0, pytest-cov 7.1.0; a fresh in-memory SQLite database for each test; a fake AI provider |

Every module has 98% coverage or more; the AI module has 99%. The suite runs in GitHub Actions on every pull request and push to main, and a pull request cannot merge unless it passes.

A run of the branch with the SCRUM-126 to SCRUM-153 tests, pushed on 6 December, had three failures before the fixes: the rating column (D-6) and two tests that hit the dashboard's 500 error (D-5). PR #166 fixed both.

### 5.6 Problems found by testing the web app

The issue log records 15 problems, found by the tests, by reviewing each pull request against the API, and by testing the web app. On 7 and 8 December the team walked a student, two mentors, IIC and leadership through every Sprint 2 feature in Chrome, with the real AI model. Ten problems match a difference in section 5.4.

| # | Problem | Found by | Fix | Also |
|---|---|---|---|---|
| <span class="id">I-1</span> | IIC's Settings page crashed | Review | PR #165 | D-9 |
| <span class="id">I-2</span> | IIC's case page was blank; saving and deciding failed | Review | PR #164 | D-8 |
| <span class="id">I-3</span> | The mentor dashboard returned 500 | Tests | PR #166 | D-5 |
| <span class="id">I-4</span> | Progress feedback still had a rating column | Tests | PR #166 | D-6 |
| <span class="id">I-5</span> | Planned session times stored 5½ hours off | Review | PR #165 | D-4 |
| <span class="id">I-6</span> | Swagger's "Try it out" blocked by CORS | The team | PR #163 | D-10 |
| <span class="id">I-7</span> | Dialogs said nothing when the API refused | Review | PRs #164, #165 | |
| <span class="id">I-8</span> | Mentor dashboard: past "next session", wrong checkpoint | Web app | PR #169 | D-11, D-12 |
| <span class="id">I-9</span> | The mentor's sessions out of order | Web app | PR #169 | D-13 |
| <span class="id">I-10</span> | Saving availability overwrote the mentoring style | Web app | PR #169 | D-14 |
| <span class="id">I-11</span> | Reassignment recommended the previous mentor; "Explain fit with AI" failed | Web app | PR #169 | D-15, D-16 |
| <span class="id">I-12</span> | Insights showed "+0%" and lost a mentorship from the outcomes | Web app | PR #169 | |
| <span class="id">I-13</span> | Small text slips, such as "Welcome back, Dr." | Web app | PR #169 | |
| <span class="id">I-14</span> | Development database behind the migrations | Web app | `flask db upgrade` | |
| <span class="id">I-15</span> | WSL lost its connection to the Windows drive | Developing | Remount the drive | |

Each "before" screenshot comes from running the code from before the fix beside the fixed version, on a copy of the development data with seeded sample accounts.

**I-2.** The case page was written against the planned contract before the case endpoints existed.

<div class="pair"><figure><img src="../../milestone-4/images/case-page-before.jpg" alt="Case page with an empty request and Invalid Date history"><figcaption>Before: an empty request and an "Invalid Date" history.</figcaption></figure><figure><img src="../../milestone-4/images/case-page-after.jpg" alt="Decided case page with the request, both sides and the decision"><figcaption>After: the request, both sides, the decision and the history.</figcaption></figure></div>

**I-11.** After a mentor ended a mentorship, the same mentor was recommended first, and the AI fit notes were refused.

<div class="pair"><figure><img src="../../milestone-4/images/reassignment-before.jpg" alt="Assignment page recommending the previous mentor first, with an error"><figcaption>Before: the previous mentor first, and the AI request refused.</figcaption></figure><figure><img src="../../milestone-4/images/reassignment-after.jpg" alt="Assignment page recommending another mentor, with an AI note"><figcaption>After: another mentor, with the AI's note.</figcaption></figure></div>

### 5.7 User feedback

The team showed the Sprint 2 work to a teaching assistant at the Milestone 4 review (F-18 to F-22), and asked a student and mentor users about the AI features (F-23 to F-25). The numbering continues from Milestone 3.

| # | Feedback | Decision | Milestone 5 |
|---|---|---|---|
| <span class="id">F-18</span> | A concise presentation: about 2 minutes of overview, 7 to 8 of demo, the rest for questions | Adopt | Slides and a timed demo script (SCRUM-90) |
| <span class="id">F-19</span> | Practise within the time | Adopt | SCRUM-90, SCRUM-91 |
| <span class="id">F-20</span> | A smooth demo of the important features | Adopt: demo the deployed app | SCRUM-86, SCRUM-87 |
| <span class="id">F-21</span> | Improve the overall user interface | Build | SCRUM-188, the redesign, merged in PR #182 |
| <span class="id">F-22</span> | How will it be deployed? The team said Cloudflare | Deploy on Cloudflare | SCRUM-171; finally hosted on Vercel, Render and Neon |
| <span class="id">F-23</span> | Instead of a chatbot, an AI mentor recommendation that anticipates likely challenges (the mentors agreed) | Extend the fit notes if time allows; the ranking and IIC's choice stay | SCRUM-189, built and merged in PR #179 |
| <span class="id">F-24</span> | An AI summary of each session | Not built: sessions never record what was said (US-11) | Out of scope |
| <span class="id">F-25</span> | AI-suggested next steps, optional by default | Build if time allows; added only when chosen | SCRUM-190, built and merged in PR #179 |

The lessons: Sprint 2 met its plan, so the TA's advice was about the final round. Users want AI that advises, not another chat window, which is the rule the features already follow. The session summarizer would break the client's confidentiality rule, so the team kept the rule.

### 5.8 How Sprint 2 shaped the final sprint

Sprint 2 finished the features, so the final sprint planned no new user story: test end to end, fix, deploy and deliver. Six known issues went into SCRUM-86, including a held session read as midnight UTC, feedback taking about 8 seconds while the wellbeing check ran, and no automated web-app tests or linting in CI. The feedback added SCRUM-188 to SCRUM-190, ordered after testing, deployment and the presentation. The final-sprint chapter reports the outcome.

<div class="page-break"></div>
