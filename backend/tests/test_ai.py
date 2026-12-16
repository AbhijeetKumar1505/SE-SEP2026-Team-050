"""SCRUM-173 (the AI module), SCRUM-177 (problem coach, tests for SCRUM-179), SCRUM-180 (mentor fit
notes, tests for SCRUM-182), SCRUM-189 (likely challenges in the fit notes) and SCRUM-190 (suggested
next steps). No test calls the network."""

import io
import json
import urllib.error
from datetime import UTC, datetime, timedelta

import pytest

from app.ai import provider as ai_provider
from app.ai.coach import MAX_HINTS, MAX_TAGS, rule_coach
from app.ai.fit import CHALLENGE_MAX, MAX_CHALLENGES, NOTE_MAX
from app.ai.provider import AIUnavailable, OpenRouterProvider, get_provider
from app.ai.services import ask, parse_json, redact
from app.ai.steps import MAX_STEPS, NO_GOAL, STEP_MAX
from app.audit.models import AuditLog
from app.auth.models import IIC, LEADERSHIP, MENTOR, STUDENT
from app.extensions import db
from app.mentors.models import ACTIVE, Mentor
from app.problems.models import Problem
from app.sessions.models import Session as MentoringSession
from app.settings.models import TopicTag

COACH = "/api/ai/problem-coach"
CLEAR = (
    "I finished the Python and SQL courses and want to become a data engineer. Over the next 6 months I "
    "want to learn Airflow and Spark and build one pipeline project, and I'd like help choosing what to "
    "learn first."
)


# The provider


def test_tests_never_have_a_real_provider(app):
    assert app.config["OPENROUTER_API_KEY"] == ""
    assert get_provider() is None


def test_openrouter_is_used_when_a_key_and_model_are_set(app):
    app.config.update(OPENROUTER_API_KEY="sk-test", OPENROUTER_MODEL="some/model:free", AI_TIMEOUT_SECONDS=5)
    provider = get_provider()
    assert isinstance(provider, OpenRouterProvider)
    assert (provider.model, provider.timeout) == ("some/model:free", 5)
    app.config.update(OPENROUTER_MODEL="")
    assert get_provider() is None


class Reply(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_openrouter_sends_a_chat_completion_and_reads_the_reply(monkeypatch):
    sent = {}

    def urlopen(request, timeout):
        sent.update(
            url=request.full_url, headers=dict(request.header_items()), body=json.loads(request.data), timeout=timeout
        )
        return Reply(json.dumps({"choices": [{"message": {"content": "hello"}}]}).encode())

    monkeypatch.setattr(ai_provider.urllib.request, "urlopen", urlopen)
    reply = OpenRouterProvider("sk-test", "some/model:free", 7).complete("system text", "user text", max_tokens=50)
    assert reply == "hello"
    assert sent["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert sent["headers"]["Authorization"] == "Bearer sk-test"
    assert sent["timeout"] == 7
    assert sent["body"]["model"] == "some/model:free"
    assert sent["body"]["max_tokens"] == 50
    assert sent["body"]["reasoning"] == {"enabled": False}
    assert sent["body"]["messages"] == [
        {"role": "system", "content": "system text"},
        {"role": "user", "content": "user text"},
    ]


@pytest.mark.parametrize(
    "failure",
    [
        urllib.error.HTTPError("u", 429, "Too Many Requests", {}, None),
        urllib.error.URLError("no network"),
        TimeoutError(),
        Reply(b"not json"),
        Reply(json.dumps({"choices": []}).encode()),
        Reply(json.dumps({"choices": [{"message": {"content": "  "}}]}).encode()),
    ],
)
def test_openrouter_failures_become_ai_unavailable(monkeypatch, failure):
    def urlopen(request, timeout):
        if isinstance(failure, Exception):
            raise failure
        return failure

    monkeypatch.setattr(ai_provider.urllib.request, "urlopen", urlopen)
    with pytest.raises(AIUnavailable):
        OpenRouterProvider("sk-test", "m", 1).complete("s", "u")


# Asking, and falling back


def test_ask_returns_the_models_answer(app, fake_ai):
    fake_ai('Sure: {"answer": 42}')
    assert ask("s", "u", parse=parse_json, fallback=lambda: {"answer": 0}) == ({"answer": 42}, "model")


@pytest.mark.parametrize("reply", [AIUnavailable("HTTP 429"), "no json here", "[1, 2]", '{"broken": '])
def test_ask_falls_back_to_the_rules(app, fake_ai, reply):
    fake_ai(reply)
    assert ask("s", "u", parse=parse_json, fallback=lambda: {"answer": 0}) == ({"answer": 0}, "rules")


def test_without_a_provider_the_rules_answer(app):
    assert ask("s", "u", parse=parse_json, fallback=lambda: "rules answer") == ("rules answer", "rules")


def test_personal_details_are_removed_before_sending():
    text = "Mail me at asha.v@ds.study.iitm.ac.in or call +91 98765 43210; my roll is 23f1002345. Python, 2026."
    assert redact(text) == "Mail me at [email] or call [phone number]; my roll is [roll number]. Python, 2026."


# The problem coach (US-22)


def test_only_students_use_the_coach(client, login_as):
    assert client.post(COACH, json={"description": CLEAR}).status_code == 401
    for role in (MENTOR, IIC):
        assert client.post(COACH, json={"description": CLEAR}, headers=login_as(role)).status_code == 403


def test_the_coach_uses_the_models_tags_and_hints(student_client, fake_ai):
    fake = fake_ai(
        '```json\n{"tags": ["data engineering", "Python programming", "Not a real tag", "Data engineering"], '
        '"hints": ["  Name the company type you want to join.  ", ""]}\n```'
    )
    response = student_client.post(COACH, json={"description": CLEAR})
    assert response.status_code == 200
    assert response.get_json() == {
        "tags": ["Data engineering", "Python programming"],  # known tags only, as named in the list, once each
        "hints": ["Name the company type you want to join."],
        "source": "model",
    }
    [call] = fake.calls
    assert "- Data engineering" in call["user"]
    assert call["user"].endswith(CLEAR)


def test_only_the_description_is_sent_with_personal_details_removed(
    student_client, student_user, sample_student, fake_ai
):
    fake = fake_ai('{"tags": [], "hints": []}')
    description = f"{CLEAR} Roll {sample_student.student_number}, email {student_user.email}, phone +91 98765 43210."
    student_client.post(COACH, json={"description": description})
    [call] = fake.calls
    sent = call["user"] + call["system"]
    assert "Roll [roll number], email [email], phone [phone number]." in call["user"]
    for private in (
        student_user.email,
        sample_student.name,
        sample_student.student_number,
        str(sample_student.cgpa),
        "+91 98765 43210",
    ):
        assert private not in sent


def test_retired_tags_are_never_suggested(student_client, fake_ai):
    db.session.query(TopicTag).filter_by(name="Data engineering").one().retired = True
    db.session.commit()
    fake = fake_ai('{"tags": ["Data engineering", "Python programming"], "hints": []}')
    assert student_client.post(COACH, json={"description": CLEAR}).get_json()["tags"] == ["Python programming"]
    assert "- Data engineering" not in fake.calls[0]["user"]

    fake_ai(AIUnavailable("rate limit"))
    fallback = student_client.post(COACH, json={"description": CLEAR}).get_json()
    assert fallback["source"] == "rules"
    assert "Data engineering" not in fallback["tags"]
    assert "Python programming" in fallback["tags"]


def test_at_most_five_tags_and_four_short_hints_are_returned(student_client, fake_ai):
    names = [t.name for t in db.session.query(TopicTag).filter_by(retired=False).limit(8)]
    hints = [f"Hint {i}: " + ("a" * 250) for i in range(6)]
    fake_ai(json.dumps({"tags": names, "hints": hints}))
    body = student_client.post(COACH, json={"description": CLEAR}).get_json()
    assert len(body["tags"]) == MAX_TAGS
    assert len(body["hints"]) == MAX_HINTS
    assert all(len(hint) <= 200 for hint in body["hints"])


def test_coach_never_modifies_existing_or_new_problems(student_client, sample_problem, fake_ai):
    before_description = sample_problem.description
    before_tags = [tag.name for tag in sample_problem.tags]
    before_count = db.session.query(Problem).count()
    fake_ai('{"tags": ["Data engineering"], "hints": ["Add a timeframe."]}')

    response = student_client.post(COACH, json={"description": CLEAR})
    assert response.status_code == 200
    assert db.session.query(Problem).count() == before_count
    db.session.refresh(sample_problem)
    assert sample_problem.description == before_description
    assert [tag.name for tag in sample_problem.tags] == before_tags


@pytest.mark.parametrize("reply", [AIUnavailable("timeout"), '{"tags": "Data engineering", "hints": []}'])
def test_the_rules_answer_when_the_model_cannot(student_client, fake_ai, reply):
    fake_ai(reply)
    body = student_client.post(COACH, json={"description": CLEAR}).get_json()
    assert body["source"] == "rules"
    assert body["tags"] == ["SQL and database design", "Python programming", "Data engineering"]
    assert body["hints"] == []  # it names a role, a timeframe and what was learned


def test_the_rules_ask_for_what_is_missing():
    tags = ["Finding internships", "Python programming"]
    result = rule_coach("I need an internship.", tags)
    assert result["tags"] == ["Finding internships"]
    assert result["hints"] == [
        "Name the role or field you're aiming for.",
        'Add a timeframe, for example "over the next 6 months".',
        "Say what you've already tried or learned, so your mentor can start from there.",
        "Add a little more detail. Mentors help most with a specific problem.",
    ]


@pytest.mark.parametrize("description", ["", "   ", "x" * 1001])
def test_the_description_is_checked(student_client, description):
    response = student_client.post(COACH, json={"description": description})
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) == {"description"}


# Mentor fit notes (US-23, SCRUM-180; tests for SCRUM-182)

FIT = "/api/ai/mentor-fit"
FIT_TAGS = ["Computer vision", "Finding internships"]
GUIDANCE = "Weekly check-ins and code reviews."


def topic_tags(*names):
    return [db.session.query(TopicTag).filter_by(name=name).one() for name in names]


@pytest.fixture
def fit_problem(sample_problem):
    sample_problem.tags = topic_tags(*FIT_TAGS)
    sample_problem.guidance_preferences = GUIDANCE
    db.session.commit()
    return sample_problem


@pytest.fixture
def make_fit_mentor(make_user):
    def make(name, tag_names, style=None):
        user = make_user(MENTOR)
        mentor = Mentor(
            user_id=user.id,
            name=name,
            verification_status=ACTIVE,
            capacity=2,
            available=True,
            mentoring_style=style,
            tags=topic_tags(*tag_names),
        )
        db.session.add(mentor)
        db.session.commit()
        return mentor

    return make


@pytest.fixture
def fit_mentors(make_fit_mentor):
    """Both cover Computer vision; only the first covers Finding internships and states a style."""
    return (
        make_fit_mentor("Asha Rao", FIT_TAGS, "Hands-on code reviews every week."),
        make_fit_mentor("Vikram Iyer", ["Computer vision", "Job search strategy"]),
    )


def ask_fit(client, problem, mentors):
    return client.post(FIT, json={"problem_id": problem.id, "mentor_ids": [m.id for m in mentors]})


def test_only_iic_gets_fit_notes(client, login_as, fit_problem, fit_mentors):
    body = {"problem_id": fit_problem.id, "mentor_ids": [fit_mentors[0].id]}
    assert client.post(FIT, json=body).status_code == 401
    for role in (STUDENT, MENTOR):
        assert client.post(FIT, json=body, headers=login_as(role)).status_code == 403


CHALLENGES = ["Building practical depth in Computer vision", "Standing out in applications and interviews"]
BOTH_COVERED = (
    "Likely challenges it covers: building practical depth in Computer vision; standing out in applications "
    "and interviews."
)


def test_the_rules_explain_each_mentor_without_a_model(iic_client, fit_problem, fit_mentors):
    first, second = fit_mentors
    response = ask_fit(iic_client, fit_problem, fit_mentors)
    assert response.status_code == 200
    assert response.get_json() == {
        "challenges": CHALLENGES,
        "notes": {
            str(first.id): (
                f"Covers Computer vision and Finding internships. {BOTH_COVERED} Mentoring style: Hands-on code "
                "reviews every week. The student prefers: Weekly check-ins and code reviews."
            ),
            # Job search strategy is in the same group as Finding internships, so it covers that challenge.
            str(second.id): (
                f"Covers Computer vision. Doesn't cover Finding internships. {BOTH_COVERED} No mentoring style "
                "recorded to compare with the student's guidance preference."
            ),
        },
        "source": "rules",
    }


def test_the_rules_without_a_guidance_preference_or_shared_tags(iic_client, fit_problem, make_fit_mentor):
    fit_problem.guidance_preferences = None
    db.session.commit()
    styled = make_fit_mentor("Styled", ["Job search strategy"], "Mock interviews")
    plain = make_fit_mentor("Plain", [])
    notes = ask_fit(iic_client, fit_problem, [styled, plain]).get_json()["notes"]
    assert notes[str(styled.id)] == (
        "Covers none of the problem's topic tags. Doesn't cover Computer vision and Finding internships. "
        "Likely challenges it covers: standing out in applications and interviews. Likely challenges it "
        "doesn't cover: building practical depth in Computer vision. Mentoring style: Mock interviews. "
        "The student gave no guidance preference."
    )
    assert notes[str(plain.id)] == (
        "Covers none of the problem's topic tags. Doesn't cover Computer vision and Finding internships. "
        "Likely challenges it doesn't cover: building practical depth in Computer vision; standing out in "
        "applications and interviews."
    )


def test_the_rules_name_a_challenge_for_each_group_of_tags(iic_client, fit_problem, fit_mentors):
    fit_problem.tags = topic_tags("Python programming", "SQL and database design", "Choosing electives")
    db.session.commit()
    body = ask_fit(iic_client, fit_problem, fit_mentors).get_json()
    assert body["challenges"] == [
        "Keeping up with demanding coursework",
        "Building practical depth in Python programming",  # one challenge for each skill
        "Building practical depth in SQL and database design",
    ]
    assert (
        "Likely challenges it doesn't cover: keeping up with demanding coursework; building"
        in (body["notes"][str(fit_mentors[0].id)])
    )


def test_a_skill_challenge_needs_that_very_skill(iic_client, fit_problem, make_fit_mentor):
    fit_problem.tags = topic_tags("Data structures and algorithms (DSA)", "SQL and database design")
    db.session.commit()
    sql_only = make_fit_mentor("Sql Only", ["SQL and database design", "Python programming"])
    note = ask_fit(iic_client, fit_problem, [sql_only]).get_json()["notes"][str(sql_only.id)]
    assert (
        "Likely challenges it covers: building practical depth in SQL and database design. Likely challenges it "
        "doesn't cover: building practical depth in Data structures and algorithms (DSA)."
    ) in note


def test_the_models_note_keys_may_vary_a_little(iic_client, fit_problem, fit_mentors, fake_ai):
    first, second = fit_mentors
    fake_ai('{"challenges": ["A"], "notes": {"mentor 2": "Second.", " Mentor #1 ": "First."}}')
    assert ask_fit(iic_client, fit_problem, fit_mentors).get_json()["notes"] == {
        str(first.id): "First.",
        str(second.id): "Second.",
    }
    fake_ai('{"challenges": ["A"], "notes": {"1": "First.", "2": "Second."}}')
    assert ask_fit(iic_client, fit_problem, fit_mentors).get_json()["source"] == "model"


def test_the_models_notes_come_back_by_mentor_id(iic_client, fit_problem, fit_mentors, fake_ai):
    first, second = fit_mentors
    second.headline = "Vision engineer at a robotics start-up"
    second.experience = ["Internship at TCS (3 months)", "  "]
    db.session.commit()
    fake = fake_ai(
        '{"challenges": ["Getting a first internship"], "notes": {"Mentor 1": "  Covers one tag.  ", '
        '"Mentor 2": "Covers both.", "Mentor 3": "Not asked about."}}'
    )
    response = ask_fit(iic_client, fit_problem, [second, first])  # the page's order, kept as given
    assert response.get_json() == {
        "challenges": ["Getting a first internship"],
        "notes": {str(second.id): "Covers one tag.", str(first.id): "Covers both."},
        "source": "model",
    }
    [call] = fake.calls
    assert (
        "Mentor 1\n- Topic tags: Computer vision, Job search strategy\n- Mentoring style: not stated\n"
        "- Headline: Vision engineer at a robotics start-up\n- Experience: Internship at TCS (3 months)"
    ) in call["user"]
    assert "Mentor 2\n- Topic tags: Computer vision, Finding internships" in call["user"]
    assert "- Headline: none\n- Experience: none listed" in call["user"]
    assert f"Student's guidance preference: {GUIDANCE}" in call["user"]
    assert "challenges the student is likely to meet" in call["system"]


def test_the_models_challenges_are_tidied(iic_client, fit_problem, fit_mentors, fake_ai):
    challenges = ["  Getting   noticed ", "getting noticed", 42, "", *(f"Challenge {n}" for n in range(6)), "x" * 500]
    fake_ai(json.dumps({"challenges": challenges, "notes": {"Mentor 1": "One.", "Mentor 2": "Two."}}))
    body = ask_fit(iic_client, fit_problem, fit_mentors).get_json()
    assert body["source"] == "model"
    assert body["challenges"] == ["Getting noticed", "Challenge 0", "Challenge 1", "Challenge 2", "Challenge 3"]
    assert len(body["challenges"]) == MAX_CHALLENGES

    fake_ai(json.dumps({"challenges": ["x" * 500], "notes": {"Mentor 1": "One.", "Mentor 2": "Two."}}))
    assert ask_fit(iic_client, fit_problem, fit_mentors).get_json()["challenges"] == ["x" * CHALLENGE_MAX]


def test_the_prompts_labels_never_reach_the_page(iic_client, fit_problem, fit_mentors, fake_ai):
    first, second = fit_mentors
    fake_ai(
        '{"challenges": ["Getting noticed"], "notes": {"Mentor 1": "Mentor 1 covers Computer vision, unlike '
        'Mentor 2.", "Mentor 2": "Covers both, and Mentor 2\'s style fits."}}'
    )
    notes = ask_fit(iic_client, fit_problem, fit_mentors).get_json()["notes"]
    assert notes == {
        str(first.id): "This mentor covers Computer vision, unlike another mentor.",
        str(second.id): "Covers both, and this mentor's style fits.",
    }


def test_only_tags_guidance_and_the_mentors_profiles_are_sent(
    iic_client, fit_problem, fit_mentors, student_user, sample_student, fake_ai
):
    fit_problem.guidance_preferences = f"Weekly calls. Reach me at {student_user.email} or +91 98765 43210."
    fit_mentors[0].mentoring_style = f"Hands-on reviews; ping {fit_mentors[0].user.email} or 98765 43210."
    fit_mentors[0].headline = f"Engineer, mail {fit_mentors[0].user.email}"
    fit_mentors[0].experience = ["Mentored 21f1000001 at TCS"]
    db.session.commit()
    fake = fake_ai('{"notes": {}}')
    ask_fit(iic_client, fit_problem, fit_mentors)
    [call] = fake.calls
    sent = call["system"] + call["user"]
    assert "Weekly calls. Reach me at [email] or [phone number]." in sent
    assert "Hands-on reviews; ping [email] or [phone number]." in sent
    assert "- Headline: Engineer, mail [email]\n- Experience: Mentored [roll number] at TCS" in sent
    for private in [
        student_user.email,
        sample_student.name,
        sample_student.student_number,
        str(sample_student.cgpa),
        fit_problem.description,
        fit_problem.desired_outcome,
        *(m.name for m in fit_mentors),
        *(m.user.email for m in fit_mentors),
    ]:
        assert private not in sent


def test_the_ranking_is_never_changed(iic_client, fit_problem, fit_mentors, fake_ai):
    before = iic_client.get(f"/api/matching/problems/{fit_problem.id}/recommendations").get_json()
    fake_ai('{"challenges": ["Choosing"], "notes": {"Mentor 1": "Pick this one first.", "Mentor 2": "Skip."}}')
    assert ask_fit(iic_client, fit_problem, list(reversed(fit_mentors))).get_json()["source"] == "model"
    assert iic_client.get(f"/api/matching/problems/{fit_problem.id}/recommendations").get_json() == before

    fake_ai(AIUnavailable("HTTP 429"))
    fallback = ask_fit(iic_client, fit_problem, fit_mentors)
    assert fallback.status_code == 200
    assert fallback.get_json()["source"] == "rules"
    assert iic_client.get(f"/api/matching/problems/{fit_problem.id}/recommendations").get_json() == before


@pytest.mark.parametrize(
    "reply",
    [
        AIUnavailable("HTTP 429"),
        '{"challenges": ["A"], "notes": {"Mentor 1": "Only one note."}}',
        '{"challenges": ["A"], "notes": {"Mentor 1": "One.", "Mentor 2": "   "}}',
        '{"challenges": ["A"], "notes": {"Mentor 1": "One.", "Mentor 2": 123}}',
        '{"challenges": ["A"], "notes": ["One.", "Two."]}',
        '{"notes": {"Mentor 1": "One.", "Mentor 2": "Two."}}',
        '{"challenges": [], "notes": {"Mentor 1": "One.", "Mentor 2": "Two."}}',
        '{"challenges": "A", "notes": {"Mentor 1": "One.", "Mentor 2": "Two."}}',
        '{"challenges": [" ", 7], "notes": {"Mentor 1": "One.", "Mentor 2": "Two."}}',
        "{}",
        "No JSON at all",
    ],
)
def test_the_rules_write_the_notes_when_the_model_cannot(iic_client, fit_problem, fit_mentors, fake_ai, reply):
    fake_ai(reply)
    body = ask_fit(iic_client, fit_problem, fit_mentors).get_json()
    assert body["source"] == "rules"
    assert body["challenges"] == CHALLENGES
    assert set(body["notes"]) == {str(m.id) for m in fit_mentors}


def test_each_mentor_once_and_notes_kept_short(iic_client, fit_problem, fit_mentors, fake_ai):
    first, _ = fit_mentors
    fake = fake_ai(json.dumps({"challenges": ["A"], "notes": {"Mentor 1": "x" * 1000}}))
    response = iic_client.post(FIT, json={"problem_id": fit_problem.id, "mentor_ids": [first.id, first.id]})
    assert response.get_json()["notes"] == {str(first.id): "x" * NOTE_MAX}
    assert "Mentor 2" not in fake.calls[0]["user"]


def test_unknown_or_assigned_problems_and_unknown_mentors(iic_client, fit_problem, fit_mentors):
    assert iic_client.post(FIT, json={"problem_id": 99999, "mentor_ids": [fit_mentors[0].id]}).status_code == 404
    response = iic_client.post(FIT, json={"problem_id": fit_problem.id, "mentor_ids": [fit_mentors[0].id, 99999]})
    assert response.status_code == 422
    assert response.get_json()["errors"]["json"] == {"mentor_ids": ["No mentor with ID 99999."]}
    fit_problem.status = "mentor_assigned"
    db.session.commit()
    assert ask_fit(iic_client, fit_problem, fit_mentors).status_code == 409


@pytest.mark.parametrize(
    "body",
    [
        {"problem_id": 1, "mentor_ids": []},
        {"problem_id": 1, "mentor_ids": list(range(1, 12))},
        {"problem_id": 1, "mentor_ids": ["4"]},
        {"problem_id": "1", "mentor_ids": [4]},
        {"mentor_ids": [4]},
    ],
)
def test_the_request_is_checked(iic_client, body):
    assert iic_client.post(FIT, json=body).status_code == 422


# Suggested next steps (SCRUM-190, US-06)

RULE_STEPS = [
    "Pick a small project that uses Computer vision, and agree its scope with your mentor.",
    "Shortlist five openings to apply for, and ask your mentor to review your resume for them.",
    "Agree on a date for your next session.",
    "Note what you've finished since your last session, to share at the next one.",
]


def steps_url(mentorship):
    return f"/api/ai/mentorships/{mentorship.id}/next-steps"


@pytest.fixture
def steps_mentorship(sample_mentorship):
    """Active, with a goal and two open steps from the fixture: "Train baseline model," and
    "Review code on Google Meet."."""
    sample_mentorship.problem.tags = topic_tags("Computer vision", "Finding internships")
    db.session.commit()
    return sample_mentorship


def test_only_the_mentorships_student_and_mentor_can_ask(
    client, login_as, steps_mentorship, student_client, mentor_client
):
    url = steps_url(steps_mentorship)
    assert client.post(url).status_code == 401
    for role in (IIC, LEADERSHIP):
        assert client.post(url, headers=login_as(role)).status_code == 403
    for role in (STUDENT, MENTOR):  # someone else's mentorship
        assert client.post(url, headers=login_as(role)).status_code == 403
    assert student_client.post(url).status_code == 200
    assert mentor_client.post(url).status_code == 200
    assert student_client.post("/api/ai/mentorships/9999/next-steps").status_code == 404


def test_an_ended_mentorship_gets_no_suggestions(student_client, steps_mentorship):
    steps_mentorship.status = "ended_by_iic"
    db.session.commit()
    assert student_client.post(steps_url(steps_mentorship)).status_code == 409


def test_the_rules_suggest_steps_from_the_problems_tags(student_client, steps_mentorship):
    assert student_client.post(steps_url(steps_mentorship)).get_json() == {"steps": RULE_STEPS, "source": "rules"}


def test_the_rules_ask_for_a_goal_and_skip_steps_already_on_the_list(student_client, steps_mentorship):
    steps_mentorship.goal = "  "
    db.session.commit()
    added = student_client.post(
        f"/api/mentorships/{steps_mentorship.id}/steps", json={"text": "agree on a date for your  next session"}
    )
    assert added.status_code in (200, 201)

    steps = student_client.post(steps_url(steps_mentorship)).get_json()["steps"]
    assert steps[0] == NO_GOAL
    assert RULE_STEPS[2] not in steps
    assert len(steps) == MAX_STEPS


def test_suggesting_saves_nothing(student_client, steps_mentorship, fake_ai):
    url = f"/api/mentorships/{steps_mentorship.id}/steps"
    before, audit_entries = student_client.get(url).get_json(), db.session.query(AuditLog).count()
    fake_ai('{"steps": ["Read two papers on object detection."]}')
    assert student_client.post(steps_url(steps_mentorship)).get_json()["source"] == "model"
    assert student_client.get(url).get_json() == before
    assert db.session.query(AuditLog).count() == audit_entries


def test_the_models_steps_are_tidied(mentor_client, steps_mentorship, fake_ai):
    reply = [
        "  Read   two papers on YOLO. ",
        "read two papers on yolo",
        "Train baseline model,",  # already on the list
        "review code on google meet",  # already on the list, in other words' case
        5,
        "",
        "x" * 500,
        "Step 3",
        "Step 4",
    ]
    fake_ai(json.dumps({"steps": reply}))
    assert mentor_client.post(steps_url(steps_mentorship)).get_json() == {
        "steps": ["Read two papers on YOLO.", "x" * STEP_MAX, "Step 3", "Step 4"],
        "source": "model",
    }


@pytest.mark.parametrize(
    "reply",
    [
        AIUnavailable("HTTP 429"),
        '{"steps": []}',
        '{"steps": ["Train baseline model,", "Review code on Google Meet"]}',
        '{"steps": "Read a paper."}',
        '{"steps": [1, 2]}',
        "No JSON at all",
    ],
)
def test_the_rules_answer_when_the_model_cannot_or_only_repeats_the_list(
    student_client, steps_mentorship, fake_ai, reply
):
    fake_ai(reply)
    assert student_client.post(steps_url(steps_mentorship)).get_json() == {"steps": RULE_STEPS, "source": "rules"}


def test_only_the_goal_problem_and_steps_are_sent(
    student_client, steps_mentorship, sample_student, sample_mentor, student_user, mentor_user, fake_ai
):
    steps_mentorship.goal = f"Finish the detector project; mail {student_user.email}"
    steps_mentorship.problem.description = (
        f"I'm {sample_student.student_number}. Need help with object detection. Reach me on +91 98765 43210."
    )
    db.session.add(
        MentoringSession(
            mentorship_id=steps_mentorship.id,
            status="held",
            held_at=datetime.now(UTC) - timedelta(days=1),
            duration_minutes=45,
            topic_category="Portfolio walkthrough",
            private_note="Talked about the exam results.",
        )
    )
    db.session.commit()
    assert student_client.post(f"/api/mentorships/{steps_mentorship.id}/steps/step-1/toggle").status_code == 200
    fake = fake_ai('{"steps": ["Read two papers on object detection."]}')

    student_client.post(steps_url(steps_mentorship))

    [call] = fake.calls
    sent = call["system"] + call["user"]
    assert "Goal of the mentorship: Finish the detector project; mail [email]" in sent
    assert "Problem topic tags: Computer vision, Finding internships" in sent
    assert "The student's problem: I'm [roll number]. Need help with object detection. Reach me on [phone number]." in (
        sent
    )
    assert "The outcome the student wants: Clarity on YOLO vs Faster-RCNN." in sent
    assert "- [done] Train baseline model,\n- [open] Review code on Google Meet." in sent
    for private in [
        student_user.email,
        mentor_user.email,
        sample_student.name,
        sample_student.student_number,
        sample_mentor.name,
        "Portfolio walkthrough",
        "exam results",
    ]:
        assert private not in sent
