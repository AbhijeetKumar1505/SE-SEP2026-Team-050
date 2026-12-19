## 4. Sprint 1 (Milestone 3)

Sprint 1 built the first half of the mentoring journey: everything a student needs to go from IIC's roster to an assigned mentor. This chapter condenses the Milestone 3 submission.

### 4.1 Sprint goal, dates and stories

**Goal.** IIC-verified sign-up, student profiles, problem submission, the mentor pool, mentor recommendations and IIC assignment, each delivered as a tested API with its pages connected, and then shown to users for feedback.

**Dates.** The sprint was planned for 8 to 22 November 2026 and opened with sprint planning on 8 November. The Milestone 3 deadline was extended from 22 to 25 November 2026, and the milestone was submitted. Work was tracked in Jira, with one key per story. The later move to GitHub Projects is covered in the chapter on code review and issue tracking.

**Stories.** The Milestone 1 report and the Milestone 2 schedule planned ten stories for Sprint 1. All ten were delivered.

| Story | Jira | Role | Title | Status |
|---|---|---|---|---|
| US-01 | SCRUM-15 | Student | Sign up with my institute email, checked against IIC's roster | Delivered |
| US-02 | SCRUM-16 | Student | Complete my basic profile | Delivered |
| US-03 | SCRUM-17 | Student | Submit the problem I need help with | Delivered |
| US-05 | SCRUM-18 | Student | Track my request and reach out to my assigned mentor | Delivered |
| US-09 | SCRUM-19 | Mentor | Accept or decline students assigned to me, with context | Delivered |
| US-10 | SCRUM-20 | Mentor | Set my availability, contact preference and capacity | Delivered |
| US-14 | SCRUM-21 | IIC | Add and verify mentors before they can be assigned | Delivered |
| US-15 | SCRUM-22 | IIC | Keep the list of IIC-registered students up to date | Delivered |
| US-04 | SCRUM-24 | IIC | See 3 to 4 recommended mentors for each problem | Delivered |
| US-16 | SCRUM-23 | IIC | Assign a mentor to each student's problem | Delivered |

"Delivered" means that the story's endpoints are in the OpenAPI document with passing test cases, and that its pages call the API. One related item was not finished: password reset had no endpoint yet. It was carried over to Sprint 2 as SCRUM-172 and finished there.

### 4.2 What was built

The sprint also built the shared foundation: the Flask application skeleton, the data models and migrations, login with role checks, the audit log, notifications, the OpenAPI document, pytest with continuous integration, and the web app's API client.

At the end of the sprint the API had **58 operations**. The counts below come from the endpoint list in the Milestone 3 test-case document.

| Area | Stories | Operations | Web pages |
|---|---|---|---|
| Sign-up, email verification, login and logout | US-01 | 6 | Sign-up, verification and login pages |
| Student profile, home and mentorship | US-02, US-05 | 5 | Student profile; student home with the status tracker; the mentor's page with a drafted first message |
| IIC's student roster: add, import a CSV file, remove | US-15 | 4 | IIC students page |
| Problems and IIC's problem queue | US-03, US-16 | 8 | Problem form; IIC problem queue and review page |
| Mentor recommendations: up to four, ranked by a deterministic rule | US-04 | 2 | IIC review page, where the mentor is assigned |
| Mentor pool: add, import, verify, activate | US-14 | 7 | IIC mentor pool page; account activation page |
| Mentor dashboard, accept or decline, availability, capacity requests | US-09, US-10 | 8 | Mentor dashboard; mentor profile |
| Notifications, topic tags, audit log, health check | Shared | 8 | Notification bell |
| Built early for Sprint 2: goal and next steps, sessions, progress feedback, change requests | US-06, US-07, US-11, US-12 | 10 | Planned for Sprint 2 |
| **Total** | | **58** | |

The API is documented in `backend/openapi.yaml`, which is generated from the code and checked by a test (SCRUM-76). Every operation except the health check lists the user stories it implements in `x-user-stories`.

### 4.3 API test cases

**How they were produced.** Each API test case is one pytest test. While the suite ran against the real Flask application with an in-memory SQLite database, a small pytest plugin recorded every request and the response the API actually returned. A script then generated the test-case tables from that record, so the actual outputs are real responses, not values written by hand. Only the section on differences was written by hand.

**Totals.** On the main branch of 24 November 2026 the suite had 373 tests. Of these, 305 are API test cases, which made 509 HTTP requests. The rest are 58 service, model and migration tests and 10 platform tests. **All 305 API test cases succeeded**, and each of the 58 operations had at least one.

| Area | Test cases | Succeeded |
|---|---|---|
| US-01 Sign-up and email verification | 25 | 25 |
| US-02 Student profile | 14 | 14 |
| US-03 Submitting a problem | 16 | 16 |
| US-04 Mentor recommendations | 21 | 21 |
| US-05 Tracking the mentorship and reaching out | 15 | 15 |
| US-09 Accepting and declining, US-10 availability | 17 | 17 |
| US-14 IIC's mentor pool | 33 | 33 |
| US-15 IIC's student roster | 29 | 29 |
| US-16 IIC's problem queue and assignment | 26 | 26 |
| US-10 and US-18 Mentor capacity requests | 11 | 11 |
| The Sprint 1 journey across roles | 12 | 12 |
| Login, logout and role checks | 26 | 26 |
| Notifications, audit log and topic tags | 26 | 26 |
| Built early for Sprint 2: sessions, feedback, change requests | 27 | 27 |
| Platform: health check and error format | 7 | 7 |
| **Total** | **305** | **305** |

**Where the actual output differed from the expected.** Not every case passed the first time. The team recorded nine cases from the sprint. Each fix is now held in place by a test case, so the suite would fail if the problem came back.

| ID | API | What happened | Fix |
|---|---|---|---|
| D-1 | PUT /api/students/me | A test expected 200 when the name and roll number were sent. The API rightly answered 422, as both come from IIC's roster | Test corrected (PR #28) |
| D-2 | GET /api/mentors/me/dashboard | A 500 error with an open capacity request: the code read a name that the user account does not have | Uses the requester's display name (PR #32) |
| D-3 | POST /api/mentors/{mentor_id}/verify | Crashed when one tag was given in two capitalisations | Tags de-duplicated regardless of case (PR #30) |
| D-4 | POST /api/auth/verify-email | A whole link pasted from the email returned 404 | Accepts the link or the token (PR #24) |
| D-5 | POST /api/auth/signup | In development, the whole email, verification link included, was printed to the API log | Mail debug output off by default (PR #29) |
| D-6 | POST /api/auth/verify-email | A link opened twice (React StrictMode in development) showed "invalid link" | A used link answers 409 "already verified", and the page verifies once (issue #10) |
| D-7 | GET /api/auth/me | 9 tests failed: a wrong import, and calls to a path that does not exist | Import and paths fixed (issue #16, PR #4) |
| D-8 | Endpoints with a URL parameter | The OpenAPI tests crashed: a helper read the path parameters as an HTTP method | The helper reads only HTTP methods (issue #21, PR #6) |
| D-9 | GET /api/mentors/mentorships/{mentorship_id} | Writing the document showed this operation had no test | Three test cases added (200, 403, 404) |

### 4.4 pytest results

The full suite was run on 24 November 2026 (SCRUM-78) on Linux (WSL2), with Python 3.12.16, pytest 9.2.0 and pytest-cov 7.1.0, and a fresh in-memory SQLite database for each test.

| Measure | Result |
|---|---|
| Tests | 373 |
| Passed | 373 |
| Failed, errors, skipped | 0 |
| Duration | 3 min 21 s |
| Line coverage of `backend/app/` | 98% (2,903 statements, 51 not run) |
| Date | 24 Nov 2026 |

Coverage by module ranged from 95% to 100%. The suite grew during the sprint, from 72 passing tests on 16 November (issue #16) to 207 on 21 November (issue #7) and 373 on 24 November. It runs in GitHub Actions on every pull request and every push to main, and a pull request cannot be merged unless it passes.

### 4.5 User feedback

The team showed the Sprint 1 work to three people (SCRUM-79), identified by their Milestone 1 IDs. S01 and M01 had been interviewed in Milestone 1, so the new work could be checked against the problems they described then.

| Interview | Participant | Perspective | Date |
|---|---|---|---|
| I-1 | Teaching assistant (TA) | Project reviewer, and IIC's point of view | Minutes shared on 21 Nov 2026 |
| I-2 | S01 | Student planning a master's or PhD abroad | 22 Nov 2026 |
| I-3 | M01 | Mentor: an IITM BS graduate who guides juniors informally | 23 Nov 2026 |

The TA saw the backend (data models, OpenAPI, authentication and roles, pytest and CI) and how the pages were being connected to the API. S01 and M01 saw one student go from IIC's roster to an accepted mentorship, with seeded demo accounts and Mailpit for the emails. Both found the flow intuitive and asked for no change to it. Their expectations all concern the time after matching, which is Sprint 2's work.

| ID | From | Finding | Decision |
|---|---|---|---|
| F-01 to F-03 | S01 | Liked narrow topic tags, the four-step tracker with a notice at each change, and the mentor page with a drafted first message | Keep as it is |
| F-04 | S01 | Expects a shared goal and next steps, and planned sessions with a reminder | Sprint 2, week 1 (US-06, US-11) |
| F-05 | S01 | Expects IIC to consider their guidance preferences | Sprint 2 (US-20) |
| F-06 | S01 | Expects to ask IIC for a different mentor, and to say whether the mentorship helps | Sprint 2 (US-07, US-08) |
| F-07 to F-09 | M01 | Liked seeing the student's context before accepting, control over availability and capacity, and declining with a reason from a short list | Keep as it is |
| F-10 | M01 | Expects to log a short call without writing down what was said | Sprint 2, week 1 (US-11) |
| F-11 | M01 | Expects to see the next steps done and to send IIC progress feedback | Sprint 2, week 1 (US-06, US-12) |
| F-12 | M01 | Expects to end a mentorship from their side, with a reason | Sprint 2 (US-13) |
| F-13 | TA | Keep a separate branch for each member | Kept |
| F-14 | TA | Review pull requests before merging into main | Enforced: main protected since 16 Nov |
| F-15 | TA | Track problems with GitHub Issues | Adopted |
| F-16 | TA | Document each issue with its fix | Adopted: the issue log and the differences table |
| F-17 | TA | Keep the API documentation up to date, and compile documents systematically | Adopted: a generated, tested OpenAPI file and one PDF per milestone |

Every expectation maps to a story already in the Milestone 1 report, so no new story was needed. The client's limits held: no chat or video, no record of what was said, and IIC assigns every mentor. S02 was planned for this round but was not interviewed, so the Milestone 4 session (SCRUM-84) included a second student.

### 4.6 Problems found and fixed during the sprint

On the TA's advice, development problems became GitHub Issues, each with its cause, fix, check and pull request. Issues #15 to #23 were written up afterwards from their pull requests. On 21 November the log held 15 issues, 10 closed and 5 open. All 15 were closed by 24 November, before the Milestone 3 submission (F-15).

| Issue | Problem | Fix |
|---|---|---|
| #15 | CI passed even when tests failed: piped output without pipefail | The job runs bash with pipefail (PR #4) |
| #16 | 9 tests and the seed command broke after the models were merged | Imports and test paths fixed (PR #4) |
| #17 | main was not protected | A ruleset: pull request with 1 approval, the CI check, a Copilot review, no force-push or deletion |
| #18 | The frontend restructure (PR #3) dropped some screens | Screens rebuilt (PR #5) |
| #19, #20 | A page refresh logged the user out; the web app expected one role, not a list | Session restored from a stored token; the role list kept (PR #13) |
| #21, #22 | OpenAPI tests crashed on URL parameters; loading a user loaded all their notifications | Helper fixed; notices paged and indexed (PR #6) |
| #23 | Coverage of a single module crashed inside SQLAlchemy, not our code | Closed as not planned; the whole package is measured |
| #7 | CI failed on a member's branch: lint errors and an out-of-date OpenAPI file | Fixed and regenerated (PR #13) |

The five issues still open on 21 November (#8 to #12) covered a pull request waiting for its endpoints, out-of-date READMEs, email verification failing in development (fixed as D-6), stale data shown by a data-loading hook, and a personal file committed by mistake.

The sprint also changed how the team works. A failing test now fails CI, and main accepts changes only through a reviewed pull request that passes it (#15, #17). Members run the checks before pushing (#7). A page is connected to the API only once its endpoint is merged, so main always has working pages (#8). Every problem becomes an issue linked to its fix.

### 4.7 How Sprint 1 shaped Sprint 2

Sprint 2 (Milestone 4, 23 November to 6 December 2026) took up tracking: once a student has a mentor, the platform helps both sides keep the mentorship moving. The feedback set the order. US-06, US-11 and US-12, which S01 and M01 expected first (F-04, F-10, F-11), stayed in week 1, and their endpoints had already been started and tested in Sprint 1, as had one for US-07. The other expectations stayed in the backlog, each story now noting the user's expectation to check in the Milestone 4 demo. No new story was added. The scheduled job runner (SCRUM-170) went first, because reminders and escalations depend on it, and password reset became its own task (SCRUM-172). The Milestone 4 session would include S02 and show S01 and M01 the Sprint 2 features. These changes were made in Jira on 24 November 2026.

<div class="page-break"></div>
