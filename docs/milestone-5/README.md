# Milestone 5: Final Report and Working Prototype

Due **Sunday 20 December 2026**. The final sprint ran from 7 to 20 December; code was frozen on 18 December at 18:00 IST. The last feature was merged on 16 December; two small fixes followed on 20 December (issue #183 and the header's role drop-down, pull request #185). The plan written on 15 December is kept in [plan-2026-12-15.md](plan-2026-12-15.md); where it and the report differ, the report is right (for example, SCRUM-189 and SCRUM-190 were built, not moved to future work).

## Documents

The report PDF is built from the numbered files with `npm run pdf:m5` in `docs/`, into `build/team-050-milestone-5.pdf`.

| File | Chapter | Board item |
|---|---|---|
| [01-title.md](01-title.md) | Title, team and roles, links, demo logins, milestones, contents | SCRUM-89 |
| [02-users-and-stories.md](02-users-and-stories.md) | Users, research, all 24 user stories and how US-22 to US-24 were added | SCRUM-89 |
| [03-design.md](03-design.md) | Components, class and ER diagrams, what changed between the design and the final system | SCRUM-89 |
| [04-sprint-1.md](04-sprint-1.md) | Sprint 1 (Milestone 3): stories, API, test cases, pytest, feedback | SCRUM-89 |
| [05-sprint-2.md](05-sprint-2.md) | Sprint 2 (Milestone 4), including the AI features | SCRUM-89 |
| [06-final-sprint.md](06-final-sprint.md) | The final sprint: known issues, end-to-end testing, hosting, email, the new look | SCRUM-86, SCRUM-89 |
| [07-implementation.md](07-implementation.md) | Architecture, every tool and technology with why it was chosen, instructions to run | SCRUM-89 |
| [08-code-review-and-tracking.md](08-code-review-and-tracking.md) | Code review, issue reporting and tracking, with screenshots | SCRUM-89 |
| [09-testing.md](09-testing.md) | The final test run: 847 tests, 99% coverage. Full output in [build/pytest-output.txt](build/pytest-output.txt) | SCRUM-89 |
| [10-future-work.md](10-future-work.md) | Limitations and future work | SCRUM-89 |
| [zip/](zip/) | user-identification.txt and user-stories.txt (now with US-22 to US-24) for team-050-milestone-3-5.zip | SCRUM-92 |
| [images/](images/) | Screenshots of the hosted app and of GitHub, taken on 19 Dec 2026 | |

**Slides (SCRUM-90).** There are two Canva decks:

| Deck | For | File |
|---|---|---|
| "Student Mentoring and Career Support Platform: final submission", 19 slides | The portal. It must stand on its own, so it covers the project, users and stories, design, architecture, tools, the key features of each role with screenshots, process, testing, outcomes, limitations and how to run it | team-050-slides.pdf and .pptx |
| "IITM BS Mentoring: Team 050 Project Showcase", 5 slides | The presentation round: intent and SMART objective, problem and users, solution, approach, results, with about 2 minutes of speaker notes before the live demo | team-050-presentation-round.pdf and .pptx (to revisit before the showcase) |

## Building the submission (SCRUM-92)

```bash
cd docs && npm run pdf:m5            # the report
cd .. && python submission/build_m5.py
```

`submission/` is gitignored and exists only on Abhijeet's machine. `build_m5.py` writes `submission/milestone-5/`: code.zip (the files git tracks, in one folder, no secrets), team-050-milestone-3-5/ and its ZIP (exactly the three files the guide asks for), the report PDF and the pytest output, and checks every file against the portal's 5 MiB limit. Rebuild it after any merge to main, so code.zip matches main.

## Submission checklist (SCRUM-93)

| Deliverable | File | Done |
|---|---|---|
| Working prototype | https://se-sep-2026-team-050.vercel.app (in the README and the report) | [x] |
| Final report | team-050-milestone-5.pdf | [x] |
| Presentation slides | team-050-slides.pdf | [x] |
| Demo video | MP4, recorded on the hosted app | [ ] |
| Code | code.zip | [x] |
| README | In code.zip and the repository | [x] |
| Combined ZIP | team-050-milestone-3-5.zip sent to the [validity form](https://forms.gle/CPfpFdhYqgx1Zmzi9); PASS email received; uploaded to the submission drive | [ ] |
| Portal | Everything uploaded, then **Submit** pressed. An upload alone is not a submission | [ ] |

## Demo video outline (SCRUM-91)

Open the web app a minute before recording: the free API sleeps after 15 idle minutes. Use the demo accounts (password Password123!). Keep each role to its main journey, about 7 to 8 minutes in all:

1. **Homepage**, then log in as the **student**: the dashboard, submitting a problem with **Check my problem** (AI problem coach, US-22), and the mentorship page with the goal, next steps and **Suggest next steps** (US-06), sessions and feedback.
2. **IIC**: the problem queue, a problem's recommended mentors with **Explain fit with AI** (US-04, US-23), assigning a mentor (US-16); then Monitoring, a mentorship's feedback review with **Summarise with AI** and the wellbeing flag (US-17, US-24), and the registered students and mentor pool (US-14, US-15).
3. **Mentor**: accepting an assignment with its context (US-09), availability (US-10), logging a held session (US-11) and progress feedback (US-12).
4. **Leadership**: the insights report and the CSV export (US-19).

Say once that the AI only advises and falls back to rules, and that no conversation content is ever stored.
