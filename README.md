# SE-SEP2026-Team-050

**Student Mentoring and Career Support Platform.** This is Option 2 of the IITM BS Software Engineering project for the September 2026 term.

The platform connects current IITM BS students with alumni and recent graduates for career guidance. Students registered with IIC sign up and describe the problem they need help with. IIC then assigns each student a mentor from the platform's recommendations. The platform also tracks mentoring activity and gives programme-level insights to administrators.

## Live demo

| What | Address |
|---|---|
| Web app | https://se-sep-2026-team-050.vercel.app |
| API | https://se050-mentoring-api.onrender.com (health check: [`/api/health`](https://se050-mentoring-api.onrender.com/api/health)) |
| API documentation (Swagger UI) | https://se050-mentoring-api.onrender.com/api/docs/swagger |

Sign in to the web app with a demo account, or press its shortcut on the login page. All four use the password `Password123!`:

| Role | Email |
|---|---|
| Student | rahul.student@ds.study.iitm.ac.in |
| Mentor | arun.mentor@ds.study.iitm.ac.in |
| IIC coordinator | deepa.iic@ds.study.iitm.ac.in |
| Leadership | leadership@ds.study.iitm.ac.in |

To see another role, log out from the menu under your name and log in with that role's account; the login page has a shortcut for each. The [frontend README](frontend/README.md) explains how to reach every page.

- **The first sign-in can take about a minute.** The API runs on a free plan that sleeps after 15 minutes without requests, and the first request waits while it wakes. After that, pages load in about a second. Before a demo, open the web app a minute or two early.
- **Emails are real.** Sign-up verification, password resets and mentor activation links are sent through Gmail and arrive within a few minutes. The demo accounts' addresses are made up, so they never receive email: their notices appear under the bell instead.
- **The data is demo data.** The demo password is public, so enter nothing personal. The setup (Vercel, Render and Neon, all on free plans) is in [docs/deployment.md](docs/deployment.md).

## Current status

Milestones 1 to 4 are submitted. Milestone 5, the final report and the working prototype, is due 20 Dec 2026. The prototype is complete and running at the addresses above; the final sprint is for end-to-end testing, the report, the slides and the demo video.

- **All 24 user stories are built** (US-01 to US-24). Every endpoint in [`backend/openapi.yaml`](backend/openapi.yaml) names the stories it implements.
- **Backend** ([backend](backend/README.md)): a Flask REST API with one module per component of the Milestone 2 design (C1 to C14).
  - **Accounts:** sign-up against IIC's roster, email verification, login, password reset and role checks.
  - **Matching:** problems, IIC's queue, mentor recommendations and assignment, and mentors accepting or declining.
  - **Mentorships:** the goal and next steps, sessions, progress feedback, and asking IIC to change or end a mentorship.
  - **IIC's tools:** the mentor pool and roster, the monitoring view, cases, settings and the audit log.
  - **Leadership:** programme insights.
- **Scheduled checks:** every hour, `flask run-checks` sends the reminders that are due and raises the escalation flags (*Inactive*, *First session overdue*, *Reassignment needed*).
- **Emails:** sign-up, password reset, mentor activation and reminders. The hosted demo sends them through Gmail from GitHub Actions.
- **AI features**, through a free OpenRouter model with rule-based answers when it can't reply. People always decide:
  - the problem coach;
  - mentor fit notes with the challenges the student is likely to meet;
  - suggested next steps;
  - a feedback summary;
  - a wellbeing check on student feedback.
- **Frontend** ([frontend](frontend/README.md)): a React app with the pages for all four roles: students, mentors, IIC coordinators and programme leadership. Every page calls the API.
- **Tests:** about 840 pytest tests, which CI runs on every pull request.

## Team

| Member | Roll number | GitHub | Roles |
|---|---|---|---|
| Abhijeet Kumar | 24f2007359 | [@AbhijeetKumar1505](https://github.com/AbhijeetKumar1505) | Backend Developer, Code Reviewer |
| Priyanshu Yadav | 23f1000018 | [@priyanshuyadav705](https://github.com/priyanshuyadav705) | Tester, Backend Developer |
| Saloni Puri | 23f3003439 | [@23f3003439](https://github.com/23f3003439) | Product Manager, Scrum Master |
| Shreya Pal | 21f1002298 | [@shreya-pal](https://github.com/shreya-pal) | Tester, Frontend Developer |
| Khushi Dhankhar | 23f3003132 | [@23f3003132](https://github.com/23f3003132) | Frontend Developer, Scrum Master |

## Milestones

| Milestone | Focus | Deadline | Status | Docs |
|---|---|---|---|---|
| 1 | Identify user requirements | 25 Oct 2026 | Submitted | [docs/milestone-1](docs/milestone-1/README.md) |
| 2 | Scheduling and design (submitted with `team-050-milestone-1-2.zip`) | 07 Nov 2026 | Submitted | [docs/milestone-2](docs/milestone-2/README.md) |
| 3 | Sprint 1: API endpoints, test cases, user testing | 25 Nov 2026 (extended from 22 Nov) | Submitted | [docs/milestone-3](docs/milestone-3/README.md) |
| 4 | Sprint 2: API endpoints, test cases, user testing | 08 Dec 2026 (extended from 06 Dec) | Submitted | [docs/milestone-4](docs/milestone-4/README.md) |
| 5 | Final report and working prototype (submitted with `team-050-milestone-3-5.zip`) | 20 Dec 2026 | In progress | [docs/milestone-5](docs/milestone-5/README.md) |

## Quick start

You need **Python 3.12 or later** and **Node.js 20.19 or later**, with npm. Nothing else: locally the database is a SQLite file, and emails are written to the log. The backend and frontend READMEs have the full details.

**Backend.** From `backend/`, create and activate a virtual environment, then install the packages, create the database and fill it with the demo data:

```bash
python -m venv .venv
source .venv/bin/activate        # on Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
flask db upgrade
flask seed-data
flask run
```

- The API runs at http://127.0.0.1:5000, and Swagger UI at http://127.0.0.1:5000/api/docs/swagger.
- `flask seed-data` fills the database with sample users, mentors, problems, mentorships and IIC's roster, and you can run it more than once. It creates the same demo accounts as the [live demo](#live-demo), with the password `Password123!`. For your own login, use `flask create-user EMAIL --role ROLE`.

**Frontend.** In a second terminal, from `frontend/`:

```bash
npm install
npm run dev
```

The app runs at http://localhost:5173. Every page calls the backend: Vite passes `/api` on to port 5000, so keep Flask running. The frontend README lists every page and how to reach it.

**Environment variables.** Local development needs none: every setting has a working default. To change one, copy `backend/.env.example` to `backend/.env` and edit it; the file explains each variable. The ones you are most likely to set:

| Variable | What it does |
|---|---|
| `DATABASE_URL` | The database. SQLite (`instance/mentoring.db`) unless set; the hosted demo uses PostgreSQL on Neon |
| `SECRET_KEY` | Signs login tokens and email links. Production refuses to start without its own value |
| `CORS_ORIGINS`, `FRONTEND_URL` | Where the web app runs, for cross-origin calls and for the links in emails |
| `MAIL_SUPPRESS_SEND`, `MAIL_SERVER` and the other `MAIL_` settings | Whether and how emails are sent. By default they are only written to the log |
| `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | The AI model. Without them every AI feature answers with its rules |

The web app needs `frontend/.env` only to call an API at another address: set `VITE_API_URL`, as the hosted demo does. The hosted values are in [docs/deployment.md](docs/deployment.md).

**Tests and checks.**

| Part | From | Commands |
|---|---|---|
| Backend | `backend/`, with the virtual environment active | `pytest` runs the test suite (`pytest --cov=app` adds coverage); `ruff check .` lints the code |
| Frontend | `frontend/` | `npm run lint` checks the code; `npm run build` builds the production version into `dist/` |

**Running in WSL (optional, on Windows).** WSL runs the project on Linux, as CI does, and adds [Mailpit](https://mailpit.axllent.org) to catch the emails the backend sends. From the repository folder inside WSL:

```bash
bash scripts/wsl/setup.sh    # once, and safe to repeat
bash scripts/wsl/start.sh    # starts the API, the web app and Mailpit, with a live log terminal for each
bash scripts/wsl/stop.sh     # stops all three and closes their log terminals
```

- **What the setup installs:** a Python 3.12 environment in `~/.venvs/se-sep2026-team-050`, the frontend packages for Linux, Mailpit, and a `backend/.env` that sends emails to Mailpit. It also upgrades and seeds the database. It needs no `sudo`.
- **Log terminals:** `start.sh` opens one Windows Terminal window with a tab per server, showing its log as it happens (three console windows without Windows Terminal). Closing a tab leaves its server running. Running `start.sh` again reopens only the logs you closed.
- **The servers keep running in the background** as systemd user services, and reload when you save a file, including from Windows. To check on them without the tabs, use `systemctl --user status se050-api se050-web mailpit`.
- **Scheduled checks:** `start.sh` also starts an hourly timer that runs `flask run-checks`, which sends the reminders that are due, such as the one 24 hours before a session, and raises the escalation flags. Its output: `journalctl --user -u se050-checks`.
- **Emails:** open http://localhost:8025 to read them and click their links, such as the sign-up verification link.
- **Running `flask` or `pytest` yourself:** first activate the environment with `source ~/.venvs/se-sep2026-team-050/bin/activate`.
- **If downloads time out,** WSL's DNS may be broken. Check with `getent hosts pypi.org`.

**Hosted demo.** The web app runs on Vercel, the API on Render and the database on Neon, all on free plans: see [Live demo](#live-demo) for the addresses and logins. [docs/deployment.md](docs/deployment.md) explains how they are set up and connected.

## Repository layout

| Folder | What it holds |
|---|---|
| [backend](backend/README.md) | Flask REST API, one module per component, with its tests and the OpenAPI document (`openapi.yaml`). Its README explains how to set it up, run it and test it, and how to add an endpoint |
| [frontend](frontend/README.md) | React web client. Its README explains how to install and run it, and lists every page |
| [docs](docs) | Report sources (Markdown) and the built PDFs for each milestone, the [deployment guide](docs/deployment.md) and the [topic-tag list](docs/topic-tags/01-topic-tags.md). Rebuild a PDF from `docs/` with `npm install`, then `npm run pdf` (Milestone 1), `npm run pdf:m2`, `npm run pdf:m3` or `npm run pdf:m4` |
| [.github/workflows](.github/workflows) | GitHub Actions: CI on every pull request ([`ci.yml`](.github/workflows/ci.yml), see below), the hosted demo's hourly checks ([`scheduled-checks.yml`](.github/workflows/scheduled-checks.yml)) and its emails ([`send-emails.yml`](.github/workflows/send-emails.yml)) |
| [render.yaml](render.yaml) | The API's setup on Render. The web app's is [`frontend/vercel.json`](frontend/vercel.json) |
| [scripts/wsl](scripts/wsl) | Setting up and running the project in WSL (see Quick start) |

## Tech stack

- **Backend:** Python 3.12, Flask 3.1, flask-smorest (OpenAPI and Swagger UI), SQLAlchemy 2 with Flask-Migrate, Flask-JWT-Extended, Flask-Mail, pytest and Ruff. Development uses SQLite; the hosted demo uses PostgreSQL.
- **Frontend:** React 19, Vite 8, React Router 7, React Bootstrap 2, React Hook Form and Recharts, with ESLint and Prettier.
- **AI:** OpenRouter's chat completions API with a free model, called only by the backend. Every feature has a rule-based answer for when the model can't reply.
- **Hosting:** Vercel (web app), Render (API, Singapore), Neon (PostgreSQL, Singapore), and GitHub Actions for the hourly checks and the emails, which go out through Gmail. All are free plans.

The reasons for each choice are in [docs/milestone-2/tech-stack.md](docs/milestone-2/tech-stack.md).

## Project tracking

Backlog, sprints and tasks are tracked on the team's [GitHub project board](https://github.com/users/AbhijeetKumar1505/projects/2), "Team 050 · Student Mentoring Platform".

- **Items:** every open item is an issue titled with its SCRUM key, such as `SCRUM-88 · README with full setup and run instructions`, and assigned to its owner. A user story's backend, frontend and test tasks are its sub-issues.
- **Fields:** Status, Sprint (one per milestone; the final sprint, M5 · Final, runs from 7 to 20 Dec), Work type, Epic and Points.
- **Views:** Current sprint (a board), My open items, Backlog and All items.
- **Status:** items move from **To Do** to **In Progress** to **In Review** (pull request open) to **Done**. A pull request that says `Closes #<issue>` moves its item to Done when it is merged.
- **New work** gets an issue with the next free SCRUM key.
- **History:** we used Jira until our subscription ended and the project was suspended on 1 Dec 2026. The board then lived briefly in GitHub Discussions, and moved to this GitHub project on 3 Dec. Everything from Jira, SCRUM-1 to SCRUM-186 with descriptions, acceptance criteria and comments, is archived in [Discussions](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/discussions) #69 to #79, one post per epic.

## Working on the code

- **Branches.** Each member works on their own branch (`abhijeet`, `priyanshu`, `shreya`, `khushi`) or on a feature branch named after its SCRUM keys, such as `feature/scrum-70-74-models-and-ci`. Update your branch from `main` before starting new work: `git pull origin main`.
- **Pull requests.** `main` is protected, so every change goes in through a pull request. A pull request can be merged only after:
  - the **Backend Tests & Linting** check passes;
  - it has one approving review.

  Abhijeet reviews and merges. Automated reviewers (Copilot and CodeRabbit) are set up but have not reviewed any pull request: CodeRabbit skips repositories with fewer than 10 stars. Put the SCRUM keys (for example `SCRUM-97`) in the pull request's title or description.
- **Continuous integration.** [`ci.yml`](.github/workflows/ci.yml) runs on every push to `main` and on every pull request into `main`:
  - It runs Ruff and the pytest suite with coverage.
  - The pytest output and the coverage report are saved as artifacts, for the sprint submissions.
- **Checks to run before opening a pull request.** CI tests only the backend. Vercel builds a preview of the web app for each pull request, but run the frontend checks yourself.

  | Part | Commands |
  |---|---|
  | Backend (from `backend/`) | `ruff check .`, `ruff format --check .` and `pytest`. If you changed an endpoint, also run `flask openapi write --format=yaml openapi.yaml` and commit the result |
  | Frontend (from `frontend/`) | `npm run lint` and `npm run build`, then click through the pages you changed |
