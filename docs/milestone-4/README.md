# Milestone 4: Sprint 2

Due **Sunday 6 December 2026**. Sprint 2 builds the fourteen stories that keep a mentorship going once a student has a mentor, and give IIC and leadership a view of it: US-06 to US-08, US-11 to US-13 and US-17 to US-24 (including the three AI features, US-22 to US-24).

## Documents

| File | Contents | Board item |
|---|---|---|
| [01-api-test-cases.md](01-api-test-cases.md) | Every Sprint 2 API test case: the API, inputs, expected and actual output, and the result. Also each case where the actual output differed from the expected, and the fix | SCRUM-82 |
| [02-interview-report.md](02-interview-report.md) | The record of the Milestone 4 review with the TA, and of the feedback session with a student and mentors | SCRUM-84 |
| [02-user-feedback.md](02-user-feedback.md) | The findings from them (F-18 to F-25), the decisions, and what stays out of scope and why | SCRUM-84 |
| [03-final-sprint-plan.md](03-final-sprint-plan.md) | The Milestone 5 backlog, the known issues to fix, and the order of work | SCRUM-84 |
| [04-pytest-report.md](04-pytest-report.md) | The pytest run: results by test file, coverage, and how to reproduce it. The full output is in [`build/pytest-output.txt`](build/pytest-output.txt) | SCRUM-83 |
| [05-issue-log.md](05-issue-log.md) | The problems found in Sprint 2, their causes and fixes, with before and after screenshots (in [`images/`](images/)) | SCRUM-82 |

The PDF is built with `npm run pdf:m4` from `docs/`, and appears in `docs/milestone-4/build/`. It includes the numbered files only.

## Submission checklist (SCRUM-85)

Submitted on the portal (confirmed 16 Dec 2026).

| Deliverable | Where it comes from | Done |
|---|---|---|
| YAML | [`backend/openapi.yaml`](../../backend/openapi.yaml), uploaded inside `openapi.zip`, because the portal's field does not accept `.yaml` files | [x] |
| Backend code | [`backend/`](../../backend/), uploaded as `backend.zip`: the files git tracks, so no `.env`, local database or caches | [x] |
| Test cases | `team-050-milestone-4.pdf`, built from `01-api-test-cases.md` | [x] |
| pytest code | [`backend/tests/`](../../backend/tests/) | [x] |
| pytest output | [`04-pytest-report.md`](04-pytest-report.md) and the full output in [`build/pytest-output.txt`](build/pytest-output.txt). CI also keeps a `pytest-output` artifact for each run on `main` | [x] |
| User feedback | [`02-interview-report.md`](02-interview-report.md) and [`02-user-feedback.md`](02-user-feedback.md) | [x] |
| Next-sprint plan | [`03-final-sprint-plan.md`](03-final-sprint-plan.md), with the same items on the [project board](https://github.com/users/AbhijeetKumar1505/projects/2) | [x] |

Upload every deliverable, then press **Submit**. An upload alone is not a submission.

## Regenerating the test-case document and the pytest output

The tables in `01-api-test-cases.md` come from running the pytest suite with a small plugin, which records each request the tests send and the response the API actually returned. After the tests change, run the suite again and regenerate the document, so that the actual outputs stay real. From `backend/`, with the virtual environment active:

```bash
PYTHONPATH=../docs/milestone-4/tools RECORD_OUT=records.json \
  pytest -p record_plugin -o addopts="" -v --cov=app --cov-report=term-missing > ../docs/milestone-4/build/pytest-output.txt
python ../docs/milestone-4/tools/gen_doc.py records.json .. ../docs/milestone-4/01-api-test-cases.md "the main branch of <date>"
rm records.json
```

The "differed from expected" section is written by hand in [`tools/differences.md`](tools/differences.md). In that file, `{TC:test_name}` is replaced with the test case's number, and `{TEST:test_name}` with the number or, for a test that is not a Sprint 2 test case, its file.
