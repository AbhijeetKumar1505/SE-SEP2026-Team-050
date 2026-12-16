# IITM BS Mentoring: backend

The REST API of the Student Mentoring and Career Support Platform (Team 050). It is one Flask application, split into one module per component of the Milestone 2 design (C1 to C14). The stack and the reasons for it are in [docs/milestone-2/tech-stack.md](../docs/milestone-2/tech-stack.md).

## Requirements

- Python 3.12 or later
- Nothing else for local development: the database is a SQLite file, and emails are printed to the log instead of being sent.

## Set up and run

From this folder (`backend/`):

```bash
python -m venv .venv
```

Activate the environment. On Windows (PowerShell): `.venv\Scripts\Activate.ps1`. On macOS or Linux: `source .venv/bin/activate`. Then:

```bash
pip install -r requirements-dev.txt
flask db upgrade
flask create-user you@example.com --role iic
flask run
```

`flask db upgrade` creates the database tables (in `instance/mentoring.db`). `flask create-user` makes an account you can log in with; it asks for a password. Use `--role` with `student`, `mentor`, `iic` or `leadership`.

The API runs at http://127.0.0.1:5000. Check it with http://127.0.0.1:5000/api/health, and browse every endpoint in Swagger UI at http://127.0.0.1:5000/api/docs/swagger. To call a protected endpoint there, log in with `POST /api/auth/login`, copy the `access_token`, and paste it into **Authorize**.

To change a setting, copy `.env.example` to `.env` and edit it. Local development needs no changes.

## Commands

| Command | What it does |
|---|---|
| `flask run` | Starts the development server on port 5000 |
| `pytest` | Runs the tests (`pytest --cov=app` adds a coverage report) |
| `ruff check .` and `ruff format .` | Lints and formats the code |
| `flask openapi write --format=yaml openapi.yaml` | Regenerates `openapi.yaml`, the Swagger (OpenAPI) document submitted with Milestones 3 and 4 |
| `flask routes` | Lists every URL the API serves |
| `flask db upgrade` | Brings the database up to the latest migration |
| `flask db migrate -m "what changed"` | Generates a migration after a model change. Review it, then commit it with the model |
| `flask create-user EMAIL --role ROLE` | Creates a verified account, such as the first IIC coordinator |
| `flask seed-data` | Fills the database with sample users, mentors, problems, mentorships and IIC's roster. Safe to run again |
| `flask run-checks` | Sends the reminders that are due and raises the flags that are due (see [Scheduled checks](#scheduled-checks)). Safe to run again |
| `flask send-emails` | Sends the emails waiting in the email outbox, when `MAIL_OUTBOX=true` (the hosted demo; see [docs/deployment.md](../docs/deployment.md#6-emails-gmail-through-github-actions)) |

## How the code is organised

```text
backend/
  app/
    __init__.py     create_app(): configuration, extensions and module registration
    config.py       development, testing and production settings, read from environment variables
    extensions.py   SQLAlchemy, migrations, JWT, mail, CORS and the flask-smorest Api
    errors.py       the single JSON error format
    openapi.py      shared OpenAPI parts: error responses, login scheme, epics, stories() and errors()
    log.py          log format and one log line per request
    models.py       helpers shared by the modules' models (utcnow)
    modules.py      the list of module blueprints, in registration order
    system.py       GET /api/health
    auth/ ... audit/   one package per component (C1-C14), each served under /api/<module>
  migrations/       database migrations (Alembic, through Flask-Migrate)
  tests/            pytest suite; conftest.py has make_user and login_as for protected endpoints
  openapi.yaml      the generated API document (kept in step with the code by a test)
```

Each module package grows four files as its stories are built:

- `routes.py`: HTTP only. It reads the request, calls a service and returns the result.
- `schemas.py`: marshmallow schemas that validate requests and shape responses. They also produce the OpenAPI document.
- `services.py`: the business rules. pytest tests them without going through HTTP.
- `models.py`: SQLAlchemy tables for the module.

## Login and access control

There are four roles: `student`, `mentor`, `iic` (IIC coordinator) and `leadership`. `POST /api/auth/login` returns an access token that lasts 8 hours and carries the user's roles; send it as `Authorization: Bearer <token>`. `POST /api/auth/logout` revokes it, and `GET /api/auth/me` returns the logged-in user with their roles, name and (for students) roll number.

### Student sign-up (US-01)

Students create their own accounts. Mentors are activated by IIC instead (US-14).

1. **`POST /api/auth/signup`** with `email`, `roll_number` and `password` (at least 8 characters). The checks run in this order, and a refusal stores nothing:
   - the email must be on an approved domain in `email_domain` (422 "Use your IITM BS institute email.");
   - the roll number must be on IIC's roster, `roster_entry`, and not removed (403 "You are not registered with IIC. Please contact IIC to register.");
   - the email must be the one IIC registered for that roll number (422);
   - no verified account may exist for the roll number or the email (409 "... Log in instead.").

   On success the account is created unverified, and the student's name comes from the roster. A link that works for 24 hours is emailed to the student. Signing up again before verifying sets the new password and sends a new link.
2. **`POST /api/auth/verify-email`** with the `token` from the link. This activates the account and returns a login token, like `POST /api/auth/login`. An unknown or replaced link gets 404, a used one 409, and an expired one 410.
3. **`POST /api/auth/resend-verification`** with `email` sends a new link. It always answers 204, so it doesn't reveal who has signed up.

**Password reset (SCRUM-172).** Any account that can log in (a verified student, an activated mentor, IIC or leadership):

1. **`POST /api/auth/password-reset`** with `email` emails a link that works once, for one hour. It always answers 204. Asking again replaces the link, and accounts that can't log in yet get nothing (they use their sign-up or activation link).
2. **`POST /api/auth/password-reset/<token>`** with the new `password` (at least 8 characters) sets it and answers 204. An unknown or replaced link gets 404, and a used or expired one 410. The owner is emailed that the password changed, and the reset is in the audit log. Tokens already issued stay valid until they expire (8 hours).

Only a SHA-256 hash of each link's token is stored. In development the email, with its link, is written to the Flask log. `flask seed-data` puts three students on the roster who haven't signed up yet, to try it with: `23F1002345`, `23F1002346` and `24F1000101`, each with the email `<roll number>@ds.study.iitm.ac.in`.

### IIC's roster (US-15)

Only students on IIC's roster can sign up or submit a problem. IIC keeps the roster up to date with these endpoints, which are all for IIC only:

| Endpoint | What it does |
|---|---|
| `GET /api/students/roster` | Lists the students, each with whether they have signed up and completed their profile, plus the result of the last import |
| `POST /api/students/roster/import` | Imports CSV rows. The template's columns are `name`, `roll number` and `institute email`; the web app sends them as `name`, `roll_number` and `institute_email`. Valid rows are saved, and a roll number already on the roster is updated instead of duplicated. Invalid rows come back in `errors`, each with its CSV row number (the header is row 1) and the reason |
| `POST /api/students/roster` | Adds one student, with the same checks as the import |
| `POST /api/students/roster/<id>/remove` | Removes a student, with a reason. Their sign-up and new problems are refused with "You are not registered with IIC". An account and mentorship they already have carry on |

Each import, addition and removal is recorded in the audit log. In tests, the `sample_student` fixture is on the roster; a student you create yourself needs a `RosterEntry` to submit a problem.

### IIC's mentor pool (US-14)

Mentors don't sign up. IIC adds them, verifies them, and the platform emails each one an activation link. A mentor moves through these statuses:

```text
pending_verification --IIC verifies--> verified --mentor uses the link--> active   (or removed)
```

| Endpoint | Who | What it does |
|---|---|---|
| `GET /api/mentors` | IIC | Lists every mentor with their status, expertise, availability and load |
| `POST /api/mentors` | IIC | Adds one mentor as *Pending verification* |
| `POST /api/mentors/import` | IIC | Imports CSV rows: `name`, `email`, `expertise tags` and `experience`, with several values separated by semicolons. A known email is updated, not duplicated. Invalid rows come back with their row number and reason |
| `POST /api/mentors/<id>/verify` | IIC | Sets the expertise tags, records who verified the mentor and when, and emails an activation link that works for 7 days |
| `POST /api/mentors/<id>/resend-activation` | IIC | Sends a new link; older ones stop working |
| `POST /api/mentors/<id>/capacity-requests` | IIC | Asks an active, available mentor to take one more student, for example one at capacity (US-18). The mentor is notified and answers with `POST /api/mentors/capacity-requests/<id>/answer`. Their capacity rises by one only if they accept. One request at a time |
| `GET /api/mentors/activation/<token>` | anyone | Checks a link (404 unknown or replaced, 410 used or expired) |
| `POST /api/mentors/activation/<token>` | anyone | Sets the mentor's password and activates the account, then logs them in |

Only mentors who are active, have activated their account and have said they are available can be recommended or assigned. Recommendations (US-04) and assignment (US-16) must start from `mentors.services.assignable_mentors()`. Sign-up and activation links share the `email_verification` table, with a `purpose` that keeps one from working as the other. `flask seed-data` adds Kavya Iyer (`kavya.iyer@example.com`) as a pending mentor, to try verification and activation.

### Recommended mentors (US-04)

IIC sees up to four mentors for each problem that is still waiting for one: `GET /api/matching/problems/<id>/recommendations`. The rule is fixed, with no machine learning:

1. **Who is considered:** only mentors from `assignable_mentors()` (active, activated and available) who are below their capacity. A mentor's load counts their pending and active mentorships.
2. **Who is recommended:** mentors who share at least one topic tag with the problem.
3. **The order:** most shared tags, then fewest mentees, then the lowest mentor ID.

Each mentor comes back with `shared_tags`, their availability, and their `load` against `capacity`. When nobody shares a tag, the list is empty. `GET /api/matching/problems/<id>/eligible-mentors` lists every mentor who could take the problem, in the same order, so IIC can look further. Both endpoints are IIC only, and they return 409 for a problem that is assigned, closed or withdrawn. Recommendations are worked out on each request; the `recommendation` table from the Milestone 2 design isn't used.

### IIC's problem queue and assignment (US-16)

All IIC only:

| Endpoint | What it does |
|---|---|
| `GET /api/problems/queue` | Problems waiting for IIC: *Reassignment needed* first, then the oldest first |
| `GET /api/problems/<id>` | The problem with the student's profile. Opening a *Submitted* problem moves it to *Under review* |
| `POST /api/problems/<id>/assign` | Takes `{mentor_id}` and creates a pending mentorship. The problem moves to *Awaiting mentor*, the mentor has the response window (72 hours by default) to accept, and both sides are notified |
| `POST /api/problems/<id>/close` | Takes `{reason}` and closes a problem without a mentor. The reason is required and sent to the student |

Assigning returns 409 in these cases: the problem isn't waiting for a mentor; the student already has a mentor or a pending assignment; the mentor isn't in `assignable_mentors()`; or the mentor is at capacity. Each mentorship records who assigned it (`assigned_by_user_id`).

One exception: a problem the escalation checks handed back as *Reassignment needed* while its mentorship was still active (no session for too long, US-21) can be given a new mentor. The new assignment ends the old mentorship (*Ended by IIC*), resolves its flags and tells the old mentor.

### IIC's monitoring view (US-17)

`GET /api/monitoring`, IIC only, returns four parts:

| Part | What it holds |
|---|---|
| `rows` | Every active mentorship: student, mentor, start date, held and confirmed sessions, last session date, latest progress feedback with its comment, active flags, and the open case if there is one. Flagged rows come first. `?flag=inactive` (or `reassignment_needed`, `first_session_overdue`, `feedback_overdue`) keeps only the rows with that flag |
| `cases` | Cases waiting for IIC's decision, oldest first |
| `settings` | The timing windows behind the flags, as IIC has set them, such as `inactive_days` |
| `daily_checks` | When the checks last ran in full (`last_run`), the reminders sent in the 24 hours up to then, and any check that failed |

The view only reads what the scheduled checks stored: the flags in `monitoring_flag` and each full run in `check_run`. It never shows a session's private note or what was discussed.

### Cases: asking IIC to change or end a mentorship (US-07)

`POST /api/cases` opens a case for IIC about an active mentorship:

| `case_type` | Who can open it | What it asks |
|---|---|---|
| `change` | The student | A different mentor |
| `end` | The student | End the mentorship |
| `misconduct` | The student or the mentor | IIC to look into a concern |

- `details` must be 30 to 500 characters, not counting spaces around the text (the C8 rule).
- A mentor asking to change or end gets 403, because a mentor ends the mentorship themselves, with a reason.
- A mentorship that isn't active, or that already has a case under review, gets 409.
- The mentorship stays active until IIC decides (US-18). The coordinator who assigned the mentor is notified, or every IIC user if no one did. The notice doesn't repeat what the reporter wrote.
- The other participant isn't told. `case_open` in the mentorship view is true only for the person who raised the case.

### Cases: IIC hears both sides and decides (US-18)

All IIC only:

| Endpoint | What it does |
|---|---|
| `GET /api/cases/<id>` | The case: what the reporter wrote and whether they are the `student` or the `mentor`, the other side once recorded, the mentorship's monitoring row, and the history of the case and the mentorship, newest first |
| `PUT /api/cases/<id>/response` | Records the other participant's side, `text` of 1 to 1000 characters, after IIC speaks to them. The audit log notes that it was recorded, not what was said |
| `POST /api/cases/<id>/decide` | Decides, with a `reason` of 10 to 500 characters |

| `decision` | What happens |
|---|---|
| `no_change` | The mentorship continues |
| `reassign` | IIC ends the mentorship (`end_by_iic` frees the capacity and resolves the flags), and the problem returns to the queue as *Reassignment needed*, with the reason |
| `end_mentorship` | IIC ends the mentorship and closes the problem |
| `remove_mentor` | Only for a concern, and only once the mentor's side is recorded. The mentor becomes `removed`, so `assignable_mentors()` never returns them again. Every mentorship and pending assignment of theirs ends, and those students return to the queue and are told IIC is finding them another mentor |

- Both participants get a `case_decided` notice with the outcome and IIC's reason. The decision, coordinator and time are in the audit log (`decide_case`).
- A decided case can't be changed (409). If the mentorship has already ended, only `no_change` and `remove_mentor` are allowed.
- A concern on its own never removes a mentor; only a coordinator's `remove_mentor` decision does.

### IIC's settings: timing windows, capacity and email domains (US-21, US-01)

All IIC only. The topic tags are at `/api/settings/tags`.

| Endpoint | What it does |
|---|---|
| `GET /api/settings/timing` | The windows the scheduled checks use, and the default mentor capacity |
| `PUT /api/settings/timing` | Changes them all at once (every value, as whole numbers). The audit log records what changed |
| `GET /api/settings/domains` | The approved email domains, with the number of accounts on each |
| `POST /api/settings/domains` | Approves a domain, such as `es.study.iitm.ac.in` |
| `DELETE /api/settings/domains/<domain>` | Stops new sign-ups from it. Accounts already on it keep working, and the last domain can't be removed |

| Value | Window (`timing_window` rule) | Default | Limits |
|---|---|---|---|
| `accept_hours` | `assignment_response` | 72 hours | 1 to 720 |
| `reminder_hours` | `assignment_reminder` | 48 hours | 1 to 720, and less than `accept_hours` |
| `first_session_days` | `first_session_overdue` | 10 days | 1 to 90 |
| `inactive_days` | `session_inactive` | 14 days | 1 to 90 |
| `reassign_days` | `reassignment_needed` | 7 days | 1 to 90 |
| `feedback_days` | `feedback_checkpoint` | 14 days | 1 to 90 |
| `feedback_overdue_days` | `feedback_overdue` | 7 days | 1 to 90 |
| `default_capacity` | the `setting` table | 1 student | 1 to 20 |

- The windows are stored in hours (`app/settings/timing.py` converts days).
- The checks read the windows through `timing_hours()`, so a change applies from their next run.
- The default capacity applies to mentors added from then on; current mentors keep theirs.

### Programme insights (US-19)

`GET /api/insights?range=3m` (also `6m` and `12m`) is for leadership and IIC. `GET /api/insights/export?range=3m` returns the same report as a CSV file. Both give aggregates only, never a name, an email or a problem's text.

| Figure | How it is counted |
|---|---|
| `problems_submitted`, `change_pct` | Problems submitted in the range, and the change on the previous period of the same length (`null` if that period had none) |
| `median_days_to_assignment` | For problems submitted in the range: from submission to IIC's first assignment (`null` if none was assigned) |
| `still_unassigned` | Problems from the range that are *Submitted*, *Under review* or *Reassignment needed* |
| `active_mentorships` | Active now |
| `topics` | Per topic tag: problems from the range, mentors available now (`assignable_mentors()` with that expertise), and those problems still unassigned. Most demand first |
| `outcomes` | Mentorships that ended in the range (by the mentor or IIC), by their latest progress feedback: `goal_met`, `some_progress`, `no_progress`, or `no_feedback` |
| `ratio_threshold` | 3: the page flags a topic when it has this many problems per available mentor |

### AI features (US-06, US-22 to US-24)

The AI features call [OpenRouter](https://openrouter.ai)'s chat completions API with a free model. Its output only advises; people decide.

- **Turning it on:** set `OPENROUTER_API_KEY` and `OPENROUTER_MODEL` (an id ending in `:free`) in `backend/.env`. Never put the key in git or the web app. Without them every feature still works, using its rules.
- **Fallback:** a timeout (`AI_TIMEOUT_SECONDS`, 20 by default), an HTTP error such as a rate limit, or a reply that can't be used never fails a request. The rule-based answer is returned instead, and `source` says which one answered (`model` or `rules`). Only the reason is logged, never the prompt or the reply.
- **Privacy:** each feature sends only what it needs, and `app/ai/services.redact()` removes emails, roll numbers and phone numbers first.
- **Tests:** they never call the network. The `fake_ai` fixture in `tests/conftest.py` puts a `FakeProvider` with scripted replies in `app.extensions["ai_provider"]`, and the testing config never has a key.

| Endpoint | Who | What |
|---|---|---|
| `POST /api/ai/problem-coach` | Student | `{description}` → up to 5 suggested tags from IIC's active list, and hints about what the description is missing (US-22) |
| `POST /api/ai/mentor-fit` | IIC | `{problem_id, mentor_ids}` → `{challenges: [...], notes: {"<mentor_id>": "..."}}`: the challenges the student is likely to meet (SCRUM-189), and for each mentor the tags they cover and miss, which of those challenges they cover, and their mentoring style beside the student's guidance preference. Keyed by ID, so the US-04 ranking never changes. Only the problem's tags and the preference, and the mentors' tags, styles, headlines and experience are sent: nothing that identifies the student, and no names (US-23) |
| `POST /api/ai/mentorships/<id>/next-steps` | The mentorship's student or mentor | `{steps: [...]}`: up to 4 suggested next steps towards the goal, none already on the list (SCRUM-190). Nothing is saved: people add the ones they want with `POST /api/mentorships/<id>/steps`. Only the goal, the problem's tags, description and desired outcome, and the existing steps are sent, never session content. 409 unless the mentorship is active (US-06) |
| `POST /api/ai/mentorships/<id>/summary` | IIC | `{summary, feedback_count}`: how each side sees progress, whether they agree, and the session pattern. Only the feedback and the session dates are sent, with no names. There is no rule-based summary: 503 when the model can't answer, and the review page still shows all the feedback (US-24) |

**The feedback review and the wellbeing check (US-24).** `GET /api/monitoring/mentorships/<id>/review` (IIC) gives both sides' feedback, the session dates and durations (never what was said), the goal and next steps, the history and the wellbeing flag.

- When a student's feedback with a comment is saved, `app/ai/wellbeing.py` checks the comment: only the comment goes to the model. If it may need IIC, the mentorship gets a `wellbeing` flag (`monitoring_flag` keeps the feedback, the words that raised it, why, and `source`). It shows first on the monitoring view, even after the mentorship ends.
- The rules always run as well: they decide when the model can't answer, and a mention of self-harm or hopelessness is flagged even when the model sees no concern.
- One open flag per mentorship: a newer flagged comment moves it. Only IIC closes it, with `POST /api/monitoring/mentorships/<id>/wellbeing-flag/resolve` and `{outcome: "reviewed" | "dismissed"}` (*I'll follow up* or *Not a concern*). Nothing else changes and nobody is contacted.
- A failing check never fails or loses the student's feedback: the feedback is committed first.

To add a feature, put its prompt, its checks on the reply and its rules in a module like `app/ai/coach.py`, and call `services.ask(system, user, parse=..., fallback=...)`.

### Protecting endpoints

Protect an endpoint with `@blp.auth(...)`. It refuses the request and also documents the rule in the YAML:

```python
@blp.auth()  # any logged-in user, otherwise 401
@blp.auth("iic")  # IIC coordinators only, otherwise 403
@blp.auth("student", "iic")  # either role
```

Roles decide what kind of user may call an endpoint. Ownership decides which records they may see: a student may open only their own problem. Check it inside the endpoint:

```python
from app.auth.access import get_current_user, require_owner_or

problem = services.get_problem(problem_id)
require_owner_or(problem.student.user_id, "iic")  # the owner, or IIC; otherwise 403
```

Every refusal uses the shared error format: 401 when the token is missing, invalid, expired or logged out, and 403 when the role or owner is wrong. In tests, `login_as("iic")` from `tests/conftest.py` returns the headers for a request as a new user with that role.

## Adding an endpoint

Every module's `routes.py` already has a blueprint, `blp`. An endpoint looks like this:

```python
@blp.route("/<int:problem_id>")
@blp.stories("US-05")  # the user stories it implements
@blp.auth("student", "iic")  # who may call it (adds 401 and 403)
@blp.errors(404)  # other errors it can return
@blp.response(200, ProblemSchema)  # the success response
def get_problem(problem_id):
    """Get one problem

    Returns the problem with its current status. Students see only their own problems.
    """
    return services.get_problem(problem_id)
```

- **`@blp.stories(...)` is required.** It puts `x-user-stories` on the endpoint in the YAML, which Milestones 3 and 4 grade, and a test fails if any endpoint leaves it out.
- **`@blp.auth(...)` comes before `@blp.arguments`,** so a missing login gets a 401 before the body is validated.
- **`@blp.errors(...)` lists the other errors the endpoint can return.** It uses the shared responses: 400, 401, 403, 404, 409, 422 and 500. Validation errors (422) are added automatically by `@blp.arguments`.
- **The docstring becomes the documentation.** Its first line is the endpoint's summary in Swagger UI, and the rest is its description.

After adding or changing an endpoint, regenerate the YAML and commit it with the code:

```bash
flask openapi write --format=yaml openapi.yaml
```

A test fails if `openapi.yaml` no longer matches the code. The shared parts of the document (the error format, the login scheme and the epic each module belongs to) are in `app/openapi.py`.

### List endpoints

An endpoint that returns a list pages through it with `QueryPage` from `app/openapi.py`. The view returns a SQLAlchemy query, and only the requested page is fetched:

```python
@blp.route("")
@blp.stories("US-16")
@blp.auth("iic")
@blp.response(200, ProblemSchema(many=True))
@blp.paginate(QueryPage, page_size=20, max_page_size=100)
def list_queue():
    """List the problem queue"""
    return services.queue()  # a query, already ordered
```

Clients choose the page with `?page=2&page_size=20`. The `X-Pagination` response header gives the total and the page count.

## Recording actions and notifying people

Most stories have to keep a record of a decision (C14) and tell someone about it (C13). Both helpers join the change you are making, so call them before you commit:

```python
from app.audit import services as audit
from app.notifications import services as notifications

mentorship.status = "active"
audit.record("accept_assignment", "mentorship", mentorship.id, actor=get_current_user(), details="Accepted.")
notifications.notify(student.user, "acceptance_notice", link="/student", student_name=..., mentor_name=...)
db.session.commit()
```

- **`audit.record(action, entity_type, entity_id, actor=..., details=...)`** adds an entry to the audit log.
  - `action` and `entity_type` are snake_case names, such as `verify_mentor` and `mentor`.
  - `actor` must always be given: the logged-in user, or `None` for automatic actions such as the daily checks.
  - Entries are never edited or deleted, and the code refuses to do either.
  - IIC reads them with `GET /api/audit`. Add `?entity_type=mentor&entity_id=3` for one record's history.
- **`notifications.notify(user, template_key, link=..., **values)`** gives the user a dashboard notice and an email.
  - The email is sent only after the commit, so a change that fails never emails anyone. If the mail server refuses it, the notice is marked `failed` and the change still stands.
  - `link` is the page in the web app the notice opens, such as `/student`. The email links to it through `FRONTEND_URL`.
  - Each event has one template in `app/notifications/templates.py`. Add yours there with your story. A missing placeholder value is an error.
  - Users read their notices with `GET /api/notifications` (`?unread=true` for the bell) and mark them read with `POST /api/notifications/<id>/read` or `POST /api/notifications/read-all`.
- **`notifications.send_email(address, template_key, link=..., **values)`** sends only an email, with no dashboard notice. Use it for links sent before someone can log in, such as the sign-up verification link. Like `notify()`, it waits for the commit. The link isn't stored, and a refused email is only logged.
- **Never put conversation content** in an audit entry or a notification.

In development, emails are written to the log instead of being sent. In tests, check them with `mail.record_messages()`; see `tests/test_notifications.py`.

On the hosted demo the API cannot reach a mail server (Render's free plan blocks SMTP), so `MAIL_OUTBOX=true` saves each email in the `email_outbox` table with the change instead, and `flask send-emails` sends it from GitHub Actions. See `app/notifications/outbox.py` and `tests/test_email_outbox.py`.

## Scheduled checks

Reminders and escalations don't wait for a request: `flask run-checks` sends the ones that are due (C11, SCRUM-170). It runs every check in `app/monitoring/checks.py`, each in its own transaction, so a check that fails is rolled back and the others still run. The command exits with an error if any check failed.

```bash
flask run-checks                              # as of now
flask run-checks --now "2026-12-05 09:00"     # as if it were that time (UTC), to demo a 72-hour escalation
flask run-checks --only session_reminders     # one check
```

| Check | What it does | Window (C4, IIC can change it) |
|---|---|---|
| `session_reminders` | Emails both participants, and gives them a dashboard notice, before each planned session of an active mentorship (US-11). A moved session is reminded again | `session_reminder`, 24 hours |
| `assignment_reminders` | Reminds the mentor once when an assignment has had no answer (US-21) | `assignment_reminder`, 48 hours after assignment |
| `expire_assignments` | Expires an assignment with no answer: the mentor can no longer accept it and their capacity is freed. The problem goes to the top of IIC's queue as *Reassignment needed*, and the student, the mentor and the coordinator who assigned it are told (US-21) | `assignment_response`, 72 hours after assignment |
| `first_session_reminders` | Reminds the student to reach out and the mentor to watch for contact, once, when no session has been held since acceptance (US-21) | `first_session_reminder`, 7 days after acceptance |
| `first_session_overdue` | Flags *First session overdue*; a held session resolves the flag (US-21) | `first_session_overdue`, 10 days after acceptance |
| `inactive_flags` | Flags *Inactive* when no session has been held recently, counting from acceptance if there is none; a new held session resolves the flag (US-17) | `session_inactive`, 14 days |
| `reassign_inactive` | Still no session after the *Inactive* flag: flags *Reassignment needed* and returns the problem to IIC's queue. The student keeps the mentor until IIC assigns a new one, which ends the old mentorship (US-21) | `reassignment_needed`, 7 days after the *Inactive* flag |

The escalation checks are in `app/monitoring/escalations.py`, and the flags are raised and resolved with `app/monitoring/flags.py`. Each flag is raised once, and raising and resolving are recorded in the audit log.

**Running it on a schedule.** Every reminder goes out once, so the scheduler can run the checks as often as it likes; every hour keeps the session reminders close to 24 hours ahead. Each run of every check is recorded in `check_run`, which the monitoring view shows as the last daily check; runs with `--only` are not.

- In WSL, `scripts/wsl/start.sh` starts an hourly systemd timer and `stop.sh` stops it. Its output: `journalctl --user -u se050-checks`.
- On a Linux host, use cron (`crontab -e`), with the virtual environment's `flask`:

  ```cron
  0 * * * * cd /path/to/backend && /path/to/venv/bin/flask run-checks >> instance/checks.log 2>&1
  ```

**Adding a check.** Write a function in `app/monitoring/checks.py` that takes `now` and returns how many reminders or flags it sent or raised, and add it to `CHECKS`.

- Use the `now` it is given, never the clock, so tests and `--now` can choose the time.
- Read each window with `timing_hours("rule_name", default)`, so IIC can change it.
- Send reminders with `send_once(kind, record_id, user, template_key, now=now, link=..., **values)` from `app/monitoring/reminders.py`. It records each reminder in `sent_reminder` and never sends the same one twice; pass `occurrence=` for reminders that repeat for the same record, such as each feedback checkpoint.
- Raise a flag on a mentorship with `flags.raise_flag(mentorship, flag_type, now=now, rule="rule_name")` from `app/monitoring/flags.py`, and resolve it with `flags.resolve(...)`.
- Test it by calling `run_checks(now=..., only=["your_check"])`; see `tests/test_checks.py` and `tests/test_escalations.py`.

## Errors

Every error, including validation failures and unexpected server errors, comes back in one JSON shape:

```json
{
  "code": 422,
  "status": "Unprocessable Entity",
  "message": "Some fields are invalid.",
  "errors": {"json": {"description": ["Shorter than minimum length 30."]}}
}
```

`errors` appears only on validation failures. In routes and services, raise errors with `flask_smorest.abort(404, message="No problem with ID 12.")`. Unexpected exceptions are logged with their traceback and returned as a plain 500, without internal details.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `FLASK_CONFIG` | `development` | `development`, `testing` or `production` |
| `SECRET_KEY` | a development-only value | Signs tokens and links. Production refuses to start without its own value |
| `DATABASE_URL` | SQLite in `instance/mentoring.db` | Set to a PostgreSQL URL on the host |
| `CORS_ORIGINS` | `http://localhost:5173` | Frontend origins allowed to call the API |
| `FRONTEND_URL` | `http://localhost:5173` | Where the web app runs, for the links in emails |
| `MAIL_SUPPRESS_SEND` | `true` | `true` writes emails to the log instead of sending them |
| `MAIL_SERVER`, `MAIL_PORT`, `MAIL_USE_TLS`, `MAIL_USERNAME`, `MAIL_PASSWORD` | `localhost`, `25`, `false`, none, none | The SMTP server, such as Mailpit in WSL |
| `MAIL_OUTBOX` | `false` | The hosted demo: save emails in the `email_outbox` table for `flask send-emails`, as Render's free plan blocks SMTP ([docs/deployment.md](../docs/deployment.md#6-emails-gmail-through-github-actions)) |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | none | The AI model. Without them every AI feature answers with its rules |

The full list is in `.env.example`.
