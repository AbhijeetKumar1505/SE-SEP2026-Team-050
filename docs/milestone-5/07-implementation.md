## 7. Implementation

This chapter describes how the platform is built and run: the architecture, every tool and technology the team used with what it does for us and why it was chosen, and the instructions to run the application. The stack was chosen in Milestone 2 (docs/milestone-2/tech-stack.md) and did not change, apart from the hosting, which was decided in the final sprint (Chapter 6).

### 7.1 Architecture

The platform is one web app and one REST API with one database. The web app never talks to the database: every action is an API call, and the API checks the caller's role and ownership on every request.

```text
 Browser ──► React web app (Vite build, hosted on Vercel)
                 │  HTTPS, JSON, a login token in the Authorization header
                 ▼
             Flask REST API under /api (gunicorn, hosted on Render, Singapore)
                 │                         │                      │
                 ▼                         ▼                      ▼
             PostgreSQL (Neon,        OpenRouter (a free      Email outbox table
             Singapore); SQLite       AI model), advisory     ──► "Send emails" workflow
             in development           only, with rules           (GitHub Actions) ──► Gmail
                 ▲
                 │  hourly: flask run-checks (reminders, flags, escalations)
             "Scheduled checks" workflow (GitHub Actions)
```

The API is one Flask application with one blueprint per component from the Milestone 2 design: auth, students (roster and profiles), mentors, problems, matching, mentorships, sessions, feedback, cases, monitoring, insights, notifications, settings, audit and ai, plus a small system blueprint for the health check. Each module keeps its models, schemas, services and routes together, and the routes stay thin: they validate the request, check the role, call a service and return its result. The web app has one page per screen of the Figma wireframes, grouped by role, and one file of API calls per area.

### 7.2 Tools and technologies

**Backend**

| Tool | Version | What it does for us | Why we chose it |
|---|---|---|---|
| Python | 3.12 | The language of the API and its tests | The language the whole team knows from the IITM BS programme |
| Flask | 3.1 | The web framework | Small and explicit; every module is a blueprint, so team members could work on different modules without conflicts |
| flask-smorest with marshmallow | 0.47, 4.4 | Validates every request and response against a schema, and generates the OpenAPI document from the code | One definition serves validation, error messages and the API document, so the YAML cannot drift from the code |
| SQLAlchemy with Flask-SQLAlchemy | 2.1, 3.1 | The ORM: models, queries and transactions | Works the same on SQLite and PostgreSQL, so graders need no database server |
| Flask-Migrate (Alembic) | 4.1 | 17 versioned migrations create and update the schema | Every database, local or hosted, is built the same way with flask db upgrade |
| Flask-JWT-Extended | 4.7 | Login tokens that carry the user's roles; logout revokes a token | Stateless tokens suit a separate web app and API |
| Werkzeug and itsdangerous | with Flask | Password hashing, and signed, expiring links for email verification, mentor activation and password reset | Ship with Flask; no extra service |
| Flask-Mail | 0.10 | Sends email over SMTP | Any provider works: Mailpit locally, Gmail on the hosted demo |
| Flask-CORS | 6.0 | Allows the web app's address to call the API | Needed because the hosted web app and API are on different domains |
| python-dotenv | 1.2 | Reads settings from backend/.env | Keeps secrets out of the code |
| psycopg 3 and gunicorn | 3.3, 27.0 | The PostgreSQL driver and the production web server | The standard pair for running Flask on a Python host |

**Database**

| Tool | What it does for us | Why we chose it |
|---|---|---|
| SQLite | The database in development and in every test (a fresh in-memory one per test) | Nothing to install; tests are fast and isolated |
| PostgreSQL on Neon (free plan, Singapore) | The hosted demo's database | Managed PostgreSQL with a free plan, in the same region as the API |

**Frontend**

| Tool | Version | What it does for us | Why we chose it |
|---|---|---|---|
| React | 19 | The web app's pages and components | Agreed by the team in Milestone 2; the most familiar UI library |
| Vite | 8 | Development server and production build | Fast reloads; passes /api to the local API, so no CORS set-up locally |
| React Router | 7 | Routes and role-based pages | Each role's pages are protected and reached from its own navigation |
| React-Bootstrap, Bootstrap 5 and Bootstrap Icons | 2.10, 5.3, 1.13 | Forms, tables, dialogs, alerts and icons | Accessible components out of the box; one token file restyles all of them |
| React Hook Form | 7 | Form state and field-level validation messages | Instant feedback in the browser, while the API still checks everything |
| Recharts | 3 | The charts on the leadership insights page (US-19) | Simple React charts; loaded only for leadership |
| Lexend and Atkinson Hyperlegible Next (Fontsource) | 5.3 | Typefaces for headings and reading | Designed for legibility; bundled from npm, so no request goes to Google |

**AI**

| Tool | What it does for us | Why we chose it |
|---|---|---|
| OpenRouter, with a free model | The problem coach, mentor fit notes, likely challenges, suggested next steps, feedback summary and wellbeing check (US-22 to US-24) | Free, and reachable with a plain HTTPS call (Python's urllib), so no SDK is needed. Emails, roll numbers and phone numbers are removed before sending. Every feature except the summary falls back to rules when the model is slow or unavailable |
| A fake AI provider | Stands in for the model in every test | Tests never call the network and always give the same result |

**Testing and code quality**

| Tool | What it does for us |
|---|---|
| pytest 9.2 and pytest-cov 7.1 | 847 automated tests with line coverage (Chapter 9) |
| The Flask test client | Calls every endpoint as each role, including the 401, 403 and 422 cases |
| openapi-spec-validator | A test checks that backend/openapi.yaml is valid OpenAPI and matches the code |
| A pytest recording plugin (docs/milestone-3/tools and docs/milestone-4/tools) | Records each request and the API's real response while the tests run, to write the API test-case documents |
| Ruff | Lints and formats the Python code; CI fails on any error |
| ESLint and Prettier | Lint and format the web app's code |

**Collaboration, review and tracking** (details and screenshots in Chapter 8)

| Tool | What it does for us |
|---|---|
| Git and GitHub | Version control; every change reaches main through a pull request |
| GitHub branch ruleset on main | Requires a pull request with one approval and the passing CI check; no force-push or deletion. The repository admin can bypass the approval, which Chapter 8 explains |
| GitHub Actions | CI on every pull request and push to main ("Backend Tests & Linting": Ruff, then pytest, keeping the output and coverage as artifacts); the hourly scheduled checks; the email workflow |
| GitHub Copilot and CodeRabbit (tried, did not review) | Both were set up to review pull requests automatically, but neither posted a review: CodeRabbit skips repositories with fewer than 10 stars, and no Copilot review was ever recorded. Chapter 8 says what the reviews actually were |
| Jira (Scrum board, timeline, sprints) | Project tracking for Milestones 1 to 3 and the start of Sprint 2, until the Jira site was suspended on 1 December 2026 |
| GitHub Projects | The project board since 3 December 2026: every item with its status, sprint, type and epic |
| GitHub Discussions and Issues | A thread per story for progress and questions; the Jira archive; one issue per defect, closed by the pull request that fixes it |
| Google Meet | Client meetings, user interviews, scrum meetings and feedback sessions |

**Design and documentation**

| Tool | What it does for us |
|---|---|
| Figma | The 25 wireframe screens and the clickable prototype (Milestone 2) |
| DBML | The ER diagram's source (er-dbml.txt in the Milestone 1 and 2 ZIP) |
| OpenAPI 3.0.3 and Swagger UI | The API document (83 operations, each naming its user stories) and an interactive page to try the API, at /api/docs/swagger |
| Markdown, marked and headless Chrome | Every report is written in Markdown in docs/ and printed to PDF by docs/build-pdf.mjs |
| Canva | The presentation slides |

**Development environment**

| Tool | What it does for us |
|---|---|
| Visual Studio Code | The editor, with shared project settings |
| WSL 2 with scripts/wsl | Runs the project on Linux on Windows, as CI does; setup.sh installs everything, start.sh starts the API, the web app, Mailpit and an hourly checks timer |
| Mailpit | Catches the emails the API sends in development, so links can be clicked without a real mailbox |
| Claude Code (an AI coding assistant) | Helped write code, tests and documents; commits it helped with carry a Co-Authored-By line. Its changes went through the same pull requests, CI and review as everyone else's |

**Hosting** (Chapter 6 explains the choice)

| Service | Plan | What runs there |
|---|---|---|
| Vercel | Hobby (free) | The web app, built from main |
| Render | Free web service, Singapore | The API under gunicorn; each deploy runs the migrations first, and deploys only after CI passes |
| Neon | Free | PostgreSQL |
| GitHub Actions | Free for public repositories | The scheduled checks and the email sender |
| Gmail | An account with an app password, stored as a GitHub secret | Sends the hosted demo's emails |

### 7.3 Instructions to run the application

**Use the hosted app.** Open https://se-sep-2026-team-050.vercel.app and log in with a demo account from Chapter 1 (password Password123!), or press its shortcut on the login page. The first request after 15 idle minutes takes up to a minute while the API wakes.

**Run it locally.** You need Python 3.12 or later, Node.js 20.19 or later with npm, and Git. Nothing else: locally the database is a SQLite file and emails are written to the API's log.

1. Get the code: unzip the code ZIP, or clone https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050.
2. Start the API. From backend/, in a terminal:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
flask db upgrade                   # creates instance/mentoring.db from the 17 migrations
flask seed-data                    # demo users, mentors, roster, problems and mentorships; safe to repeat
flask run                          # http://127.0.0.1:5000, Swagger UI at /api/docs/swagger
```

3. Start the web app. From frontend/, in a second terminal:

```bash
npm install
npm run dev                        # http://localhost:5173; /api is passed on to port 5000
```

4. Open http://localhost:5173 and log in with any demo account from Chapter 1. They have the same emails and password as on the hosted app. To make your own verified login: flask create-user EMAIL --role ROLE (it asks for the password), where ROLE is one of the four roles; repeat --role to give more than one.

**Settings.** Local development needs none: every setting has a working default. To change one, copy backend/.env.example to backend/.env; the file explains each variable. The main ones are DATABASE_URL (SQLite unless set), SECRET_KEY (production refuses to start without its own), CORS_ORIGINS and FRONTEND_URL, the MAIL_ settings, and OPENROUTER_API_KEY and OPENROUTER_MODEL (without them every AI feature answers from its rules; the feedback summary then says it is unavailable). The web app needs frontend/.env only to call an API at another address, through VITE_API_URL.

**Show the reminders and escalations without waiting days.** The checks take a time to act as "now":

```bash
flask run-checks                         # as of now: sends due reminders, raises due flags
flask run-checks --now "2026-12-23 09:00"   # as if it were that time, e.g. to show a 72-hour escalation
```

**Run the tests and checks.**

```bash
cd backend && pytest                     # 847 tests; add --cov=app for coverage
cd backend && ruff check .               # lint
cd frontend && npm run lint && npm run build
```

**Optional on Windows: WSL.** From the repository folder inside WSL, bash scripts/wsl/setup.sh installs everything once (a Python virtual environment, the frontend packages, Mailpit and a backend/.env that sends email to Mailpit, then upgrades and seeds the database). bash scripts/wsl/start.sh starts the API, the web app, Mailpit (http://localhost:8025, to read the emails and click their links) and an hourly checks timer; bash scripts/wsl/stop.sh stops them.

**Common problems**

| Problem | Fix |
|---|---|
| An error such as "no such table" after updating the code | Run flask db upgrade again: a newer migration has not been applied |
| npm install fails or Vite will not start | Check node -v: versions older than 20.19 are not supported |
| Port 5173 is in use | Vite picks the next free port and prints it; open that address instead |
| Port 5000 is in use | Stop the other program. The web app's development server sends /api to port 5000 (frontend/vite.config.js) |
| A page sends you to another dashboard | The page belongs to another role: use the role menu in the header, or log in as that role |
| Sign-up says the student is not registered | Sign-up only works for roll numbers on IIC's roster: log in as IIC and add the student under Registered students first |
| A sign-up or reset link never arrives locally | Locally, emails are printed in the API's terminal; copy the link from there (or use Mailpit in WSL) |
| The hosted app takes a minute on the first click | The free API host was asleep; it answers normally once awake |

The root README.md, backend/README.md and frontend/README.md have the same instructions with more detail, and docs/deployment.md explains how to set up the hosted version from scratch.

<div class="page-break"></div>
