"""Write docs/milestone-4/04-pytest-report.md from build/pytest-output.txt (a -v run with --cov-report=term-missing).

    python ../docs/milestone-4/tools/gen_report.py ../docs/milestone-4/build/pytest-output.txt \
        ../docs/milestone-4/04-pytest-report.md "<date>" "<platform line>"
"""

import re
import sys
from collections import defaultdict
from pathlib import Path

output, out_path, run_date, platform = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
text = output.read_text(encoding="utf8")

# What each test file tests, in story order. Sprint 2 files first.
FILES = {
    "test_mentorships.py": "US-05 the student's mentorship, US-06 goal and next steps, access for non-participants",
    "test_cases.py": "US-07 asking IIC to change or end a mentorship, or raising a concern",
    "test_feedback.py": "US-08 and US-12 progress feedback: values, visibility, no rating",
    "test_sessions.py": "US-11 sessions: date rules, durations, confirmation, counts, no content stored",
    "test_checks.py": "US-11 the 24-hour reminder, and the scheduled checks runner",
    "test_feedback_checkpoints.py": "US-12 checkpoint reminders and the Feedback overdue flag",
    "test_mentors.py": "US-09 accepting and declining, US-10 availability, US-13 ending a mentorship",
    "test_monitoring.py": "US-17 IIC's monitoring view",
    "test_case_decisions.py": "US-18 IIC decides a case",
    "test_capacity_requests.py": "US-10 and US-18 capacity requests",
    "test_insights.py": "US-19 programme insights and the CSV export",
    "test_problems.py": "US-03 submitting a problem, US-20 guidance preferences",
    "test_escalations.py": "US-21 escalation rules",
    "test_settings_timing.py": "US-21 timing windows and default capacity, US-01 email domains",
    "test_settings.py": "US-21 topic tags",
    "test_ai.py": "US-22 problem coach, US-23 mentor fit notes, the AI module",
    "test_feedback_review.py": "US-24 feedback review, AI summary and wellbeing check",
    "test_password_reset.py": "Password reset (carried over from Sprint 1)",
    "test_signup.py": "US-01 sign-up and email verification",
    "test_students.py": "US-02 student profile",
    "test_recommendations.py": "US-04 recommended mentors",
    "test_mentor_pool.py": "US-14 IIC's mentor pool",
    "test_roster.py": "US-15 IIC's student roster",
    "test_problem_queue.py": "US-16 the problem queue, assignment and closing",
    "test_student_journey.py": "Across roles: problem limits, what each role can see, notices",
    "test_auth.py": "Login, logout, tokens and role checks",
    "test_notifications.py": "Dashboard notices and emails",
    "test_audit.py": "The audit log",
    "test_app.py": "The application, configuration and error format",
    "test_openapi.py": "The OpenAPI document: valid, complete, up to date, with the story index",
}
PLATFORM = ["test_models.py", "test_migrations.py", "test_seed.py", "test_fixtures.py"]

MODULES = [
    ("auth", "`auth` (sign-up, login, password reset, roles)"),
    ("students", "`students` (profile, roster)"),
    ("problems", "`problems` (problems, guidance, IIC queue)"),
    ("matching", "`matching` (recommendations)"),
    ("mentors", "`mentors` (mentor pool, dashboard, capacity, ending)"),
    ("mentorships", "`mentorships` (goal, next steps)"),
    ("sessions", "`sessions`"),
    ("feedback", "`feedback`"),
    ("cases", "`cases` (requests, decisions)"),
    ("monitoring", "`monitoring` (view, flags, checks, escalations, review)"),
    ("insights", "`insights`"),
    ("ai", "`ai` (provider, problem coach, fit notes, summary, wellbeing)"),
    ("notifications", "`notifications`"),
    ("audit", "`audit`"),
    ("settings", "`settings` (tags, timing, domains)"),
]

# ---- results by file
results = defaultdict(lambda: defaultdict(int))
for m in re.finditer(r"^tests/(test_\w+\.py)::.+? (PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS) +\[ *\d+%\]", text, re.M):
    results[m.group(1)][m.group(2)] += 1
total = sum(sum(v.values()) for v in results.values())
passed = sum(v["PASSED"] for v in results.values())
others = total - passed
summary = re.search(r"=+ (.*) in ([\d.]+)s(?: \(([\d:]+)\))? =+\s*$", text, re.M)
duration_s = float(summary.group(2))
duration = f"{int(duration_s // 60)} min {round(duration_s % 60)} s"

# ---- coverage
cov = {}
for m in re.finditer(r"^(app/\S+\.py)\s+(\d+)\s+(\d+)\s+(\d+)%", text, re.M):
    cov[m.group(1)] = (int(m.group(2)), int(m.group(3)))
cov_total = re.search(r"^TOTAL\s+(\d+)\s+(\d+)\s+(\d+)%", text, re.M)
stmts, miss, pct = int(cov_total.group(1)), int(cov_total.group(2)), int(cov_total.group(3))

by_module = defaultdict(lambda: [0, 0])
for path, (s, m_) in cov.items():
    parts = path.split("/")
    key = parts[1] if len(parts) > 2 else "shared"
    by_module[key][0] += s
    by_module[key][1] += m_

lines = []
add = lines.append
add("## pytest Report (Sprint 2)\n")
add(
    "The backend's automated tests are pytest tests in [`backend/tests/`](../../backend/tests/). This report gives "
    "the results of a full run of the Sprint 1 and Sprint 2 tests together (SCRUM-83). The complete output, with one "
    "line per test and the coverage of each file, is in [`build/pytest-output.txt`](build/pytest-output.txt).\n"
)
add("### Result\n")
add("| | |\n|---|---|")
add(f"| Tests | **{total}** |")
add(f"| Passed | **{passed}** |")
add(f"| Failed, errors, skipped | {others} |")
add(f"| Duration | {duration} |")
add(f"| Line coverage of `backend/app/` | **{pct}%** ({stmts:,} statements, {miss} not run) |")
add(f"| Date | {run_date} |\n")
add("### How it was run\n")
add("```text")
add(platform)
add("database: SQLite in memory, a fresh one for each test (FLASK_CONFIG=testing)")
add("AI:       a fake provider; no test calls the network")
add('command:  cd backend && pytest -o addopts="" -v --cov=app --cov-report=term-missing')
add("```\n")
add(
    "The same suite runs in continuous integration (GitHub Actions, the \"Backend Tests & Linting\" check) on every "
    "pull request and every push to `main`. A pull request cannot be merged into `main` unless it passes. Each CI run "
    "keeps its output as the `pytest-output` and `coverage-report` artifacts.\n"
)
add("### Failures found and fixed during Sprint 2\n")
add(
    "The Sprint 2 tests found real problems before they reached a release. Each is described, with the request, the "
    "cause and the fix, in the [API test cases](01-api-test-cases.md#where-the-actual-output-differed-from-the-expected-and-the-fix) "
    "and the [issue log](05-issue-log.md), which also covers the problems found by testing the web app. "
    "A full run of the branch with the SCRUM-126 to SCRUM-153 tests (pushed on 6 Dec), before those fixes were in "
    "`main`, had three failures:\n"
)
add("| Test | Failure | Fix |")
add("|---|---|---|")
add(
    "| `test_feedback_has_no_numeric_or_star_rating_anywhere` | The `feedback` table still had a `rating` column | "
    "Dropped by migration `ebdd4dffd264` (PR #166) |"
)
add(
    "| `test_the_mentor_dashboard_counts_held_sessions_this_month` | 500: `TypeError: can't compare offset-naive and "
    "offset-aware datetimes` | The dashboard compares times in UTC (PR #166) |"
)
add(
    "| `test_a_private_note_is_never_shown_to_the_other_participant_or_to_iic` | The same 500, from the mentor "
    "dashboard | The same fix |\n"
)
add("### Results by test file\n")
add("| Test file | What it tests | Tests | Passed |")
add("|---|---|---|---|")
for f, what in FILES.items():
    r = results.get(f)
    if r:
        add(f"| `{f}` | {what} | {sum(r.values())} | {r['PASSED']} |")
plat = [results[f] for f in PLATFORM if f in results]
if plat:
    add(
        f"| {', '.join(f'`{f}`' for f in PLATFORM)} | Models, migrations, sample data and test fixtures | "
        f"{sum(sum(r.values()) for r in plat)} | {sum(r['PASSED'] for r in plat)} |"
    )
missing = sorted(set(results) - set(FILES) - set(PLATFORM))
for f in missing:
    add(f"| `{f}` | | {sum(results[f].values())} | {results[f]['PASSED']} |")
add(f"| **Total** | | **{total}** | **{passed}** |\n")

add("### Coverage by module\n")
add("| Module | Statements | Not run | Coverage |")
add("|---|---|---|---|")
for key, label in MODULES:
    if key in by_module:
        s, m_ = by_module[key]
        add(f"| {label} | {s:,} | {m_} | {round(100 * (s - m_) / s) if s else 100}% |")
s, m_ = by_module.get("shared", (0, 0))
add(f"| Shared code (app factory, configuration, errors, OpenAPI, logging, seed data) | {s:,} | {m_} | {round(100 * (s - m_) / s)}% |")
add(f"| **Total** | **{stmts:,}** | **{miss}** | **{pct}%** |\n")
add("Each file's missing line numbers are in [`build/pytest-output.txt`](build/pytest-output.txt).\n")

add("### Reproducing the run\n")
add("From `backend/`, with the virtual environment active (see the [backend README](../../backend/README.md)):\n")
add("```bash")
add("pytest                         # quick: one dot per test")
add("pytest --cov=app               # with coverage, as CI runs it")
add('pytest -o addopts="" -v --cov=app --cov-report=term-missing   # this report\'s run: one line per test')
add("```")

out_path.write_text("\n".join(lines) + "\n", encoding="utf8")
print(f"total {total} passed {passed} others {others} coverage {pct}% ({stmts} / {miss}) duration {duration}")
