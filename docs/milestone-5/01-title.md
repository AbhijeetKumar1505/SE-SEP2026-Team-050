<div class="title-page">

# Student Mentoring and Career Support Platform

## Milestone 5: Final Report

**Course:** IITM BS Software Engineering, September 2026 term\
**Team:** 050\
**Problem statement:** Option 2, Student Mentoring and Career Support Platform\
**Client:** IIC, IITM BS programme administration\
**Deadline:** 20 December 2026

| Team member | Roll number | Project roles | Main responsibilities across the project |
|---|---|---|---|
| Abhijeet Kumar | 24f2007359 | Backend Developer, Code Reviewer | Tech stack; accounts and AI modules; reviews and merges every pull request; CI; hosting and email (Milestone 5) |
| Priyanshu Yadav | 23f1000018 | Tester, Backend Developer | Class diagram and database design; the first models, seed data and CI tests; Sprint 2 backend stories and tests; fixes for the known issues (Milestone 5) |
| Saloni Puri | 23f3003439 | Product Manager, Scrum Master | Sprint schedule, scrum meetings and minutes, the Jira board; the Milestone 3 test-case document and feedback kit; report compilation |
| Shreya Pal | 21f1002298 | Tester, Frontend Developer | Student and mentorship pages; the frontend restructure; end-to-end testing (Milestone 5) |
| Khushi Dhankhar | 23f3003132 | Frontend Developer, Scrum Master | Frontend set-up and navigation; mentor, IIC and insights pages; connecting sign-up, the AI fit notes and the feedback review to the API |

</div>

<div class="page-break"></div>

## Links

| What | Where |
|---|---|
| Live web app | https://se-sep-2026-team-050.vercel.app |
| Live API, with Swagger UI | https://se050-mentoring-api.onrender.com (Swagger UI at /api/docs/swagger) |
| Source code | https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050 |
| Project board (GitHub Projects, public) | https://github.com/users/AbhijeetKumar1505/projects/2 |
| Jira archive (Milestones 1 to 4) | GitHub Discussions #69 to #79 in the repository |
| API document | backend/openapi.yaml in the repository, and api-doc.yaml in team-050-milestone-3-5.zip |

**Demo logins.** All four use the password Password123!, which is public, so the hosted app holds demo data only.

| Role | Email |
|---|---|
| Student | rahul.student@ds.study.iitm.ac.in |
| Mentor | arun.mentor@ds.study.iitm.ac.in |
| IIC coordinator | deepa.iic@ds.study.iitm.ac.in |
| Leadership | leadership@ds.study.iitm.ac.in |

The API runs on a free plan that sleeps after 15 minutes without requests. The first request after that takes up to a minute while it wakes; after that, pages load in a few seconds. Open the web app a minute before a demo.

## Milestones

| Milestone | Focus | Deadline | Status |
|---|---|---|---|
| 1 | Identify user requirements: users, research, SMART user stories | 25 Oct 2026 | Submitted |
| 2 | Scheduling and design: components, class and ER diagrams, wireframes, schedule | 07 Nov 2026 | Submitted |
| 3 | Sprint 1: API, test cases, pytest, user feedback | 25 Nov 2026 (extended from 22 Nov) | Submitted |
| 4 | Sprint 2: API, test cases, pytest, user feedback | 08 Dec 2026 (extended from 06 Dec) | Submitted |
| 5 | Final report, working prototype, presentation and demo video | 20 Dec 2026 | This report |

## Contents

1. Title, links and milestones (this chapter)
2. Users and user stories: who the platform is for, the research behind it, and all 24 user stories
3. Design: components, class diagram, database design, and what changed between the design and the final system
4. Sprint 1 (Milestone 3)
5. Sprint 2 (Milestone 4)
6. The final sprint (Milestone 5): end-to-end testing, fixes, hosting, email and the new look
7. Implementation: architecture, tools and technologies, and instructions to run the application
8. Code review, issue reporting and tracking, with screenshots
9. Testing: the final test results and coverage
10. Limitations and future work

**How this report relates to the earlier ones.** Each chapter condenses the documents already submitted for its milestone and says where something changed later. The full earlier documents are in the repository under docs/milestone-1 to docs/milestone-4. The slides, the demo video, the code ZIP and team-050-milestone-3-5.zip are submitted separately on the portal.

<div class="page-break"></div>
