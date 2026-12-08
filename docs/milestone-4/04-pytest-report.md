## pytest Report (Sprint 2)

The backend's automated tests are pytest tests in [`backend/tests/`](../../backend/tests/). This report gives the results of a full run of the Sprint 1 and Sprint 2 tests together (SCRUM-83). The complete output, with one line per test and the coverage of each file, is in [`build/pytest-output.txt`](build/pytest-output.txt).

### Result

| | |
|---|---|
| Tests | **793** |
| Passed | **793** |
| Failed, errors, skipped | 0 |
| Duration | 17 min 54 s |
| Line coverage of `backend/app/` | **99%** (4,504 statements, 56 not run) |
| Date | 8 Dec 2026, on the `main` branch (commit 8197dc9) |

### How it was run

```text
platform: Linux (WSL2), Python 3.12.16, pytest 9.2.0, pytest-cov 7.1.0
database: SQLite in memory, a fresh one for each test (FLASK_CONFIG=testing)
AI:       a fake provider; no test calls the network
command:  cd backend && pytest -o addopts="" -v --cov=app --cov-report=term-missing
```

The same suite runs in continuous integration (GitHub Actions, the "Backend Tests & Linting" check) on every pull request and every push to `main`. A pull request cannot be merged into `main` unless it passes. Each CI run keeps its output as the `pytest-output` and `coverage-report` artifacts.

### Failures found and fixed during Sprint 2

The Sprint 2 tests found real problems before they reached a release. Each is described, with the request, the cause and the fix, in the [API test cases](01-api-test-cases.md#where-the-actual-output-differed-from-the-expected-and-the-fix) and the [issue log](05-issue-log.md), which also covers the problems found by testing the web app. A full run of the branch with the SCRUM-126 to SCRUM-153 tests (pushed on 6 Dec), before those fixes were in `main`, had three failures:

| Test | Failure | Fix |
|---|---|---|
| `test_feedback_has_no_numeric_or_star_rating_anywhere` | The `feedback` table still had a `rating` column | Dropped by migration `ebdd4dffd264` (PR #166) |
| `test_the_mentor_dashboard_counts_held_sessions_this_month` | 500: `TypeError: can't compare offset-naive and offset-aware datetimes` | The dashboard compares times in UTC (PR #166) |
| `test_a_private_note_is_never_shown_to_the_other_participant_or_to_iic` | The same 500, from the mentor dashboard | The same fix |

### Results by test file

| Test file | What it tests | Tests | Passed |
|---|---|---|---|
| `test_mentorships.py` | US-05 the student's mentorship, US-06 goal and next steps, access for non-participants | 38 | 38 |
| `test_cases.py` | US-07 asking IIC to change or end a mentorship, or raising a concern | 30 | 30 |
| `test_feedback.py` | US-08 and US-12 progress feedback: values, visibility, no rating | 36 | 36 |
| `test_sessions.py` | US-11 sessions: date rules, durations, confirmation, counts, no content stored | 47 | 47 |
| `test_checks.py` | US-11 the 24-hour reminder, and the scheduled checks runner | 23 | 23 |
| `test_feedback_checkpoints.py` | US-12 checkpoint reminders and the Feedback overdue flag | 24 | 24 |
| `test_mentors.py` | US-09 accepting and declining, US-10 availability, US-13 ending a mentorship | 54 | 54 |
| `test_monitoring.py` | US-17 IIC's monitoring view | 15 | 15 |
| `test_case_decisions.py` | US-18 IIC decides a case | 28 | 28 |
| `test_capacity_requests.py` | US-10 and US-18 capacity requests | 11 | 11 |
| `test_insights.py` | US-19 programme insights and the CSV export | 14 | 14 |
| `test_problems.py` | US-03 submitting a problem, US-20 guidance preferences | 33 | 33 |
| `test_escalations.py` | US-21 escalation rules | 24 | 24 |
| `test_settings_timing.py` | US-21 timing windows and default capacity, US-01 email domains | 28 | 28 |
| `test_settings.py` | US-21 topic tags | 11 | 11 |
| `test_ai.py` | US-22 problem coach, US-23 mentor fit notes, the AI module | 49 | 49 |
| `test_feedback_review.py` | US-24 feedback review, AI summary and wellbeing check | 31 | 31 |
| `test_password_reset.py` | Password reset (carried over from Sprint 1) | 14 | 14 |
| `test_signup.py` | US-01 sign-up and email verification | 25 | 25 |
| `test_students.py` | US-02 student profile | 14 | 14 |
| `test_recommendations.py` | US-04 recommended mentors | 24 | 24 |
| `test_mentor_pool.py` | US-14 IIC's mentor pool | 33 | 33 |
| `test_roster.py` | US-15 IIC's student roster | 29 | 29 |
| `test_problem_queue.py` | US-16 the problem queue, assignment and closing | 26 | 26 |
| `test_student_journey.py` | Across roles: problem limits, what each role can see, notices | 12 | 12 |
| `test_auth.py` | Login, logout, tokens and role checks | 36 | 36 |
| `test_notifications.py` | Dashboard notices and emails | 21 | 21 |
| `test_audit.py` | The audit log | 21 | 21 |
| `test_app.py` | The application, configuration and error format | 14 | 14 |
| `test_openapi.py` | The OpenAPI document: valid, complete, up to date, with the story index | 17 | 17 |
| `test_models.py`, `test_migrations.py`, `test_seed.py`, `test_fixtures.py` | Models, migrations, sample data and test fixtures | 11 | 11 |
| **Total** | | **793** | **793** |

### Coverage by module

| Module | Statements | Not run | Coverage |
|---|---|---|---|
| `auth` (sign-up, login, password reset, roles) | 414 | 5 | 99% |
| `students` (profile, roster) | 304 | 5 | 98% |
| `problems` (problems, guidance, IIC queue) | 331 | 4 | 99% |
| `matching` (recommendations) | 83 | 1 | 99% |
| `mentors` (mentor pool, dashboard, capacity, ending) | 625 | 10 | 98% |
| `mentorships` (goal, next steps) | 284 | 7 | 98% |
| `sessions` | 188 | 1 | 99% |
| `feedback` | 96 | 1 | 99% |
| `cases` (requests, decisions) | 226 | 1 | 100% |
| `monitoring` (view, flags, checks, escalations, review) | 550 | 5 | 99% |
| `insights` | 129 | 0 | 100% |
| `ai` (provider, problem coach, fit notes, summary, wellbeing) | 309 | 2 | 99% |
| `notifications` | 191 | 4 | 98% |
| `audit` | 83 | 1 | 99% |
| `settings` (tags, timing, domains) | 250 | 5 | 98% |
| Shared code (app factory, configuration, errors, OpenAPI, logging, seed data) | 441 | 4 | 99% |
| **Total** | **4,504** | **56** | **99%** |

Each file's missing line numbers are in [`build/pytest-output.txt`](build/pytest-output.txt).

### Reproducing the run

From `backend/`, with the virtual environment active (see the [backend README](../../backend/README.md)):

```bash
pytest                         # quick: one dot per test
pytest --cov=app               # with coverage, as CI runs it
pytest -o addopts="" -v --cov=app --cov-report=term-missing   # this report's run: one line per test
```
