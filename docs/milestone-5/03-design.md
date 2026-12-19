## 3. Design

Milestone 2, Scheduling and Design, was due on 7 Nov 2026. It turned the 21 user stories of Milestone 1 into a design for two development sprints. It produced 14 components (C1 to C14) traced to the stories, a UML class diagram, an ER diagram of 22 tables, a sprint schedule with a Gantt chart, and React pages built from Figma wireframes, with sample data and no backend. The tech stack was a React web client and one Flask REST API, using SQLite for development and tests and PostgreSQL for the hosted demo. Before submitting, the team checked both diagrams against the component design and listed where they disagreed. That list guided the data models in Sprint 1.

This chapter summarises that design, then says where the built system differs from it and why. Sections 3.1 to 3.3 cover the components, the class diagram and the database. Section 3.4 lists the changes, and Sections 3.5 and 3.6 cover the pages and the schedule.

### 3.1 Components

The web client is a React single-page app with pages for the four roles: student, mentor, IIC coordinator and programme leadership. The API is one Flask application with one module per component. The final code follows the five design rules from Milestone 2, with one limit on the first:

1. One application, split into modules, with each table defined in one module. The design also asked modules to change each other's data only by calling each other's functions, and the final code does not always do this (see below).
2. The API enforces every rule, so pytest can test it. The web client only shows data and collects input.
3. No table has a field for what was said in a mentoring conversation.
4. Recommendations follow a fixed ranking rule, and the timed checks take the current time as an input, so results are predictable.
5. IIC can change topic tags, approved email domains and timing windows without a code change.

| # | Component | What it does | User stories | Module |
|---|---|---|---|---|
| C1 | Identity and access | Sign-up checked against IIC's roster, email verification, mentor activation, login and role checks | US-01, US-14 | auth |
| C2 | Students and roster | IIC's roster of registered students, with CSV import, and each student's profile | US-02, US-15 | students |
| C3 | Mentor pool | Verified mentors, their expertise, availability and capacity | US-10, US-14, US-18 | mentors |
| C4 | Settings and tags | Topic tags, approved email domains, timing windows and the default capacity | US-01, US-03, US-21 | settings |
| C5 | Problem intake | Students' problems, their status and IIC's queue | US-03, US-05, US-16, US-20 | problems |
| C6 | Recommendations | Up to four eligible mentors, ranked by shared topic tags, then fewest active mentees, then mentor ID | US-04 | matching |
| C7 | Mentorships | Assignment, accept or decline, goal, next steps and ending | US-05, US-06, US-09, US-13, US-16 | mentorships |
| C8 | Cases | Change, end and misconduct cases, decided by IIC with a reason | US-07, US-18 | cases |
| C9 | Sessions | Planned and held sessions, with no record of what was said | US-11 | sessions |
| C10 | Progress feedback | A progress status and comment from each side, seen only by IIC | US-08, US-12 | feedback |
| C11 | Monitoring and alerts | IIC's monitoring view, and the timed reminders and escalations | US-17, US-21 | monitoring |
| C12 | Programme insights | Aggregate demand, supply and outcomes for leadership, with CSV export | US-19 | insights |
| C13 | Notifications | An email and a dashboard notice for each event | Most stories | notifications |
| C14 | Audit log | An append-only record of decisions and status changes | US-14, US-18 | audit |
| New | AI features | Problem coach, mentor fit notes, feedback summary with a wellbeing check, and suggested next steps | US-22, US-23, US-24, and US-06 | ai |

**From components to code.**

- Each of C1 to C14 is a module under backend/app with the name planned in Milestone 2. The file backend/app/modules.py registers each one as a blueprint.
- The ai module is new. The team chose the three AI features on 6 Nov 2026 and built them as prototype screens in Milestone 2. They became user stories US-22 to US-24 in Sprint 2. As the tech stack had planned for any AI feature, they got their own module. AI output only advises: a person always decides.
- A small system blueprint holds the health check for the host and CI, and the list of guidance options for US-20.
- Two boundaries moved. IIC's assign action lives with the problem queue in the problems module, and the mentor's accept, decline and end actions are in the mentors module. The rules are the ones C7 describes. Some writes also cross modules: when a mentor accepts, for example, the mentors module sets the problem's status itself instead of calling the problems module.
- In the web client, the API calls are grouped by role and area, not one file per backend module as Milestone 2 planned.

### 3.2 Class diagram

<div class="diagram"><img src="../images/class-diagram.png" alt="UML class diagram of the mentoring platform"></div>
<p class="fig-caption">Figure 3.1. Class diagram from Milestone 2. Hollow triangles are inheritance, filled diamonds are composition, solid lines are associations and dotted arrows are dependencies. Yellow notes are rules the lines cannot show.</p>

The diagram follows the main workflow. An abstract User has four subclasses: Student, Mentor, IICCoordinator and ProgrammeManager. Students and mentors each own a profile, and a MentorProfile contains Experience entries. A Student submits Problems, which TopicTags categorise. A MatchRequest asks one Mentor to take a Problem, and accepting it creates a Mentorship. A Mentorship contains Meetings and NextSteps, receives ProgressFeedback, and can be the subject of a Case: change, end or misconduct. Notification and AuditLog link to User.

In the code, the User hierarchy became one USER table with roles in USER_ROLE, plus STUDENT and MENTOR profile tables. IIC coordinators and leadership have only a role. The diagram review found six conflicts with the component design: who starts a match, the feedback rating, who sets the timing windows, missing classes, session fields, and profile and problem fields. Section 3.4 shows how each was settled.

### 3.3 Database design

<div class="diagram"><img src="../images/er-diagram.png" alt="ER diagram of the mentoring platform database"></div>
<p class="fig-caption">Figure 3.2. ER diagram from Milestone 2, in crow's-foot notation, with 22 tables. PK is a primary key, FK a foreign key and UK a unique key.</p>

In the design, each table belongs to one module. The final code defines each table in that module's models.

| Group | Tables | Modules |
|---|---|---|
| Accounts and access | USER, ROLE, USER_ROLE, EMAIL_VERIFICATION, EMAIL_DOMAIN | auth, settings |
| Students and mentors | STUDENT, MENTOR, AVAILABILITY, MENTOR_TAG | students, mentors |
| Problems and matching | TOPIC_TAG, PROBLEM, PROBLEM_TAG, RECOMMENDATION | settings, problems, matching |
| Mentorships | MENTORSHIP, SESSION, FEEDBACK, CASE_RECORD | mentorships, sessions, feedback, cases |
| Monitoring, notifications and audit | TIMING_WINDOW, MONITORING_FLAG, EMAIL_TEMPLATE, NOTIFICATION, AUDIT_LOG | settings, monitoring, notifications, audit |

The Milestone 2 design notes hold in the final database. MENTORSHIP has no student_id, because the student is found through the problem. Problems and mentor expertise share one TOPIC_TAG list. IIC's queue is a set of problem statuses, not a table. AUDIT_LOG names any record by entity_type and entity_id, and the code refuses to edit or delete its rows. Rules that tables cannot express, such as one active mentorship per student, are enforced by the API.

The final database has 30 tables: the 22 from the diagram and 8 added during the sprints. Seventeen Flask-Migrate migrations build it, from 13 Nov to 16 Dec 2026.

### 3.4 What changed between the design and the final system

The table lists each difference between the Milestone 2 design and the final code that can be checked in the models, the migrations or the project documents. Dates are those of the migrations.

| Design (Milestone 2) | Final system | Why |
|---|---|---|
| **Who starts a match.** Student.requestMatch() creates a MatchRequest, which becomes a Mentorship on acceptance | IIC assigns. The assignment is a MENTORSHIP row with status pending. It becomes active when the mentor accepts, or expired after 72 hours. A declined one is deleted, and its reason is kept on the problem | C7 and US-16 have IIC assign every mentor, and the diagram review flagged the conflict (problems/queue.py, mentors/services.py) |
| **Missing columns.** Both diagrams lacked fields that C2, C3, C5, C7, C8 and C9 need | Added when the models were first coded: the student's level, CGPA, courses and career interest; the problem's desired outcome and guidance preferences; the mentor's capacity, channel, time zone, style and verifier; when the student reached out and why a mentorship ended; the session's channel, link, duration, topic, and who logged and confirmed it; the case's other side, decision and decider | Migration a1b2c3d4e5f6, 15 Nov (SCRUM-70) |
| **Feedback rating.** FEEDBACK has a rating | Dropped. Feedback is a progress status (no progress, some progress, goal met) and a comment | C10 and Milestone 1 rule out ratings, and no endpoint used the column. Migration ebdd4dffd264, 8 Dec |
| **Roster.** No roster table, and STUDENT.user_id is required | ROSTER_ENTRY holds the students IIC registers, and sign-up checks it. ROSTER_IMPORT keeps the result of each CSV import | IIC registers students before they have accounts (C2, US-15). Migrations d63fea69d425 and 71e883e202e0, 21 Nov |
| **Mentor details.** MENTOR has a name, status and biography; the class diagram has an Experience class | MENTOR adds contact details, a headline, a list of experience entries and an availability note. There is no EXPERIENCE table | IIC enters experience as short entries (US-14). The availability note had been saved over the mentoring style. Migrations 724ae9bc361f, d62fdff65472, 629e40344136 |
| **Extra capacity.** C3 lets a mentor accept an extra student, with no table for it | CAPACITY_REQUEST: IIC asks, the mentor answers, and accepting adds one to their capacity | A request must wait for the mentor's answer (US-10, US-18). Migration 3948697c70b7, 18 Nov |
| **Next steps.** A NextStep class, and a text column on MENTORSHIP | A JSON list in MENTORSHIP.next_steps, each step open or done, with a completion date | Uses the ER diagram's column (mentorships/services.py) |
| **Private session note.** C9 allows a note that only its writer sees | SESSION has a private_note column, but no endpoint uses it | Not built. Sessions still record no conversation content (US-11) |
| **Notices.** NOTIFICATION records emails only | Each NOTIFICATION row is also the dashboard notice, with a link and a read status | C13 keeps dashboard notices, which the review flagged (notifications/models.py) |
| **Accounts.** C1 says email links are signed and not stored, while the ER diagram stores token hashes. Logout is not designed | EMAIL_VERIFICATION stores hashes, each with a purpose: sign-up, mentor activation or password reset (added in Sprint 2, SCRUM-172). REVOKED_TOKEN holds logged-out tokens until they expire | One kind of link cannot be used as another, and a token stops working at logout. Migrations d62fdff65472 (22 Nov) and e0a7711126b9 (13 Nov) |
| **Recommendations.** RECOMMENDATION stores scores, while C6 owns no data | The table is kept, but the API works out recommendations on each request. Only the demo seed data fills it | A fixed rule gives each test one correct answer (matching/services.py) |
| **Settings.** Only TIMING_WINDOW, and ProgrammeManager configures the timing windows | SETTING holds other values, such as the default capacity of 1. Only IIC changes settings | C4 gives IIC every setting. Migration 94fe5b6c25ab, 1 Dec |
| **Timed checks.** Cron runs the checks once a day; C11 keeps a record of reminders, with no table | The checks run every hour. SENT_REMINDER stops a reminder going out twice, and CHECK_RUN shows IIC when the checks last ran | Each check is safe to repeat (monitoring/cli.py). Migrations 5243b0d97aef and 497c331a39e1, 29 Nov |
| **AI features.** Prototype screens on S2, I2 and a new page I8, with no component or table | The ai module (US-22 to US-24) calls a free model through OpenRouter. A wellbeing flag is a MONITORING_FLAG row with the comment, the reason and IIC's answer. After the Milestone 4 feedback (F-23, F-25), the fit notes also name likely challenges, and next steps can be suggested | Chosen on 6 Nov instead of a chatbot; the AI only advises. Migration c4e457a351e5, 4 Dec (SCRUM-183); SCRUM-189, SCRUM-190 |
| **Email and hosting.** Email over SMTP, with the provider chosen with hosting by 6 Dec. At the Milestone 4 review the team named Cloudflare (F-22) | Web app on Vercel; API on Render and PostgreSQL on Neon, both in Singapore. GitHub Actions runs the hourly checks and sends emails from EMAIL_OUTBOX through Gmail. Hosting was decided on 15 Dec, and email on 16 Dec | Render's free plan blocks outgoing SMTP and has no cron jobs. Cloudflare would need the API rewritten for Python Workers, or a paid plan for Containers (tech-stack.md). Migration 6a6a76d0b68c, 16 Dec |

The rest of the design held. All 22 tables from the ER diagram are in the final database, and the 14 components kept their names and stories. The statuses of problems, mentors and cases are the designed ones. So are the seeded timing windows, such as the 72-hour response window and the 14 days without a held session before *Inactive*. IIC still assigns every mentor from a deterministic ranking.

### 3.5 From wireframes to the final pages

The Figma wireframes have 25 screens: account (A1 to A4), student (S1 to S7), mentor (M1 to M6), IIC (I1 to I7) and leadership (L1). Milestone 2 built each one as a React page with sample data. It also built the three AI features: on the problem form (S2), on the assign page (I2) and on a new feedback review page (I8). Milestones 3 and 4 replaced the sample data with API calls, as planned.

In Milestone 5, the TA's feedback on the interface (F-21) led to a redesign (SCRUM-188, PR #182). It kept the same pages and flows but gave them a new look: a new palette with WCAG AA text contrast, the Lexend and Atkinson Hyperlegible Next typefaces, and motion that responds to what the user does. It also turned the welcome page into a public homepage that explains how the programme works. The design system is recorded in frontend/DESIGN.md. Three pages show how the design carried through, each as built in Milestone 2 with sample data and as it runs on the hosted app on 19 December 2026:

<div class="pair"><figure><img src="../../milestone-2/images/ui/workspace.png" alt="Milestone 2 student mentorship workspace with sample data"><figcaption>Milestone 2: the student's mentorship workspace (S5), with sample data.</figcaption></figure><figure><img src="../images/app-student-mentorship.png" alt="Final student mentorship page with goal, next steps and the mentor's details"><figcaption>Final: the same page with the goal, next steps, Suggest next steps (US-06) and the mentor's contact details (US-05).</figcaption></figure></div>

<div class="pair"><figure><img src="../../milestone-2/images/ui/mentor-dashboard.png" alt="Milestone 2 mentor dashboard with sample data"><figcaption>Milestone 2: the mentor dashboard (M1).</figcaption></figure><figure><img src="../images/app-mentor.png" alt="Final mentor dashboard with active mentees, sessions this month and the next feedback date"><figcaption>Final: active mentees against capacity, sessions this month and the next progress feedback (US-09, US-11, US-12).</figcaption></figure></div>

<div class="pair"><figure><img src="../../milestone-2/images/ui/insights.png" alt="Milestone 2 programme insights page with sample data"><figcaption>Milestone 2: programme insights (L1).</figcaption></figure><figure><img src="../images/app-leadership.png" alt="Final programme insights page with summary figures and the demand against supply chart"><figcaption>Final: demand against supply by topic, time to assignment and the CSV export, aggregates only (US-19).</figcaption></figure></div>

### 3.6 Schedule

Milestone 2 planned one sprint per milestone, with Milestones 3 and 4 as the development sprints.

| Milestone | Planned dates (2026) | Planned scope | Deadline |
|---|---|---|---|
| M1: User requirements | 11 to 25 Oct | Users, user research and SMART user stories | 25 Oct |
| M2: Scheduling and design | 28 Oct to 7 Nov | Schedule; design of components, classes and database; UI pages without a backend | 7 Nov |
| M3: Sprint 1, matching | 8 to 22 Nov | Ten stories (US-01 to US-05, US-09, US-10, US-14 to US-16) as tested APIs with the UI connected; user feedback | 25 Nov (extended from 22 Nov) |
| M4: Sprint 2, tracking | 23 Nov to 6 Dec | The scheduled job runner, then eleven stories (US-06 to US-08, US-11 to US-13, US-17 to US-21); user feedback | 8 Dec (extended from 6 Dec) |
| M5: Final submission | 7 to 20 Dec | End-to-end testing, deployment, final report, slides, demo video and code | 20 Dec |

Two things moved from the plan. Sprint 2 grew from eleven stories to fourteen when the three AI features became US-22 to US-24. Hosting, planned to be decided by 6 Dec, was decided on 15 Dec. The actual dates are in Chapter 1, and the sprint chapters that follow describe how each sprint went.

<div class="page-break"></div>
