## 8. Code review, issue reporting and tracking

This chapter shows how work was planned, tracked, reviewed and merged through the project, with the numbers taken from GitHub on 19 December 2026 and screenshots of each tool.

### 8.1 How a piece of work moves

1. **Plan.** Each story or task is an item on the board, with an owner, a sprint and a status. Stories are split into backend, frontend and test sub-tasks, each with its own owner.
2. **Discuss.** From Sprint 2, each story and task has a thread in GitHub Discussions with its owners, sub-tasks, acceptance criteria and progress, and the team posts questions and status there ("SCRUM-128 In Review: #70").
3. **Branch.** Work happens on a branch updated from main: a feature branch named after its key, such as feature/scrum-188-redesign or feature/scrum-191-email-outbox, or a member's own branch, such as priyanshu. Commit messages and pull request titles carry the SCRUM key.
4. **Pull request.** The pull request says "Closes #N" for the board item it finishes, and describes what changed and how it was checked.
5. **Checks.** GitHub Actions runs the "Backend Tests & Linting" job: Ruff, then the full pytest suite. A pull request cannot be merged while it fails.
6. **Review and merge.** The code reviewer reads the change and merges it. Merging closes the issue, and the board item moves to Done.
7. **Defects.** A problem found during development or testing becomes a GitHub issue with its steps, cause and fix, linked to the pull request that fixes it.

### 8.2 Protected main branch

Since 16 November 2026 (issue #17), a ruleset protects main:

| Rule | Setting |
|---|---|
| Changes only through a pull request | Required, with one approving review |
| Required status check | "Backend Tests & Linting" must pass |
| Force-push and deletion of main | Blocked |
| Bypass | The repository admin, through a pull request only |

### 8.3 Code review: what actually happened

| Measure | Count |
|---|---|
| Pull requests | 53, all merged, from 15 Nov to 16 Dec 2026 |
| Opened from team members' own accounts | 7 (#2, #3, #36, #84, #85, #160, #175) |
| Opened from the code reviewer's account | 46 |
| Pull requests with a recorded GitHub review | 7: 4 approvals and 3 reviews with comments, all by the code reviewer |
| Pull requests that passed CI before merging | All 53: the check is required |
| CI workflow runs in total (CI, scheduled checks, emails) | 143 |

The numbers show an honest limitation. GitHub does not let an account approve its own pull request, and most pull requests came from the code reviewer's account, so they were merged through the admin bypass once CI passed, without a recorded second review. Of the seven pull requests from teammates' accounts, four have a recorded approval. Two automated reviewers were set up and did not help: CodeRabbit posted a note on 52 pull requests that it does not review repositories with fewer than 10 stars, and the Copilot review in the ruleset never produced a review. What did hold on every change was the required CI check, which ran Ruff and the whole test suite. In a team with more time, the fix is simple: each pull request gets a recorded approval from a second member.

<div class="single"><img src="../images/pull-requests.png" alt="GitHub list of merged pull requests, each with its SCRUM key, author, required review and passed checks"><figcaption>Figure 8.1. Merged pull requests: each title carries its SCRUM key, and every one passed the required checks.</figcaption></div>

<div class="single"><img src="../images/pr-160-review.png" alt="Pull request 160 by a team member, approved by the code reviewer and merged after its checks passed"><figcaption>Figure 8.2. Pull request #160 (tests for the AI features, by Priyanshu): the author's own checks, CodeRabbit's note that it does not review this repository, the code reviewer's approval, and the merge with 2 checks passed.</figcaption></div>

### 8.4 Continuous integration

| Workflow | When it runs | What it does |
|---|---|---|
| CI ("Backend Tests & Linting") | Every pull request and every push to main | Installs the backend, runs Ruff, runs pytest with coverage, and keeps the output and coverage report as artifacts. Render deploys main only after it passes |
| Scheduled checks | Every hour (GitHub starts it every 3 to 11 hours in practice) | Runs flask run-checks on the hosted database: reminders, Inactive and overdue flags, escalations |
| Send emails | When the API queues an email | Sends the hosted demo's queued emails through Gmail |

<div class="single"><img src="../images/actions.png" alt="GitHub Actions page listing 143 workflow runs, all succeeded"><figcaption>Figure 8.3. GitHub Actions: 143 workflow runs; the latest are the scheduled checks on the hosted database.</figcaption></div>

### 8.5 Issue reporting

Development problems are GitHub issues, each with what happened, the cause, the fix and the pull request. The repository has 93 issues: 77 are board items (stories, sub-tasks, tasks and deliverables) and 16 are defects. In Sprint 2 the problems found by testing the web app were also written up in docs/milestone-4/05-issue-log.md with before and after screenshots (Chapter 5).

| Defect issues | Examples |
|---|---|
| Sprint 1: #7 to #23 (15 issues), all closed | CI passed when tests failed (#15); main was not protected (#17); a page refresh logged the user out (#19) |
| Final sprint: #183, open | A removed student can still log in (Chapter 6 and Chapter 10) |

### 8.6 Tracking: Jira, then GitHub Projects

**Jira, Milestones 1 to 4.** The team planned in Jira from Milestone 1: a Scrum board, a timeline of the epics against the sprints, and the SCRUM keys still used today. The Jira site was suspended on 1 December 2026, when its subscription ended. Everything in it, with its status and comments, was copied into GitHub Discussions #69 to #79 (one per epic), and the board moved to GitHub Projects on 3 December, keeping the same keys.

<div class="single"><img src="../../milestone-2/images/jira-board.jpg" alt="Jira Scrum board with To Do, In Progress, In Review and Done columns"><figcaption>Figure 8.4. The Jira Scrum board during Milestone 2.</figcaption></div>

<div class="single"><img src="../../milestone-2/images/jira-timeline.jpg" alt="Jira timeline showing the epics against the five milestones"><figcaption>Figure 8.5. The Jira timeline: the epics against the milestones.</figcaption></div>

<div class="single"><img src="../images/jira-archive.png" alt="GitHub Discussion 79, the Jira archive, listing tasks with owner and status"><figcaption>Figure 8.6. The Jira archive in GitHub Discussions (#79), copied on 1 Dec 2026.</figcaption></div>

**GitHub Projects, since 3 December 2026.** The public board has four views: the current sprint as a board (To Do, In Progress, In Review, Done), the items assigned to me, the backlog and all items. Each item has an assignee, a status, a sprint, a work type (story, sub-task, task, deliverable or bug) and an epic.

| Board on 19 Dec 2026 | Items |
|---|---|
| All items | 178 |
| Done | 171 |
| In Review: SCRUM-86, 89, 90 and 92 | 4 |
| To Do: SCRUM-91 (demo video), SCRUM-93 (portal submission) and the bug #183 | 3 |
| By sprint | Sprint 1: 52; Sprint 2: 66; final sprint: 14; no sprint set: 46 |

<div class="single"><img src="../images/board.png" alt="The GitHub Projects board for the final sprint, with columns To Do, In Progress, In Review and Done"><figcaption>Figure 8.7. The project board's current sprint on 19 Dec 2026.</figcaption></div>

<div class="single"><img src="../images/board-all-items.png" alt="The All items table view of the project board, with title, assignee, status, sprint and work type"><figcaption>Figure 8.8. All items: every story and sub-task with its assignee, status, sprint and work type.</figcaption></div>

### 8.7 What the team learned

- **A required check is worth more than a rule nobody can follow.** The CI check stopped every failing change. The approval rule could not work with one reviewer opening most pull requests.
- **Write the defect down when it happens.** Issues written afterwards from their pull requests (#15 to #23) took longer and lost detail.
- **Keep the tracker where the code is.** Moving from Jira to GitHub Projects put the board, the issues, the pull requests and the discussions in one place, linked by the same keys.

<div class="page-break"></div>
