# Sprint 2 feedback session: guide and record sheets (SCRUM-84)

> The Milestone 4 feedback is now recorded in [02-interview-report.md](02-interview-report.md) and [02-user-feedback.md](02-user-feedback.md). This guide stays as the script for further sessions.

This guide is for running the Milestone 4 user feedback session. It is not part of the PDF: the PDF is built from the numbered files only. After the session, write what each person actually said in `02-interview-report.md` and `02-user-feedback.md`, using the Milestone 3 reports ([interview report](../milestone-3/02-interview-report.md), [feedback report](../milestone-3/02-user-feedback.md)) as the template. Then add the backlog changes to the [final-sprint plan](03-final-sprint-plan.md).

**Write down only what participants say.** Leave a row out rather than guess. If someone cannot be reached, say so in the report, as Milestone 3 did for S02.

## Who to see

From the Sprint 1 feedback (Milestone 3, decision on S02, and SCRUM-84):

| Interview | Participant | Why |
|---|---|---|
| I-1 | A TA, acting as IIC | IIC's pages are most of Sprint 2: monitoring, cases, settings, insights and the feedback review |
| I-2 | S01 (student) | To check the Sprint 2 features against their expectations F-04 to F-06 of 22 Nov |
| I-3 | S02 (student) | Not interviewed in Sprint 1; a second student's view |
| I-4 | M01 (mentor) | To check the Sprint 2 features against their expectations F-10 to F-12 of 23 Nov |

## Before the session

1. Start the platform: `bash scripts/wsl/start.sh`. The API is at http://localhost:5000, the web app at http://localhost:5173, and Mailpit (the emails) at http://localhost:8025.
2. Bring the database up to date: `flask db upgrade` in `backend/`. Three migrations were added in Sprint 2's last week: the wellbeing flag details (`c4e457a351e5`), dropping the feedback rating (`ebdd4dffd264`) and the mentor's availability note (`629e40344136`). Without them the monitoring page fails.
3. `flask seed-data` adds the sample accounts and mentorships if they are missing. Their password is `DEFAULT_PASSWORD` in `backend/app/seed.py`.
4. The AI features use the free OpenRouter model when `OPENROUTER_API_KEY` is set in `backend/.env`. Without it they fall back to the rule-based answers, which is also worth showing.

## What to show each person

Each step names the user story and the Milestone 3 expectation (F-xx) it answers.

**Student (S01, S02)**

| Step | Feature | Story | Expectation |
|---|---|---|---|
| 1 | Submit a problem with the problem coach's suggested tags and hints, and choose guidance preferences | US-22, US-20 | F-05 |
| 2 | Once a mentor is assigned: set the goal, add next steps, mark one done | US-06 | F-04 |
| 3 | Schedule a session (date, time, channel, link); show the reminder email in Mailpit; log a held session; confirm the mentor's log | US-11 | F-04 |
| 4 | Give progress feedback: a status and a comment, seen only by IIC | US-08 | F-06 |
| 5 | Ask IIC to change or end the mentorship, or raise a concern | US-07 | F-06 |

**Mentor (M01)**

| Step | Feature | Story | Expectation |
|---|---|---|---|
| 1 | See the student's goal and next steps | US-06 | F-11 |
| 2 | Log a short session (5 minutes counts) without recording what was said; the student confirms it | US-11 | F-10 |
| 3 | Give progress feedback at the two-week checkpoint; the reminder | US-12 | F-11 |
| 4 | End the mentorship with a reason; what the student and IIC are told | US-13 | F-12 |

**TA as IIC**

| Step | Feature | Story |
|---|---|---|
| 1 | Monitoring: flags (first session overdue, inactive, feedback overdue, wellbeing), filters, the daily check | US-17, US-21 |
| 2 | A mentorship's feedback review: both sides' feedback, session dates only, the AI summary, the wellbeing flag and answering it | US-24 |
| 3 | A case: record the other side, decide (no change, reassign, end, remove mentor) | US-18 |
| 4 | Assignment: guidance preferences beside each mentor's style; the AI fit notes | US-20, US-23 |
| 5 | Settings: timing windows, default capacity, email domains, topic tags | US-21, US-01 |
| 6 | Leadership: programme insights and the CSV export | US-19 |

## Questions to ask

- Did it do what you expected on 22 or 23 Nov? What is missing, or different?
- What was confusing, or took more steps than it should?
- Would you use it as it is for a real mentorship? If not, what stops you?
- (TA) Is the process and documentation where you expected it to be for Milestone 4?

## Record sheet (one per interview)

Copy into `02-interview-report.md` and fill in during or straight after the interview.

```markdown
### I-n: <participant> (<role>), <date>

**What they saw:** <steps shown>

**What they said**

| Feature | What they said | Type (Positive, Expectation, Problem, Process) |
|---|---|---|
|  |  |  |
```

Then, in `02-user-feedback.md`, give each point an ID continuing from Milestone 3 (F-18 onwards), a decision (keep, fix in M5, out of scope and why), and where it goes (a SCRUM key on the [project board](https://github.com/users/AbhijeetKumar1505/projects/2)).
