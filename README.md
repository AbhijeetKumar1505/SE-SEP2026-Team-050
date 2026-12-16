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

The drop-down in the header switches between the four roles. The [frontend README](frontend/README.md) explains how to reach every page.

- **The first sign-in can take about a minute.** The API runs on a free plan that sleeps after 15 minutes without requests, and the first request waits while it wakes. After that, pages load in about a second. Before a demo, open the web app a minute or two early.
- **Emails are real.** Sign-up verification, password resets and mentor activation links are sent through Gmail and arrive within a few minutes. The demo accounts' addresses are made up, so they never receive email: their notices appear under the bell instead.
- **The data is demo data.** The demo password is public, so enter nothing personal. The setup (Vercel, Render and Neon, all on free plans) is in [docs/deployment.md](docs/deployment.md).

## Current status

Milestones 1 to 3 are submitted. Milestone 4 (Sprint 2) is in progress, due 6 Dec 2026.

- **Backend** ([backend](backend/README.md)):
  - one module per component of the Milestone 2 design (C1 to C14), with models and migrations for the ER design;
  - login, logout and role checks; the audit log; notifications as dashboard notices and emails;
  - the Sprint 1 endpoints: student sign-up and email verification against the IIC roster, problems and the IIC queue, mentor recommendations and assignment, mentor activation, accepting or declining a mentorship, capacity requests, the mentorship tracker, and sessions;
  - scheduled checks: `flask run-checks` runs every hour and sends the reminders that are due, such as the one 24 hours before a session;
  - the Sprint 2 escalation rules in those checks: reminders for unanswered assignments and missing first sessions, the *First session overdue*, *Inactive* and *Reassignment needed* flags, and handing a stalled problem back to IIC to reassign (US-21);
  - IIC's monitoring view, `GET /api/monitoring`: every active mentorship with its sessions, latest progress and flags, the open cases, the timing windows and the last run of the checks (US-17);
  - `flask seed-data` for sample data, the OpenAPI document with Swagger UI, and a pytest suite that CI runs on every pull request.

  Still to come in Sprint 2: changing or ending a mentorship and the cases about it, settings, insights and the AI features.
- **Frontend** ([frontend](frontend/README.md)): a React app with the pages for all four roles. The student, mentor and IIC pages of Sprint 1 call the API, including sign-up, email verification and password reset. The Sprint 2 pages (monitoring, cases, settings, insights and the AI features) still use an in-memory mock. The monitoring page moves to its new endpoint next (SCRUM-143), and the others as their endpoints are built.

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
| 4 | Sprint 2: API endpoints, test cases, user testing | 06 Dec 2026 | In progress | |
| 5 | Final report and working prototype (submitted with `team-050-milestone-3-5.zip`) | 20 Dec 2026 | Not started | |

## Quick start

You need **Python 3.12 or later** and **Node.js 20.19 or later**. The backend and frontend READMEs have the full details.

**Backend.** From `backend/`, create and activate a virtual environment, then:

```bash
pip install -r requirements-dev.txt
flask db upgrade
flask seed-data
flask run
```

- The API runs at http://127.0.0.1:5000, and Swagger UI at http://127.0.0.1:5000/api/docs/swagger.
- `flask seed-data` fills the database with sample users, mentors, problems and mentorships, and you can run it more than once. The accounts it creates are listed in `app/seed.py`. For your own login, use `flask create-user EMAIL --role ROLE`.

**Frontend.** From `frontend/`:

```bash
npm install
npm run dev
```

The app runs at http://localhost:5173. Most pages call the backend (Vite proxies `/api` to port 5000, so keep Flask running); the frontend README lists the ones that still use the mock. Its README lists the demo accounts and how to reach every page.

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
| [backend](backend/README.md) | Flask REST API, one module per component. Its README explains how to set it up, run it and test it, and how to add an endpoint |
| [frontend](frontend/README.md) | React web client. Its README explains how to install and run it, and lists every page |
| [docs](docs) | Report sources (Markdown) and the built PDFs for each milestone, plus the [topic-tag list](docs/topic-tags/01-topic-tags.md). Rebuild a PDF from `docs/` with `npm install`, then `npm run pdf` (Milestone 1), `npm run pdf:m2` (Milestone 2) or `npm run pdf:m3` (Milestone 3) |
| [.github/workflows](.github/workflows/ci.yml) | Continuous integration (see below) |

## Tech stack

- **Backend:** Python 3.12, Flask 3.1, flask-smorest (OpenAPI and Swagger UI), SQLAlchemy 2 with Flask-Migrate, Flask-JWT-Extended, pytest and Ruff. Development uses SQLite. The reasons for each choice are in [docs/milestone-2/tech-stack.md](docs/milestone-2/tech-stack.md).
- **Frontend:** React 19, Vite 8, React Router 7, React Bootstrap 2, React Hook Form and Recharts, with ESLint and Prettier.

## Project tracking

Backlog, sprints and tasks are tracked in GitHub Discussions, on the pinned [project board](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/discussions/68). We used Jira until our subscription ended and the project was suspended on 1 Dec 2026; everything in it, SCRUM-1 to SCRUM-186 with descriptions, acceptance criteria and comments, is archived in Discussions #69 to #79, one post per epic.

- There is one sprint per milestone (M1–M5).
- Each user story has backend, frontend and test sub-tasks. Each Sprint 2 story has its own discussion, where its sub-tasks, owners and progress are kept.
- Items move from **To Do** to **In Progress** to **In Review** (pull request open) to **Done** (merged into `main`). To move one, say so in a comment on its discussion; the board is updated from there.
- Items keep their SCRUM keys. New work gets the next key, from SCRUM-188 on, by asking on the board.

## Working on the code

- **Branches.** Each member works on their own branch (`abhijeet`, `priyanshu`, `shreya`, `khushi`) or on a feature branch named after its SCRUM keys, such as `feature/scrum-70-74-models-and-ci`. Update your branch from `main` before starting new work: `git pull origin main`.
- **Pull requests.** `main` is protected, so every change goes in through a pull request. A pull request can be merged only after:
  - the **Backend Tests & Linting** check passes;
  - it has one approving review.

  Abhijeet reviews and merges. Copilot also reviews each pull request automatically. Put the SCRUM keys (for example `SCRUM-97`) in the pull request's title or description.
- **Continuous integration.** [`ci.yml`](.github/workflows/ci.yml) runs on every push to `main` and on every pull request into `main`:
  - It runs Ruff and the pytest suite with coverage.
  - The pytest output and the coverage report are saved as artifacts, for the sprint submissions.
- **Checks to run before opening a pull request.** CI checks only the backend, so run the frontend checks yourself.

  | Part | Commands |
  |---|---|
  | Backend (from `backend/`) | `ruff check .`, `ruff format --check .` and `pytest`. If you changed an endpoint, also run `flask openapi write --format=yaml openapi.yaml` and commit the result |
  | Frontend (from `frontend/`) | `npm run lint` and `npm run build`, then click through the pages you changed |
