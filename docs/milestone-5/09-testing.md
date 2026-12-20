## 9. Testing

The backend is tested by an automated pytest suite that runs on every pull request; the web app and the hosted deployment were tested by hand and with a scripted browser. This chapter gives the final results. The complete output of the final run, one line per test with the coverage of every file, is in docs/milestone-5/build/pytest-output.txt.

### 9.1 Final result

| | |
|---|---|
| Tests | **847** |
| Passed | **847** |
| Failed, errors, skipped | 0 |
| Duration | 6 min 28 s |
| Line coverage of backend/app | **99%** (4,839 statements, 59 not run) |
| Date | 20 Dec 2026, at commit d35efa3 with the fix for issue #183, the code that is submitted and hosted |

```text
platform: Linux (WSL 2), Python 3.12.16, pytest 9.2.0, pytest-cov 7.1.0
database: SQLite in memory, a fresh one for each test (FLASK_CONFIG=testing)
AI:       a fake provider; no test calls the network or sends email
command:  cd backend && pytest -o addopts="" -v --cov=app --cov-report=term-missing
```

The same suite runs in GitHub Actions on every pull request and every push to main, and a pull request cannot be merged unless it passes (Chapter 8).

### 9.2 How the suite grew

| When | Tests | Coverage | Source |
|---|---|---|---|
| Milestone 3, 24 Nov 2026 | 373 | 98% | docs/milestone-3/04-pytest-report.md |
| Milestone 4, 8 Dec 2026 | 793 | 99% | docs/milestone-4/04-pytest-report.md |
| Known-issue fixes, #175 | 797 | | The pull request's checks |
| AI extensions, #179, 16 Dec 2026 | 841 | | The pull request's checks |
| Run on 19 Dec 2026, before the fix for #183 | 841 | 99% | The first draft of this chapter |
| Final run, 20 Dec 2026 | 847 | 99% | This chapter |

The Milestone 3 and 4 reports also hold the API test cases in the course's format (the API, the inputs, the expected and actual output, and the result): 305 cases in Sprint 1 and 395 in Sprint 2, all successful. They were produced by recording the real requests and responses while the suite ran, so the actual outputs are the API's own. Chapters 4 and 5 summarise them, including every case where the actual output first differed from the expected one, and the fix.

### 9.3 What the tests cover

| Kind of test | What it checks | Examples |
|---|---|---|
| API tests, per role | Every endpoint as the right role and as the wrong ones: 401 without a login, 403 for another role or someone else's record, 422 for invalid input, 404 and 409 where they apply | test_mentors (54), test_sessions (50), test_problems (33) |
| Business rules | Matching order, capacity, status changes, escalation timing at 48 and 72 hours, checkpoints, the wellbeing rules | test_recommendations, test_escalations, test_settings_timing, test_feedback_checkpoints |
| Workflows across roles | A problem from submission to an accepted mentor, who sees what at each step, and what the student is told | test_student_journey, test_case_decisions |
| Privacy | Only IIC sees feedback; no session content is stored; nothing that identifies a student is sent to the AI model; a private note never leaks | test_ai (70), test_feedback_review, test_sessions |
| AI fallbacks | The model answering, rate-limited (429), timing out, unreachable, not configured, or replying with something unusable, and the rule-based answer that takes over | test_ai |
| Email | Emails queued in the outbox and sent once, with retries and expiry | test_email_outbox |
| Schema and documents | The 17 migrations build exactly the tables the models describe; backend/openapi.yaml is valid, up to date, and every endpoint names its user stories | test_migrations, test_openapi |

**Results by test file (847 tests, all passed).** test_ai 70; test_app 16; test_audit 21; test_auth 40; test_capacity_requests 11; test_case_decisions 28; test_cases 30; test_checks 23; test_email_outbox 20; test_escalations 24; test_feedback 36; test_feedback_checkpoints 24; test_feedback_review 32; test_fixtures 4; test_insights 14; test_mentor_pool 33; test_mentors 54; test_mentorships 38; test_migrations 1; test_models 5; test_monitoring 15; test_notifications 21; test_openapi 17; test_password_reset 14; test_problem_queue 26; test_problems 33; test_recommendations 24; test_roster 30; test_seed 2; test_sessions 50; test_settings 11; test_settings_timing 28; test_signup 26; test_student_journey 12; test_students 14.

**Coverage.** Every module is at 89% or more, and most are at 100%. Of the 59 lines not run, most are the debugging text of model classes (their __repr__ methods); the rest are six lines in mentorships/services.py and a few defensive lines elsewhere.

### 9.4 Testing beyond the automated suite

| Test | What was done | Result |
|---|---|---|
| Every page in a browser (#182, 16 Dec) | All 24 routes of the web app, for every role and the public pages, opened against a freshly seeded local API | Every page rendered its title, with no console errors |
| Frontend checks (#175, #182) | ESLint, Prettier and a production build | All passed |
| Manual testing on the hosted app (16 Dec) | The IIC role tested by Shreya | One defect, #183, fixed on 20 Dec (Chapter 6) |
| Final check of the hosted app (19 Dec) | The four demo accounts signed in to the live web app in a scripted browser, and their main pages opened | All four reached their dashboards within 3 seconds once the API was awake; no errors |
| User feedback sessions | The TA, students and mentors used the platform at the Milestone 3 and 4 reviews | Findings F-01 to F-25 and the changes they led to (Chapters 4 and 5) |

The web app has no automated tests. This is the main gap in the testing, and Chapter 10 lists it first.

<div class="page-break"></div>
