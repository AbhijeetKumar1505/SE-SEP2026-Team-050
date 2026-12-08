## Issue Log (Sprint 2)

This log records the problems found during Sprint 2: what went wrong, why, how it was fixed, and where the fix is. They were found in three ways:

- **Automated tests.** The Sprint 2 test tasks (SCRUM-126 to SCRUM-153, SCRUM-185) run in CI on every pull request. Two of the problems below were found by tests a teammate wrote for her tasks.
- **Review.** Each pull request was read against the API it calls before merging.
- **Testing every role in the web app.** On 7 and 8 December the team walked a student, two mentors, IIC and leadership through every Sprint 2 feature in Chrome, on the development data, with the real AI model.

**Screenshots.** Each "before" screenshot was taken by running the code as it was before the fix (the commit is named) beside the fixed version, on a copy of the development data. Each "after" screenshot is the fixed `main`. The names and email addresses are the seeded sample accounts.

### Summary

| # | Issue | Where | Found by | Fix |
|---|---|---|---|---|
| <span class="id">I-1</span> | IIC's Settings page crashed | Web app | Review against the API | [PR #165](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/165) |
| <span class="id">I-2</span> | IIC's case page was blank, and saving or deciding failed | Web app | Review against the API | [PR #164](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/164) |
| <span class="id">I-3</span> | The mentor dashboard returned 500 | API | Tests (SCRUM-135) | [PR #166](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/166) |
| <span class="id">I-4</span> | Progress feedback still had a rating column | Database | Tests (SCRUM-132) | [PR #166](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/166) |
| <span class="id">I-5</span> | Planned session times were stored 5½ hours off | Web app and API | Review (SCRUM-133) | [PR #165](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/165) |
| <span class="id">I-6</span> | Swagger's "Try it out" was blocked by CORS | API documentation | Reported by the team | [PR #163](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/163) |
| <span class="id">I-7</span> | Dialogs said nothing when the API refused | Web app | Review | [PR #164](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/164), [PR #165](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/165) |
| <span class="id">I-8</span> | The mentor dashboard showed a past "next session" and the wrong checkpoint | API | Testing the web app | [PR #169](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/169) |
| <span class="id">I-9</span> | The mentor's sessions were out of order | API | Testing the web app | [PR #169](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/169) |
| <span class="id">I-10</span> | Saving "When are you free?" overwrote the mentoring style | API and database | Testing the web app | [PR #169](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/169) |
| <span class="id">I-11</span> | Reassignment recommended the previous mentor, and "Explain fit with AI" failed | API and web app | Testing the web app | [PR #169](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/169) |
| <span class="id">I-12</span> | Insights showed "+0%" and lost a mentorship from the outcomes | Web app | Testing the web app | [PR #169](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/169) |
| <span class="id">I-13</span> | Small text slips: "Welcome back, Dr.", "Opened a end case" | Web app and API | Testing the web app | [PR #169](https://github.com/AbhijeetKumar1505/SE-SEP2026-Team-050/pull/169) |
| <span class="id">I-14</span> | The development database was behind the migrations | Development setup | Testing the web app | `flask db upgrade` |
| <span class="id">I-15</span> | WSL lost its connection to the Windows drive | Development setup | While developing | Remount the drive |

### I-1: IIC's Settings page crashed

**What happened.** Opening Settings showed "Something went wrong. Objects are not valid as a React child (found: object with keys {domain, users})" instead of the page. The timing windows and topic tags could not be reached either, because the page's tabs are all mounted together.

**Cause.** `GET /api/settings/domains` returns each approved domain with its number of accounts, as `{"domain": …, "users": …}`. The page was written to expect plain text, and rendered the objects directly.

**Fix.** The list shows each domain with its account count. Refusals to add or remove a domain, such as adding one that is already approved, are shown on the page.

<div class="pair">
<figure><img src="../images/settings-crash-before.jpg" alt="Settings page showing a React error instead of its content"><figcaption>Before (commit cf6e02f): the page crashes.</figcaption></figure>
<figure><img src="../images/settings-domains-after.jpg" alt="Settings page listing two approved email domains with their account counts"><figcaption>After: each domain with its account count.</figcaption></figure>
</div>

### I-2: IIC's case page was blank, and saving or deciding failed

**What happened.** On a case, "Request:" and the student's reason were empty, and the history was a column of "Invalid Date". "Save response" called `PUT /api/cases/{id}/mentor-response`, which does not exist (404). Every decision was refused with 422, because the page sent `close` and `remove`, which the API does not accept. "Remove mentor" was also offered on a request to end the mentorship, which the API refuses.

**Cause.** The page was written against the planned contract before the case endpoints (SCRUM-145) were built, and was not updated when they were.

**Fix.** The page reads the API's fields, including who raised the case (a mentor can raise a concern too). It saves the other side at `PUT /api/cases/{id}/response` and sends the API's four decisions. "Remove mentor" appears only on a student's concern, once the mentor's side is recorded. The API's refusals are shown on the form, and a decided case shows the decision.

<div class="pair">
<figure><img src="../images/case-page-before.jpg" alt="Case page with an empty request, empty history entries marked Invalid Date, and a Remove mentor option"><figcaption>Before (commit cf6e02f): empty request, "Invalid Date" history.</figcaption></figure>
<figure><img src="../images/case-page-after.jpg" alt="Decided case page with the request, the mentor's side, the decision and a readable history"><figcaption>After: the request, both sides, the decision and the history.</figcaption></figure>
</div>

### I-3: The mentor dashboard returned 500

**What happened.** A mentor with any held session saw "Something went wrong on the server." The API log showed:

```text
File "backend/app/mentors/services.py", line 51, in get_dashboard
TypeError: can't compare offset-naive and offset-aware datetimes
GET /api/mentors/me/dashboard -> 500
```

**Cause.** SQLite returns stored times without their time zone, and the dashboard compared them with an aware "start of this month". Shreya's SCRUM-135 tests open the dashboard with a held session stored in the database, and found it.

**Fix.** The dashboard compares the times in UTC (`as_utc`), as the rest of the code does.

<div class="single"><img src="../images/mentor-dashboard-500-before.jpg" alt="Mentor dashboard showing Something went wrong on the server"><figcaption>Before (commit cf6e02f): the dashboard of a mentor with a held session.</figcaption></div>

### I-4: Progress feedback still had a rating column

**What happened.** Shreya's SCRUM-132 test `test_feedback_has_no_numeric_or_star_rating_anywhere` failed: the `feedback` table had a `rating` column (1 to 5).

**Cause.** The column was left over from the first Milestone 2 draft. The Milestone 2 review had flagged it against component C10 ("no form has a rating") and the client's "no rating system". No endpoint used it; only the sample data filled it.

**Fix.** Migration `ebdd4dffd264` drops the column, and the sample data no longer sets it.

### I-5: Planned session times were stored 5½ hours off

**What happened.** A session planned for 18:00 in India was stored as 18:00 UTC, which is 23:30 in India. The 24-hour reminder therefore went out about 18½ hours before the session, and the rule "a planned session must be in the future" was 5½ hours off.

**Cause.** The web app sent the time the user typed without its time zone, and the API read a time without a zone as UTC.

**Fix.** The API converts a time with an offset to UTC (SCRUM-133), and the web app sends the planned date and time as one timestamp with the user's offset (SCRUM-134). A session planned on 8 Dec for 10 Dec at 18:00 is now stored as `2026-12-10 12:30:00` UTC and shown as "Thu, 10 Dec, 6:00 pm".

### I-6: Swagger's "Try it out" was blocked by CORS

**What happened.** With the API documentation open at `http://localhost:5000/api/docs`, every "Try it out" request failed in the browser. The API log showed only the browser's preflight check, `OPTIONS /api/auth/signup -> 200`, and never the request itself.

**Cause.** Swagger UI sends requests to the first server listed in the OpenAPI document, which was the absolute `http://127.0.0.1:5000`. From a page on `localhost:5000` that is a different origin, and the API correctly allows only the web app's origin.

**Fix.** The first server is the relative `/`, which is always the page's own origin. After the fix, the log showed `POST /api/auth/signup -> 409`, the API's correct answer for an account that already exists.

### I-7: Dialogs said nothing when the API refused

**What happened.** When the API refused an action, the dialog either stayed open with nothing explained or failed with an error only in the browser console. This affected ending a mentorship, declining an assignment, closing a problem, removing a student, saving a session, cancelling a session, and confirming one.

**Cause.** The dialogs awaited the request but did not catch its error.

**Fix.** Each dialog shows the API's message: field errors under their fields, anything else above them. The dialog stays open so the user can correct it. The session dialog also checks the API's rules before sending: 5 to 240 minutes, and a planned time today later than now.

### I-8: The mentor dashboard showed a past "next session" and the wrong checkpoint

**What happened.** Arun's dashboard showed "Next session: Thu, 19 Nov, 12:34 pm", a session already past, in UTC (6:04 pm in India), while a session on 10 Dec was coming up. "Next progress feedback" said Sat, 21 Nov, although Arun had given feedback that day. His workspace showed the student's checkpoint instead of his own. A mentor with two mentees got a 500.

**Cause.** The dashboard took the earliest planned session without checking that it was still to come, and sent only its UTC date and time. The checkpoint was acceptance plus 14 days, ignoring feedback, and was picked with `min()` over two `Mentorship` objects, which Python cannot compare. The workspace reused the student's checkpoint rule.

**Fix.** The next session is the soonest one still to come, sent whole so the page shows local time. Both pages use the checkpoint reminder's rule: the mentor's latest feedback, or else acceptance, plus the interval.

<div class="pair">
<figure><img src="../images/mentor-dashboard-before.jpg" alt="Mentor dashboard with next feedback Sat 21 Nov and next session Thu 19 Nov 12:34 pm"><figcaption>Before (commit 84147e8): checkpoint 21 Nov, next session 19 Nov (past, UTC).</figcaption></figure>
<figure><img src="../images/mentor-dashboard-after.jpg" alt="Mentor dashboard with next feedback Tue 22 Dec and next session Thu 10 Dec 6:00 pm"><figcaption>After: 22 Dec, and the session on 10 Dec at 6:00 pm.</figcaption></figure>
</div>

### I-9: The mentor's sessions were out of order

**What happened.** The mentor's workspace listed sessions as 9 Nov, 7 Dec, 10 Dec, 19 Nov. The student's page, with the same sessions, was in the right order.

**Cause.** The mentor's endpoint declared its sessions as a list of plain dictionaries, so Flask wrote each date in its default format, "Mon, 09 Nov 2026 00:00:00 GMT". The page sorted these as text, which orders them by weekday name.

**Fix.** The endpoint uses the same session schema as the student's, so dates are `YYYY-MM-DD`.

<div class="pair">
<figure><img src="../images/mentor-sessions-before.jpg" alt="Session list ordered 9 Nov, 7 Dec, 10 Dec, 19 Nov"><figcaption>Before (commit 84147e8): 9 Nov, 7 Dec, 10 Dec, 19 Nov.</figcaption></figure>
<figure><img src="../images/mentor-sessions-after.jpg" alt="Session list ordered 10 Dec, 7 Dec, 19 Nov, 9 Nov"><figcaption>After: newest first.</figcaption></figure>
</div>

### I-10: Saving "When are you free?" overwrote the mentoring style

**What happened.** On a mentor's profile, "When are you free?" showed the mentoring style, and saving either field replaced the other. IIC reads the mentoring style beside the student's guidance preferences when matching (US-20), so a mentor's availability could end up there.

**Cause.** There was one database column, `mentoring_style`, for both.

**Fix.** Migration `629e40344136` adds `mentor.availability_note`. The profile shows the mentor's own words, or else their time slots, such as "Monday 18:00–19:00, Saturday 10:00–11:30".

<div class="pair">
<figure><img src="../images/mentor-availability-before.jpg" alt="Profile form where When are you free and the mentoring style hold the same text"><figcaption>Before (commit 84147e8): both fields hold the mentoring style.</figcaption></figure>
<figure><img src="../images/mentor-availability-after.jpg" alt="Profile form with the availability and the mentoring style saved separately"><figcaption>After: each field keeps its own text.</figcaption></figure>
</div>

### I-11: Reassignment recommended the previous mentor, and "Explain fit with AI" failed

**What happened.** After Dr. Priya Sharma ended a mentorship as "No longer available", the student's problem returned to IIC, and Dr. Priya Sharma was the first mentor recommended for it. "Explain fit with AI" always failed with "Some fields are invalid." A mentor's time slots ran together, as in "19:00-20:00Sunday 11:00-12:00".

**Cause.** The recommendations did not leave out a problem's previous mentors. The page sent the problem's ID from the URL as text, and the API accepts whole numbers only (`test_the_request_is_checked` refuses `"problem_id": "1"`). The slots came as a list, and the page printed it without separators.

**Fix.** Mentors whose mentorship on the problem ended or expired are left out of the recommendations; IIC can still choose one from all eligible mentors. The page sends the IDs as numbers, and joins the slots with commas.

<div class="pair">
<figure><img src="../images/reassignment-before.jpg" alt="Assignment page recommending Dr. Priya Sharma first, with the error Some fields are invalid"><figcaption>Before (commit 84147e8): the previous mentor first, and the AI request refused.</figcaption></figure>
<figure><img src="../images/reassignment-after.jpg" alt="Assignment page recommending Vikram Iyer with an AI note explaining the fit"><figcaption>After: another mentor, with the AI's note.</figcaption></figure>
</div>

<div class="single"><img src="../images/eligible-mentors-after.png" alt="All eligible mentors, including Dr. Priya Sharma, with her time slots separated by commas"><figcaption>After: the previous mentor is still in the full list, and the time slots are separated.</figcaption></div>

### I-12: Insights showed "+0%" and lost a mentorship from the outcomes

**What happened.** With no problems in the previous period, the change in problems submitted showed "+0% vs previous period". The outcomes said "1 mentorships ended", but every outcome row was 0, because the mentorship had ended before any progress feedback.

**Cause.** The API sends `change_pct: null` when there is nothing to compare, and the page printed it as 0. The API counts `no_feedback`, but the page had no row for it.

**Fix.** The page says "None in the previous period", adds a "No feedback given" row, and writes "1 mentorship".

<div class="pair">
<figure><img src="../images/insights-change-before.png" alt="Problems submitted 3, +0% vs previous period"><figcaption>Before (commit 84147e8): "+0% vs previous period".</figcaption></figure>
<figure><img src="../images/insights-change-after.png" alt="Problems submitted 3, None in the previous period"><figcaption>After: "None in the previous period".</figcaption></figure>
</div>

<div class="pair">
<figure><img src="../images/insights-outcomes-before.png" alt="Outcomes card: 1 mentorships ended, every row 0"><figcaption>Before: one ended mentorship, in no row.</figcaption></figure>
<figure><img src="../images/insights-outcomes-after.png" alt="Outcomes card: 1 mentorship ended, No feedback given 1, 100%"><figcaption>After: "No feedback given: 1 · 100%".</figcaption></figure>
</div>

### I-13: Small text slips

- **"Welcome back, Dr."** The first name was the first word of "Dr. Priya Sharma". `firstName()` now skips a title.
- **"Opened a end case."** The audit log built the article from the case type. It now says "an end case", "a change case" or "a concern case".
- **Two start dates.** The student's page said "Active since Fri, 6 Nov" (the assignment), the mentor's "Sat, 7 Nov" (the acceptance). Both now use the acceptance.

<div class="pair">
<figure><img src="../images/welcome-before.png" alt="Mentor dashboard greeting Welcome back, Dr."><figcaption>Before (commit 84147e8).</figcaption></figure>
<figure><img src="../images/welcome-after.png" alt="Mentor dashboard greeting Welcome back, Priya"><figcaption>After.</figcaption></figure>
</div>

### I-14: The development database was behind the migrations

**What happened.** The IIC monitoring view failed on a developer's machine with `sqlite3.OperationalError: no such column: monitoring_flag.feedback_id`.

**Cause.** Sprint 2 added migrations: the wellbeing flag details (`c4e457a351e5`), dropping the feedback rating (`ebdd4dffd264`) and the mentor's availability note (`629e40344136`). A database created earlier keeps its old tables until it is upgraded.

**Fix.** Run `flask db upgrade` in `backend/` after pulling `main`. The feedback-session guide and the final-sprint plan say so, and the hosted database in Milestone 5 needs the same step.

### I-15: WSL lost its connection to the Windows drive

**What happened.** On 21 Nov and again on 7 Dec, the API stopped with `OSError: [Errno 19] No such device` for every file on `/mnt/d`, where the code lives. Restarting the server did not help.

**Cause.** WSL's link to the Windows `D:` drive dropped while the distribution kept running.

**Fix.** Remount the drive without restarting WSL, as root: `umount -l /mnt/d && mount -t drvfs "D:\\" /mnt/d -o uid=1000,gid=1000,symlinkroot=/mnt/`. Then restart the servers with `scripts/wsl/stop.sh` and `scripts/wsl/start.sh`.

### Still open

The problems found but not fixed in Sprint 2 are listed in the [final-sprint plan](03-final-sprint-plan.md#known-issues-to-fix-in-scrum-86), for SCRUM-86 in Milestone 5.
