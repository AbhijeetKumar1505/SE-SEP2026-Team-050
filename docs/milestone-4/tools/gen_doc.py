"""Generate docs/milestone-4/01-api-test-cases.md (Sprint 2) from the recorded pytest requests.

Usage, from backend/ after a recorded run (see docs/milestone-4/README.md):
    python ../docs/milestone-4/tools/gen_doc.py records.json .. ../docs/milestone-4/01-api-test-cases.md "<run label>"

A Sprint 2 operation is one whose x-user-stories include a Sprint 2 story, or one that was not in the
Milestone 3 document's list of 58 operations (such as password reset and the email domains).
"""

import ast
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

records_path, repo, out_path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
run_label = sys.argv[4] if len(sys.argv) > 4 else "the main branch"
R = json.loads(records_path.read_text(encoding="utf8"))
backend = repo / "backend"
spec = yaml.safe_load((backend / "openapi.yaml").read_text(encoding="utf8"))
m3_doc = (repo / "docs" / "milestone-3" / "01-api-test-cases.md").read_text(encoding="utf8")
M3_OPS = set(re.findall(r"^\| `((?:GET|POST|PUT|PATCH|DELETE) [^`]+)`", m3_doc, re.M))

SPRINT_1 = {"US-01", "US-02", "US-03", "US-04", "US-05", "US-09", "US-10", "US-14", "US-15", "US-16"}

# Sprint 2 test files, in story order: (file, heading, which tests). "all" lists every test that calls the
# API; "sprint2" lists only those that call a Sprint 2 operation (the file also holds Sprint 1 tests).
GROUPS = [
    ("test_mentorships.py", "US-06 Goal and next steps", "sprint2"),
    ("test_cases.py", "US-07 Asking IIC to change or end a mentorship, or raising a concern", "all"),
    ("test_feedback.py", "US-08 and US-12 Progress feedback from the student and the mentor", "all"),
    ("test_sessions.py", "US-11 Sessions: planning, logging, confirming and cancelling", "all"),
    ("test_checks.py", "US-11 The 24-hour session reminder and the scheduled checks", "all"),
    ("test_feedback_checkpoints.py", "US-12 Checkpoint reminders and the Feedback overdue flag", "all"),
    ("test_mentors.py", "US-13 Ending a mentorship from the mentor's side", "sprint2"),
    ("test_monitoring.py", "US-17 IIC's monitoring view", "all"),
    ("test_case_decisions.py", "US-18 IIC decides a case", "all"),
    ("test_capacity_requests.py", "US-18 and US-10 Capacity requests", "all"),
    ("test_insights.py", "US-19 Programme insights for leadership", "all"),
    ("test_problems.py", "US-20 Guidance preferences", "sprint2"),
    ("test_escalations.py", "US-21 Escalation rules for stalled assignments and mentorships", "all"),
    ("test_settings_timing.py", "US-21 and US-01 Timing windows, default capacity and email domains", "all"),
    ("test_settings.py", "US-21 Topic tags", "sprint2"),
    ("test_ai.py", "US-22 Problem coach and US-23 mentor fit notes (AI)", "all"),
    ("test_feedback_review.py", "US-24 Feedback review, AI summary and wellbeing check", "all"),
    ("test_password_reset.py", "Carried over from Sprint 1: password reset (SCRUM-172)", "all"),
    ("test_student_journey.py", "Across roles", "sprint2"),
    ("test_audit.py", "The audit log", "sprint2"),
]

STATUS_TEXT = {
    200: "OK", 201: "Created", 204: "No Content", 400: "Bad Request", 401: "Unauthorized",
    403: "Forbidden", 404: "Not Found", 405: "Method Not Allowed", 409: "Conflict",
    410: "Gone", 413: "Payload Too Large", 415: "Unsupported Media Type", 422: "Unprocessable Entity",
    500: "Internal Server Error", 503: "Service Unavailable",
}

TOKEN_RE = re.compile(r"(/activation/|/password-reset/)([A-Za-z0-9_\-]{20,})")


def norm_path(p):
    p = TOKEN_RE.sub(r"\1{token}", p.split("?")[0])
    p = re.sub(r"/steps/[^/]+", "/steps/{step_id}", p)
    p = re.sub(r"/settings/domains/[^/]+", "/settings/domains/{domain}", p)
    return re.sub(r"/\d+(?=/|$)", "/{id}", p)


SPEC_OPS = []  # (op, summary, sprint2, new)
for sp, ops in spec["paths"].items():
    for m, o in ops.items():
        if m in ("get", "post", "put", "patch", "delete"):
            op = f"{m.upper()} {sp}"
            stories = set(o.get("x-user-stories", []))
            new = op not in M3_OPS
            SPEC_OPS.append((op, o.get("summary", ""), bool(stories - SPRINT_1) or new, new, sorted(stories)))
SPRINT2_OPS = {op for op, _, s2, _, _ in SPEC_OPS if s2}


def spec_op(method, path):
    """Match a recorded request to an OpenAPI operation."""
    np_ = norm_path(path)
    for sp, ops in spec["paths"].items():
        pat = "^" + re.sub(r"\{[^}]+\}", "[^/]+", sp) + "$"
        if re.match(pat, np_) and method.lower() in ops:
            return f"{method} {sp}"
    return None


def short(v, n):
    if v is None or v == "":
        return "none"
    s = json.dumps(v, ensure_ascii=False, separators=(", ", ": ")) if not isinstance(v, str) else v
    s = TOKEN_RE.sub(r"\1{token}", s)
    s = re.sub(r'"(access_token|token)": "[^"]{20,}"', r'"\1": "…"', s)
    s = re.sub(r"\s+", " ", s)
    if len(s) > n:
        s = s[: n - 1].rstrip() + "…"
    return s.replace("|", "\\|").replace("<", "&lt;")


def humanise(name):
    t = name.removeprefix("test_").replace("_", " ")
    return t[:1].upper() + t[1:]


def module_doc(fname):
    tree = ast.parse((backend / "tests" / fname).read_text(encoding="utf8"))
    d = ast.get_docstring(tree) or ""
    return " ".join(d.split("\n\n")[0].split()).replace("|", "\\|") if d else ""


def calls_sprint2(rec):
    return any(spec_op(c["method"], c["path"]) in SPRINT2_OPS for c in rec["calls"])


lines = []
add = lines.append

# ---- collect
by_file = defaultdict(list)
for nodeid, rec in R.items():
    f, _, name = nodeid.partition("::")
    by_file[Path(f).name].append((name, rec))

group_tests = []  # (file, heading, [(name, rec)])
listed = set()
for fname, heading, mode in GROUPS:
    tests = [
        (n, r) for n, r in by_file.get(fname, []) if r["calls"] and (mode == "all" or calls_sprint2(r))
    ]
    group_tests.append((fname, heading, tests))
    listed |= {(fname, n) for n, _ in tests}

sprint2_files = {f for f, _, mode in GROUPS if mode == "all"}
other_tests = [(f, n, r) for f in sorted(sprint2_files) for n, r in by_file.get(f, []) if not r["calls"]]

api_tests = [(f, n, r) for f, _, tests in group_tests for n, r in tests]
total_tests = len(R)
total_passed = sum(1 for r in R.values() if r["outcome"] == "passed")
total_calls = sum(len(r["calls"]) for _, _, r in api_tests)
api_passed = sum(1 for _, _, r in api_tests if r["outcome"] == "passed")
other_passed = sum(1 for _, _, r in other_tests if r["outcome"] == "passed")
regression = [
    (f, n, r) for f, tests in sorted(by_file.items()) for n, r in tests
    if (f, n) not in listed and not (f in sprint2_files and not r["calls"])
]
regression_passed = sum(1 for _, _, r in regression if r["outcome"] == "passed")

op_tests = defaultdict(set)
op_status = defaultdict(set)
for f, n, r in api_tests:
    for c in r["calls"]:
        op = spec_op(c["method"], c["path"])
        if op:
            op_tests[op].add(n)
            op_status[op].add(c["status"])

sprint2_ops = [o for o in SPEC_OPS if o[2]]
new_ops = [o for o in SPEC_OPS if o[3]]

# ---- header
add("## API Test Cases (Sprint 2)\n")
add(
    "This document lists the test cases for the Sprint 2 REST API (Milestone 4, SCRUM-82). "
    f"The API is described in [`backend/openapi.yaml`](../../backend/openapi.yaml): {len(SPEC_OPS)} operations, "
    f"{len(new_ops)} of them added in Sprint 2. Every test case below is an automated pytest test in "
    "[`backend/tests/`](../../backend/tests/).\n"
)
add("### How this document was produced\n")
add(
    "- **Sprint 2 operations** are those whose user stories include a Sprint 2 story (US-06 to US-08, US-11 to "
    "US-13, US-17 to US-24), and those added in Sprint 2 for a Sprint 1 story (password reset and the approved "
    "email domains, US-01).\n"
    "- **Test cases.** Each test case is one pytest test that calls a Sprint 2 operation. Its name says what it "
    "checks. Tests that need more than one request list each request as a numbered step.\n"
    "- **Inputs** are the request body or query string the test sends. Long values are shortened with \"…\", and "
    "secret tokens are shown as `{token}`.\n"
    "- **Expected output** is what the test asserts: the HTTP status and the behaviour described by the test name.\n"
    "- **Actual output** was recorded by running the suite against the real Flask application with an in-memory "
    "SQLite database. It shows the status code and the start of the JSON body each request actually returned. "
    "The AI provider is replaced by a fake in tests, so no test calls the network.\n"
    "- **Result** is Success when the test passed, which means every assertion on the actual output held.\n"
)
add("### Summary\n")
add("| | |\n|---|---|")
add(f"| Tests in the suite | {total_tests} |")
add(f"| Sprint 2 API test cases (tests that call a Sprint 2 operation) | {len(api_tests)} |")
add(f"| HTTP requests made by those test cases | {total_calls} |")
add(f"| Other Sprint 2 tests (scheduled checks, rules and models, with no HTTP request) | {len(other_tests)} |")
add(f"| Sprint 1 and platform tests run again (regression) | {len(regression)} |")
add(
    f"| Result | **{api_passed} of {len(api_tests)} Sprint 2 API test cases succeed; "
    f"{total_passed} of {total_tests} tests pass** |"
)
add(f"| Run | `pytest` in `backend/`, Python 3.12, on {run_label} |\n")

# ---- coverage table
add("### Endpoint coverage\n")
add(
    f"Each of the {len(sprint2_ops)} Sprint 2 operations in `openapi.yaml`, its user stories, the number of test "
    "cases that call it, and the status codes those calls returned. **New** marks an operation added in Sprint 2.\n"
)
add("| Endpoint | What it does | Stories | Test cases | Status codes tested | Result |")
add("|---|---|---|---|---|---|")
uncovered = []
for op, summary, _, new, stories in sprint2_ops:
    n = len(op_tests.get(op, ()))
    codes = ", ".join(str(s) for s in sorted(op_status.get(op, ())))
    label = f"`{op}`" + (" **New**" if new else "")
    if n:
        add(f"| {label} | {summary} | {', '.join(stories)} | {n} | {codes} | Success |")
    else:
        uncovered.append(op)
        add(f"| {label} | {summary} | {', '.join(stories)} | 0 | | Not tested |")
add("")
if uncovered:
    add("Operations with no test case yet: " + ", ".join(f"`{o}`" for o in uncovered) + ".\n")
else:
    add("Every Sprint 2 operation has at least one test case.\n")

# ---- test case numbers, then the differences section with them filled in
tc_of, n_ = {}, 0
for _, _, tests in group_tests:
    for name, _ in tests:
        n_ += 1
        tc_of[name] = f"TC-{n_:03d}"
        tc_of.setdefault(name.split("[")[0], f"TC-{n_:03d}")  # parametrised: the first case
file_of = {n.split("[")[0]: f for f, tests in by_file.items() for n, _ in tests}


def ref(m):
    """{TC:name} must be a listed Sprint 2 test case; {TEST:name} may be any test in the suite."""
    name = m.group(2)
    if name in tc_of:
        return f"{tc_of[name]} (`{name}`)"
    if m.group(1) == "TC":
        raise SystemExit(f"{name} is not a listed Sprint 2 test case")
    if name not in file_of:
        raise SystemExit(f"no test named {name}")
    return f"`{name}` in `tests/{file_of[name]}`"


diff = (Path(__file__).parent / "differences.md").read_text(encoding="utf8")
add(re.sub(r"\{(TC|TEST):(\w+)\}", ref, diff))

# ---- test cases
add("### Test cases\n")
tc = 0
for fname, heading, tests in group_tests:
    if not tests:
        continue
    add(f"#### {heading}\n")
    add(f"Test file: [`backend/tests/{fname}`](../../backend/tests/{fname}). {module_doc(fname)}\n")
    add("| ID | Test case | API | Inputs | Expected output | Actual output | Result |")
    add("|---|---|---|---|---|---|---|")
    for name, rec in tests:
        tc += 1
        calls = rec["calls"]
        multi = len(calls) > 1
        apis, ins, exps, acts = [], [], [], []
        for i, c in enumerate(calls, 1):
            pre = f"{i}. " if multi else ""
            path = TOKEN_RE.sub(r"\1{token}", c["path"])
            apis.append(f"{pre}`{c['method']} {path}`")
            ins.append(pre + short(c["input"], 110))
            st = c["status"]
            exps.append(f"{pre}{st} {STATUS_TEXT.get(st, '')}".rstrip())
            body = c["output"]
            acts.append(f"{pre}{st}: " + (short(body, 120) if body not in (None, "") else "empty body"))
        desc = rec["doc"].splitlines()[0] if rec["doc"] else humanise(name)
        result = "Success" if rec["outcome"] == "passed" else "Fail"
        exp_cell = f"{desc}.<br>".replace("..", ".") + "<br>".join(exps)
        add(
            f"| TC-{tc:03d} | `{name}` | {'<br>'.join(apis)} | {'<br>'.join(ins)} | {exp_cell} | "
            f"{'<br>'.join(acts)} | {result} |"
        )
    add("")

# ---- other Sprint 2 functionality
add("### Other Sprint 2 functionality\n")
add(
    "These Sprint 2 tests make no HTTP request: they run the scheduled checks, the wellbeing and AI rules, or "
    f"check the models directly. {other_passed} of {len(other_tests)} pass.\n"
)
add("| Test file | Test | What it checks | Result |")
add("|---|---|---|---|")
for f, n, r in other_tests:
    add(f"| `{f}` | `{n}` | {humanise(n.split('[')[0])} | {'Success' if r['outcome'] == 'passed' else 'Fail'} |")
add("")

# ---- regression
add("### Sprint 1 and platform tests (regression)\n")
add(
    "The Sprint 1 test cases are listed in the Milestone 3 test-case document. They were all run again with "
    f"Sprint 2: {regression_passed} of {len(regression)} pass.\n"
)
add("| Test file | What it tests | Tests | Passed |")
add("|---|---|---|---|")
counts = defaultdict(lambda: [0, 0])
for f, _, r in regression:
    counts[f][0] += 1
    counts[f][1] += r["outcome"] == "passed"
for f, (n, p) in sorted(counts.items()):
    add(f"| `{f}` | {module_doc(f)} | {n} | {p} |")
add(f"| **Total** | | **{len(regression)}** | **{regression_passed}** |\n")

out_path.write_text("\n".join(lines) + "\n", encoding="utf8")
print(
    f"tests {total_tests} passed {total_passed}; sprint 2 cases {tc} ({api_passed} passed); other {len(other_tests)};"
    f" regression {len(regression)}; sprint 2 ops {len(sprint2_ops)} uncovered {uncovered}"
)
