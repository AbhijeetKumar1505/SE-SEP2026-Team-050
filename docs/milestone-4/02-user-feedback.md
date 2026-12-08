## User Feedback Report (Sprint 2)

The team showed the Sprint 2 work to a teaching assistant and held a feedback session with end users (SCRUM-84). The [interview report](02-interview-report.md) has the record of each one. This report lists the findings, what the team decided, and where each goes. The resulting backlog is in the [final-sprint plan](03-final-sprint-plan.md).

### Who gave feedback

| Interview | Participant | Role in the platform |
|---|---|---|
| I-1 | Teaching assistant | Reviewer of the project |
| I-2 | A student user | Student |
| I-3 | Mentor users | Mentor |

### Feedback received

IDs continue from the Milestone 3 feedback (F-01 to F-17).

**From the TA**

| # | Feedback | Type | Decision | Where it goes |
|---|---|---|---|---|
| <span class="id">F-18</span> | Prepare a concise presentation for the 15-minute round: about 2 minutes of overview, 7 to 8 minutes of live demonstration, the rest for questions | Process | Adopt | SCRUM-90 (slides), with a demo script timed to 7–8 minutes |
| <span class="id">F-19</span> | Practise the whole presentation and demonstration beforehand, within the time | Process | Adopt: at least one timed rehearsal before the round | SCRUM-90, SCRUM-91 |
| <span class="id">F-20</span> | Make sure the demonstration runs smoothly, focused on the important features | Process | Adopt: demo on the deployed app with the seeded accounts, after the end-to-end test | SCRUM-86, SCRUM-87 |
| <span class="id">F-21</span> | Improve the overall user interface, for its appearance and usability | Improvement | Build in Milestone 5 | SCRUM-188 (new) |
| <span class="id">F-22</span> | Asked about deployment; the team answered Cloudflare | Decision | Deploy on Cloudflare | SCRUM-171, SCRUM-87 |

**From the student, and the mentors**

| # | Feedback | Type | Decision | Where it goes |
|---|---|---|---|---|
| <span class="id">F-23</span> | Instead of an AI chatbot, a smart AI mentor recommendation: understand the student's problem, anticipate the challenges likely during the mentorship and their consequences, and recommend the mentors best suited to both. The mentor users agreed with the idea | Suggestion | Build in Milestone 5, as an extension of the AI fit notes (US-23), if time allows after testing and deployment | SCRUM-189 (new) |
| <span class="id">F-24</span> | An AI summary of each mentorship session, so the student can review the key points | Suggestion | Not built: it needs what was said in each session, which the platform does not record | Out of scope (see below) |
| <span class="id">F-25</span> | AI-suggested next steps and goals, based on the mentorship and the student's progress, optional by default so the student decides | Suggestion | Build in Milestone 5, if time allows after testing and deployment | SCRUM-190 (new) |

### Keeping the suggestions within scope

The student's three suggestions are all about the AI features. Each is checked against the rules the client set in Milestone 1 and the design of the AI features in Milestone 2: IIC assigns every mentor, the ranking is a deterministic rule IIC can explain, AI output only advises, and conversations stay confidential.

| Suggestion | What Milestone 5 builds | What stays out, and why |
|---|---|---|
| F-23: smart mentor recommendation | The AI fit notes on IIC's assignment page (US-23) also name the challenges the student is likely to meet, from the problem, its tags, the goal and the guidance preferences. For each recommended mentor, they say whether that mentor's expertise and experience cover those challenges | The AI does not rank or pick mentors. The ranking stays the deterministic rule of US-04, and IIC still assigns every mentor (Milestone 1). As today, no student identity is sent to the AI |
| F-24: session summarizer | Nothing | The client asked that conversations stay confidential, and that only session logs and milestone feedback be stored (Milestone 1, US-11: "no field for conversation content"). A summary needs the content. The closest existing feature is IIC's AI summary of the feedback comments and session dates (US-24) |
| F-25: suggested next steps and goals | A "Suggest next steps" action on the goal and next steps card (US-06). It proposes steps from the goal, the problem and the steps already done, like the problem coach (US-22). Suggestions are marked optional and are added only when the student picks them | The suggestions do not use session content, which is not recorded. Nothing is added to the mentorship without the student's choice |

### What we learned

- **Sprint 2 met the plan.** The TA saw the Sprint 2 tasks complete and every user story built. The TA's feedback was about the final round: presentation, practice, a smooth demonstration, and the look and usability of the UI (F-18 to F-21).
- **Users want AI that advises, not another chat window.** The student preferred better recommendations and suggestions to a chatbot, and wanted AI suggestions to stay optional. That matches the rule the AI features already follow: AI output only advises, and a person decides (F-23, F-25).
- **One suggestion conflicts with confidentiality.** A session summarizer would need the content of sessions, which the client asked the platform never to store. The team keeps the client's rule (F-24).
- **Milestone 5 order.** Testing, deployment and the presentation come first, because the TA's advice and the final round depend on them. The UI improvements follow, then the two AI extensions if time allows. The [final-sprint plan](03-final-sprint-plan.md) has the order of work.
