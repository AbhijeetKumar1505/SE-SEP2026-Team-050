# IITM BS Mentoring: frontend

Team 050, IITM BS Software Engineering project (September 2026 term), problem statement Option 2: **Student Mentoring and Career Support Platform**.

This folder is the web client: a React single-page app with the pages for all four roles: students, mentors, IIC coordinators and programme leadership. Every page gets its data from the Flask REST API through `src/api/`. The live version runs at https://se-sep-2026-team-050.vercel.app (see the [root README](../README.md#live-demo)).

`src/api/client.js` holds the shared API code: the base URL, the login token in `localStorage`, and error handling. In development Vite proxies `/api` to `http://127.0.0.1:5000`, so start the backend too (see [backend/README.md](../backend/README.md)). To call a different origin, copy `.env.example` to `.env` and set `VITE_API_URL`.

## Requirements

- **Node.js 20.19 or later** (or 22.12 or later). Vite 8 needs one of these. Check with `node -v`.
- **npm** (installed with Node.js).
- A modern browser (Chrome, Edge, Firefox or Safari).

## Install and run

From the folder that contains this README:

```bash
npm install
npm run dev
```

Then open **http://localhost:5173** in your browser. The app opens on the welcome page.

These steps are the same on Windows, macOS and Linux. `npm install` downloads the packages into `node_modules/` and only needs to be run once.

### Other commands

| Command | What it does |
|---|---|
| `npm run dev` | Starts the development server with hot reload on port 5173 |
| `npm run build` | Builds an optimised version into `dist/` |
| `npm run preview` | Serves the `dist/` build at http://localhost:4173 (run `npm run build` first) |
| `npm run lint` | Checks the code with ESLint |

## How to explore the prototype

Login calls the backend. Run `flask db upgrade` and `flask seed-data` in `backend/` first, then log in with a demo account below or use the shortcuts on the login page. The token is kept in `localStorage`, so a refresh keeps you signed in until you log out or the token expires.

- **Change role** by logging out (the menu under your name) and logging in with another demo account. The login page has a shortcut for each role.
- **Try the sign-up flow** at http://localhost:5173: *Get Started* → sign-up → *Check your inbox*. Use a roll number on IIC's roster that has no account yet; `flask seed-data` adds three, such as `23F1002346` with `23f1002346@ds.study.iitm.ac.in`. The verification email arrives in Mailpit at http://localhost:8025 (or the Flask log). Its link signs in the new student, who then completes their profile and submits a problem.
- **Mentor activation:** as IIC, open **Mentor pool** and verify a mentor who is *Pending verification*. The confirmation has an **open the link** shortcut to the page the mentor would open from their email. http://localhost:5173/activate/expired shows an expired link.

## Demo accounts

These are the accounts `flask seed-data` creates in the backend. All use the password `Password123!` (or use the shortcuts on the login page):

| Role | Email |
|---|---|
| Student | rahul.student@ds.study.iitm.ac.in |
| Mentor | arun.mentor@ds.study.iitm.ac.in |
| IIC | deepa.iic@ds.study.iitm.ac.in |
| Leadership | leadership@ds.study.iitm.ac.in |

Sign-up creates a real account in the backend. *Forgot password?* emails a reset link that works once, for one hour; in development it arrives in Mailpit (http://localhost:8025).

### Pages

| Role | Address | Page | User stories |
|---|---|---|---|
| Public | `/` | Welcome | US-01 |
| Public | `/login` | Log in (A1) | US-01 |
| Public | `/signup` | Student sign-up (A2) | US-01 |
| Public | `/verify-email`, `/verify-email/:token` | Verify your email (A3) | US-01 |
| Public | `/forgot-password`, `/reset-password/:token` | Password reset | US-01 |
| Public | `/activate/:token` | Mentor account activation (A4) | US-14 |
| Student | `/student/profile` | Profile; a new student completes it first (S1) | US-02 |
| Student | `/student/problem/new` | Submit your problem, with the AI problem coach (S2) | US-03, US-20 |
| Student | `/student` | My mentoring problem, its status and the assigned mentor (S3, S4) | US-03, US-05 |
| Student | `/student/mentorship` | Mentorship workspace, feedback, change or end request (S5–S7) | US-06, US-07, US-08, US-11 |
| Mentor | `/mentor` | Dashboard: assignments to accept or decline, active mentorships (M1, M2) | US-09, US-10 |
| Mentor | `/mentor/availability` | Availability and contact (M3) | US-10 |
| Mentor | `/mentor/mentorships/1` | Mentorship workspace: log a session, progress feedback, end (M4–M6) | US-06, US-11, US-12, US-13 |
| IIC | `/iic` | Problem queue (I1) | US-16, US-21 |
| IIC | `/iic/problems/3` | Review and assign, with AI mentor fit notes (I2) | US-04, US-16, US-20 |
| IIC | `/iic/mentors` | Mentor pool: add, import, verify (I3) | US-14 |
| IIC | `/iic/students` | Registered students (I4) | US-15 |
| IIC | `/iic/monitoring` | Monitoring (I5) | US-17, US-21 |
| IIC | `/iic/mentorships/1` | Mentorship feedback review with the AI summary and wellbeing flag (I8) | US-08, US-17 |
| IIC | `/iic/cases/:id` | Case: change, end or misconduct (I6) | US-07, US-18 |
| IIC | `/iic/settings` | Settings, topic tags and audit log (I7) | US-01, US-03, US-21 |
| Leadership | `/leadership` | Programme insights (L1) | US-19 |

Addresses with a number are records from `flask seed-data`. Problem 3 is Karthik Nair's, waiting for a mentor, and mentorship 1 pairs Rahul Sundaram with Arun Kumar. The demo data has no case: one appears when a student or mentor asks IIC to change or end a mentorship. Every record can also be reached by clicking through the lists.

### AI features

The AI calls are in `src/api/ai.js`. The API asks the model, and answers with its rules when the model can't; the problem coach also has a rule-based copy in the browser (`src/api/problemCoach.js`) for when the API can't be reached. In every feature, the user decides what to do with the suggestion.

- **Problem coach** (Student → **Submit a new problem**): write a description of at least 30 characters and press **Check my problem**. It suggests topic tags from IIC's list, which you can add with one click, and points out missing detail. The demo student already has an open problem, so withdraw it on **My problem** first.
- **Mentor fit notes** (IIC → **Problem queue** → **Open**): press **Explain fit with AI** to see the challenges the student is likely to meet, and, for each recommended mentor, why they fit and which of those challenges they cover. The ranking itself never changes.
- **Suggested next steps** (Student → **Mentorship**, or the mentor's mentorship page): press **Suggest next steps** on the next steps card. Each suggestion has an **Add** button; nothing is saved until someone adds one.
- **Feedback review** (IIC → **Monitoring** → **Open** on Rahul Sundaram's row, or the bell): read both sides' feedback, press **Summarise with AI**, and act on the wellbeing flag with **I'll follow up** or **Not a concern**. New student feedback is checked when it is sent, so a worrying comment raises a new flag for IIC.

## Project structure

```text
frontend/
├── index.html            Page shell that loads src/main.jsx
├── package.json          Scripts and dependencies
├── vite.config.js        Vite configuration
├── eslint.config.js      Lint rules
├── .prettierrc           Code formatting rules
├── public/               Static files (favicon)
└── src/
    ├── main.jsx          Entry point: router, sign-in context, global styles
    ├── App.jsx           Top-level routes
    ├── theme.css         Design tokens, applied as Bootstrap overrides
    ├── api/              All calls to the backend (ai.js holds the AI features)
    ├── routes/           Routes for each role (account, student, mentor, IIC, leadership)
    ├── pages/            One component per screen; auth/, student/, mentor/, iic/ and leadership/ hold those roles' pages
    ├── components/       Shared layout and UI pieces (layouts, tables, modals, badges)
    ├── context/          Signed-in user (sample users until the API exists)
    ├── constants/        Labels, statuses, navigation links and the topic-tag list
    ├── hooks/            Shared hooks
    └── utils/            Date formatting, CSV and download helpers
```

## Tech stack

React 19, Vite 8, React Router 7, React Bootstrap 2 (Bootstrap 5 and Bootstrap Icons), React Hook Form and Recharts. ESLint 9 and Prettier keep the code consistent. The fonts, Lexend and Atkinson Hyperlegible Next, are bundled from npm.

## Design

[DESIGN.md](DESIGN.md) describes the design system:
- the colours, type and shapes, as tokens in `src/styles/`;
- the interactions, such as the gliding navigation pill, buttons that turn into progress bars, and skeletons while pages load;
- the usability rules every page follows.

## Troubleshooting

- **`npm install` fails or Vite will not start:** check `node -v`. Versions older than 20.19 are not supported.
- **Port 5173 is already in use:** Vite picks the next free port and prints it in the terminal. Open that address instead.
- **A page sends you to a different dashboard:** the page belongs to another role. Log out and log in with that role's account first.
- **You land on the login page after typing an address:** your login has expired (after 8 hours), you logged out, or IIC has removed you (then logging in again says why). Log in again: a refresh keeps you logged in.
