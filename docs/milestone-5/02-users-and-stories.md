## 2. Users and user stories

This chapter condenses the Milestone 1 report (user identification, user research and SMART user stories), adds the three AI stories written at Sprint 2 planning, and shows that all 24 stories are built. The full text of every story, with its SMART check, acceptance criteria and interview evidence, is in user-stories.txt in team-050-milestone-3-5.zip.

### 2.1 The problem

Students nearing graduation from the IITM BS programme must decide between jobs, higher studies, entrepreneurship and other paths, and many cannot easily reach people who recently made the same decisions. The client, IIC (the IITM BS team that runs mentoring), wants a platform that connects current students with alumni mentors, with verified sign-up, IIC-led matching, ongoing mentoring and programme-level insight.

The project statement lists seven expected outcomes. Every user story maps to at least one of them.

| ID | Expected outcome |
|---|---|
| PS-1 | Students can create and communicate their mentoring needs and interests |
| PS-2 | Alumni have mentoring profiles showing the areas they can guide in |
| PS-3 | Students can discover, or be matched with, suitable mentors |
| PS-4 | Requests, acceptance or rejection, and management of mentoring relationships are supported |
| PS-5 | Interactions and mentoring activities can be tracked |
| PS-6 | Students, mentors and administrators each get role-appropriate functionality |
| PS-7 | The programme gets insight into participation and effectiveness |

### 2.2 Users identified

Users are classified by how they relate to mentoring itself. Primary users are the people the product exists for; secondary users use it in support of them, through their own interface; tertiary users oversee mentoring without taking part in it.

| Class | User group | How they use the platform |
|---|---|---|
| Primary | Current IITM BS students seeking guidance | Sign up if registered with IIC, complete a profile, submit the problem they need help with, contact the mentor IIC assigns, track next steps, give feedback, ask to change mentor |
| Secondary | Alumni and recent-graduate mentors (volunteers) | Keep availability and contact preference current, receive assigned students, log meetings, send progress feedback |
| Tertiary | IIC coordinators (programme administrators; TAs during the project) | Manage the registered-student list and mentor profiles, assign a mentor to each problem from the system's recommendations, monitor participation, analyse feedback, resolve change and misconduct cases |
| Tertiary | IITM BS programme leadership | Read aggregate reports on participation, demand, supply and outcomes |

Two groups never log in but are affected: alumni not yet volunteering (the demand recorded by topic tells IIC whom to invite next), and student wellbeing support (some students come to IIC feeling overwhelmed rather than with a career question). The placement team is not a user: the client put placement out of scope.

These groups did not change between Milestone 1 and the final product. The platform has one role for each: student, mentor, IIC and leadership. Each role has its own pages, and the API checks the role on every request.

### 2.3 User research

The team held two meetings with the client (11 Oct and 15 Oct 2026, the second recorded as A01) and six semi-structured interviews on Google Meet: five students (S01 to S05) and one alumnus (M01), from 12 to 22 Oct 2026, each 11 to 30 minutes. Every interview asked about real past events rather than features. Participants are identified only by these IDs.

The interviews gave 16 pain points. The most frequent ones:

| ID | Pain point | Evidence |
|---|---|---|
| P-01 | Asking for help means broadcasting in groups or messaging people one by one, with no guarantee of a reply | 4 of 6 interviews |
| P-02 | People with experience of a niche course, role or problem are very hard to find | 5 of 6, and the client |
| P-03 | Access to guidance depends on personal networks | 6 of 6 |
| P-04 | Advice conflicts, is general, or reflects the adviser's own situation | 5 of 6 |
| P-05 | Guidance stops after one conversation, and follow-up is hard to keep going online | 3 of 6, and the client |
| P-08 | Volunteers must not be flooded with requests or micromanaged | The client's top priority, and M01 |
| P-10 | IIC cannot see whether mentorships are active or helping, and conversations must stay confidential | The client's top priority, and S01 |
| P-14 | Students cannot tell what a role involves, or which skills to learn in which order | 3 of 6 |

The other eight cover mentors' short and irregular time (P-06), students arriving without a specific problem (P-07), matching done by hand (P-09), no fair way to change or end a mentorship (P-11), periodic mentor supply (P-12), a mentor who does not suit the student (P-13), the fear of approaching strangers (P-15) and doubts about how employers view the online degree (P-16). The client also set firm limits that shaped every story: IIC approves every match ("automatic won't work"), one mentor per student, no rating system, no record of what is said in a conversation, and an AI agent is optional.

### 2.4 The 24 user stories

Each story is written as "As a [type of user], I want [an action], so that [a benefit]", with a SMART check and Given/When/Then acceptance criteria. Priority uses MoSCoW. Sprint 1 was Milestone 3 and Sprint 2 was Milestone 4.

| ID | Role | Title | Priority | Sprint | API operations |
|---|---|---|---|---|---|
| US-01 | Student | Sign up with my institute email, checked against IIC's roster | Must | 1 | 11 |
| US-02 | Student | Complete my basic profile | Must | 1 | 3 |
| US-03 | Student | Submit the problem I need help with | Must | 1 | 6 |
| US-05 | Student | Track my request and reach out to my assigned mentor | Must | 1 | 9 |
| US-06 | Student | Keep track of our goal and next steps | Should | 2 | 8 |
| US-07 | Student | Ask to change or end my mentorship | Should | 2 | 2 |
| US-08 | Student | Give feedback on my mentorship | Should | 2 | 3 |
| US-20 | Student | Say how I like to be guided | Could | 2 | 2 |
| US-22 | Student | Get help making my problem clear (AI problem coach) | Could | 2 | 1 |
| US-09 | Mentor | Accept or decline students assigned to me, with context | Must | 1 | 6 |
| US-10 | Mentor | Set my availability, contact preference and capacity | Must | 1 | 5 |
| US-11 | Mentor | Schedule and log sessions without recording what was said | Must | 2 | 4 |
| US-12 | Mentor | Send progress feedback on my mentee | Must | 2 | 3 |
| US-13 | Mentor | End a mentorship from my side | Should | 2 | 1 |
| US-14 | IIC | Add and verify mentors before they can be assigned | Must | 1 | 11 |
| US-15 | IIC | Keep the list of IIC-registered students up to date | Must | 1 | 5 |
| US-04 | IIC | See 3 to 4 recommended mentors for each problem | Must | 1 | 2 |
| US-16 | IIC | Assign a mentor to each student's problem | Must | 1 | 5 |
| US-17 | IIC | Monitor active mentorships | Must | 2 | 1 |
| US-21 | IIC | Stop assignments and mentorships from stalling | Must | 2 | 6 |
| US-18 | IIC | Resolve change, termination and misconduct cases fairly | Should | 2 | 6 |
| US-23 | IIC | See why each recommended mentor fits (AI mentor fit notes) | Could | 2 | 1 |
| US-24 | IIC | Review a mentorship's feedback with an AI summary and a wellbeing flag | Could | 2 | 4 |
| US-19 | Leadership | See demand, supply and outcomes across the programme | Should | 2 | 2 |

The last column counts the operations in backend/openapi.yaml that name the story in their x-user-stories field. The API has 83 operations, and every one except the health check names at least one story, so no story is without an implementation and no endpoint is without a story. An operation can serve more than one story.

By role: 9 student, 5 mentor, 9 IIC and 1 leadership. By priority: 14 Must, 6 Should, 4 Could. Ten stories were built in Sprint 1 and fourteen in Sprint 2. All 24 are built and run on the hosted app.

### 2.5 The stories in full

**Student**

- **US-01.** As an IITM BS student who wants a mentor, I want to sign up with my institute email and roll number, confirm the email, and be checked against IIC's roster of programme participants, so that I can start as soon as IIC has registered me, while people outside the programme cannot use the platform.
- **US-02.** As a student who has just signed up, I want to complete a short profile with my level (BSc or BS), CGPA, completed courses and career interest, so that IIC and my future mentor know my academic background without asking me for it each time.
- **US-03.** As a student with a complete profile, I want to describe the specific problem I need help with, tag its topics and say what I hope to achieve, so that IIC can find me a mentor who has dealt with exactly that problem, instead of my posting in groups and hoping for a reply.
- **US-05.** As a student who has submitted a problem, I want to see its status and, once a mentor has accepted, get their verified contact details, availability and a first message I can edit, so that I can make the first contact the way my mentor prefers.
- **US-06.** As a student in an active mentorship, I want to record the mentorship's goal and the next steps agreed at each meeting, and mark them done, so that the guidance turns into action instead of ending after one conversation.
- **US-07.** As a student whose mentorship is not working, I want to ask IIC to change my mentor or end the mentorship, with feedback, so that I can get suitable help without having to confront the mentor myself.
- **US-08.** As a student at a checkpoint or at the end of my mentorship, I want to tell IIC whether the mentorship is helping me, so that IIC can see whether mentoring is working without anyone being given a star rating.
- **US-20.** As a student who worries about being matched with someone who does not suit me, I want to say, when I share my problem, how I prefer to be guided, so that IIC can consider fit as well as expertise when assigning a mentor.
- **US-22.** As a student describing the problem I need help with, I want suggested topic tags from IIC's list and hints about what my description is missing, such as the role I am aiming for, a timeframe or what I have already tried, so that IIC and my future mentor understand my problem the first time.

**Mentor**

- **US-09.** As a volunteer mentor, I want to be told only about students IIC has assigned to me, with their profile and problem, and to accept or decline each assignment within 3 days, so that my limited time goes to students I can actually help, and no student is left waiting on me.
- **US-10.** As a volunteer mentor with irregular free time, I want to mark myself available or unavailable, set my preferred contact mode and time zone, and agree to take an extra student when IIC asks, so that I am matched only when I can actually help.
- **US-11.** As a mentor, I want my mentee and me to record each planned session's date, time and external channel, and afterwards mark it held or cancelled with its duration and topic category, so that we both know when we are meeting and IIC can count sessions while our conversations stay confidential.
- **US-12.** As a mentor, I want to send IIC short progress feedback on my mentee at regular checkpoints, so that IIC knows whether the mentorship is helping without supervising our sessions.
- **US-13.** As a volunteer mentor who can no longer continue, I want to end a mentorship and give a reason, so that the student can be reassigned quickly instead of waiting on me.

**IIC coordinator**

- **US-14.** As an IIC coordinator, I want to add volunteer mentors one at a time or from a CSV file, verify each one's credentials, and then invite them to activate their account, so that mentors do not have to register themselves and no unverified mentor is ever recommended or seen by a student.
- **US-15.** As an IIC coordinator, I want to import and update the list of students registered with IIC (name, roll number and institute email), so that only those students can sign up, without my approving each account by hand.
- **US-04.** As an IIC coordinator reviewing a student's problem, I want the system to recommend 3 to 4 available mentors ranked by how well their expertise matches the problem, with the reasons shown, so that I can assign a suitable mentor quickly.
- **US-16.** As an IIC coordinator, I want to review each submitted problem with the student's profile, choose one of the recommended mentors (or another available mentor) and assign them, so that every mentorship is a deliberate pairing and mentors only hear about students assigned to them.
- **US-17.** As an IIC coordinator doing a weekly or biweekly check, I want to see every active mentorship with its meeting count, last meeting date and latest progress feedback, with inactive ones flagged, so that I can step in on stalled mentorships without reading any conversation.
- **US-21.** As an IIC coordinator, I want assignments and mentorships that stall to trigger automatic reminders and then a Reassignment needed alert on my dashboard, so that no student is left waiting indefinitely on a mentor who has not responded or has gone quiet.
- **US-18.** As an IIC coordinator, I want to handle change requests, terminations and misconduct concerns as cases where I record both sides before deciding, so that no mentor is removed over a single complaint, and students are protected when there is real misconduct.
- **US-23.** As an IIC coordinator choosing from the recommended mentors, I want a short note for each one on the problem's tags they cover and miss, and on how their mentoring style fits the student's guidance preference, so that I can assign quickly and with confidence.
- **US-24.** As an IIC coordinator monitoring mentorships, I want to read both sides' feedback on a mentorship in one place, with a short AI summary, and to be told when a student's comment may need a wellbeing check, so that I can see quickly whether a mentorship is helping and reach a student who is struggling, without reading any conversation.

**Programme leadership**

- **US-19.** As an IITM BS programme manager, I want a report, for a chosen period, of student demand by topic against mentor supply, time to assign a mentor, active mentorships and progress outcomes, so that I can decide which expertise to recruit next cycle and judge whether the programme is working.

### 2.6 How the stories changed after Milestone 1

| When | Change | Why |
|---|---|---|
| Milestone 1 | US-04 (recommended mentors) moved from the student to IIC | The client confirmed that students do not choose mentors: IIC assigns every one |
| Sprint 2 planning, 29 Nov 2026 | US-22, US-23 and US-24 added, the three AI stories | The client allowed an AI agent as optional. Each story serves pain points already found (P-02 and P-07; P-09 and P-13; P-10 and the wellbeing stakeholder). The AI only advises: it never picks a mentor, contacts anyone or changes a mentorship, and people decide |
| Milestone 5 | The fit notes of US-23 also name the challenges the student is likely to meet, and which mentor covers them (SCRUM-189) | User feedback F-23 at the Milestone 4 review |
| Milestone 5 | A "Suggest next steps" action on the goal and next steps card of US-06 (SCRUM-190) | User feedback F-25 at the Milestone 4 review |

The three AI stories have the same structure as the others. For example, US-22's acceptance criteria are: given a description of at least 30 characters, the student gets 1 to 5 suggested tags, all from IIC's active list, and hints on missing detail; the problem changes only by what the student chooses; only the description is sent to the model, never the student's name, roll number, email or CGPA; and when the model fails or is not configured, rule-based suggestions are shown and the problem can still be submitted. US-23 and US-24 send no names or contact details either, and US-24's wellbeing check always runs its own rules, so a comment about self-harm is flagged even when the model is unavailable.

They are Could stories and are recorded as partially validated: the pain points behind them have several sources, but no user asked for AI, and the client only allowed it.

<div class="page-break"></div>
