"""US-24 (SCRUM-183): IIC's feedback review of a mentorship, the AI summary, the wellbeing check on a
student's feedback, and IIC's answer to the flag. No test calls the network."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from app.ai import wellbeing
from app.ai.provider import AIUnavailable
from app.ai.wellbeing import rule_check
from app.audit.models import AuditLog
from app.auth.models import LEADERSHIP, MENTOR, STUDENT
from app.extensions import db
from app.feedback.models import Feedback
from app.mentorships.services import end_by_iic
from app.monitoring import flags
from app.monitoring.models import MonitoringFlag
from app.notifications.models import Notification
from app.sessions.models import Session as MentoringSession

FEEDBACK = "/api/feedback"
WORRYING = "Sessions are useful. Honestly I feel completely overwhelmed and can't sleep before deadlines."
FINE = "We planned my portfolio and I finished the first project."


def review_url(mentorship_id):
    return f"/api/monitoring/mentorships/{mentorship_id}/review"


def summary_url(mentorship_id):
    return f"/api/ai/mentorships/{mentorship_id}/summary"


def resolve_url(mentorship_id):
    return f"/api/monitoring/mentorships/{mentorship_id}/wellbeing-flag/resolve"


def give_feedback(client, mentorship, comment=None, progress="some_progress"):
    body = {"mentorship_id": mentorship.id, "progress_status": progress, "comment": comment}
    response = client.post(FEEDBACK, json=body)
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def add_session(mentorship, when, *, status="held", confirmed_by=None, note=None, topic=None):
    session = MentoringSession(
        mentorship_id=mentorship.id,
        status=status,
        held_at=when if status == "held" else None,
        planned_at=when,
        duration_minutes=45,
        confirmed_by_user_id=confirmed_by.id if confirmed_by else None,
        private_note=note,
        topic_category=topic,
    )
    db.session.add(session)
    db.session.commit()
    return session


def get_review(iic_client, mentorship):
    response = iic_client.get(review_url(mentorship.id))
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def wellbeing_flags(mentorship):
    return db.session.query(MonitoringFlag).filter_by(mentorship_id=mentorship.id, flag_type=flags.WELLBEING).all()


# Who can use it


@pytest.mark.parametrize("role", [STUDENT, MENTOR, LEADERSHIP])
def test_only_iic_reviews_summarises_and_answers_flags(client, login_as, sample_mentorship, role):
    calls = [
        ("get", review_url(sample_mentorship.id), None),
        ("post", summary_url(sample_mentorship.id), None),
        ("post", resolve_url(sample_mentorship.id), {"outcome": "reviewed"}),
    ]
    for method, url, body in calls:
        assert getattr(client, method)(url, json=body).status_code == 401
        assert getattr(client, method)(url, json=body, headers=login_as(role)).status_code == 403


def test_an_unknown_mentorship_is_404(iic_client):
    assert iic_client.get(review_url(9999)).status_code == 404
    assert iic_client.post(summary_url(9999)).status_code == 404
    assert iic_client.post(resolve_url(9999), json={"outcome": "reviewed"}).status_code == 404


# The review


def test_the_review_shows_both_sides_and_session_dates_only(
    iic_client, student_client, mentor_client, sample_mentorship, student_user
):
    now = datetime.now(UTC)
    add_session(sample_mentorship, now - timedelta(days=9), confirmed_by=student_user, note="SECRET", topic="Resume")
    add_session(sample_mentorship, now + timedelta(days=3), status="planned")
    give_feedback(student_client, sample_mentorship, FINE)
    give_feedback(mentor_client, sample_mentorship, "Good progress on the portfolio.", progress="goal_met")

    body = get_review(iic_client, sample_mentorship)
    assert (body["id"], body["status"], body["student"], body["mentor"]) == (
        sample_mentorship.id,
        "active",
        "Sample Student",
        "Sample Mentor",
    )
    assert body["goal"] == sample_mentorship.goal
    assert [step["text"][:20] for step in body["steps"]] == ["Train baseline model", "Review code on Googl"]
    assert [(f["from"], f["progress"], f["comment"]) for f in body["feedback"]] == [
        ("Mentor", "goal_met", "Good progress on the portfolio."),
        ("Student", "some_progress", FINE),
    ]
    assert [(s["status"], s["duration"], s["confirmed"]) for s in body["sessions"]] == [
        ("planned", 45, False),
        ("held", 45, True),
    ]
    assert set(body["sessions"][0]) == {"id", "date", "duration", "status", "confirmed"}
    assert "SECRET" not in json.dumps(body) and "Resume" not in json.dumps(body)
    assert body["flag"] is None
    assert body["case_id"] is None
    assert {entry["action"] for entry in body["history"]} == {"submit_feedback"}


# The summary


def test_the_summary_is_the_models_with_the_feedback_count(
    iic_client, student_client, mentor_client, sample_mentorship, fake_ai
):
    give_feedback(student_client, sample_mentorship, FINE)
    give_feedback(mentor_client, sample_mentorship, "Steady progress.")
    fake = fake_ai('{"summary": "Both sides report some progress and agree on the plan."}')

    response = iic_client.post(summary_url(sample_mentorship.id))
    assert response.status_code == 200
    assert response.get_json() == {
        "summary": "Both sides report some progress and agree on the plan.",
        "feedback_count": 2,
    }
    assert len(fake.calls) == 1


def test_only_feedback_comments_and_session_dates_are_sent(
    iic_client, student_client, sample_mentorship, student_user, mentor_user, fake_ai
):
    held = datetime(2026, 11, 20, 10, 0, tzinfo=UTC)
    add_session(sample_mentorship, held, note="SECRET private note", topic="Resume review")
    comment = f"Thanks! Mail me at {student_user.email} or call 98765 43210."
    fake = fake_ai("no concern here: not JSON", '{"summary": "Fine."}')  # the first reply is the wellbeing check's
    give_feedback(student_client, sample_mentorship, comment)

    assert iic_client.post(summary_url(sample_mentorship.id)).status_code == 200
    sent = fake.calls[-1]["user"]
    assert "Thanks! Mail me at [email] or call [phone number]." in sent
    assert "student, some progress" in sent
    assert "2026-11-20, held" in sent
    for private in [
        student_user.email,
        mentor_user.email,
        "Sample Student",
        "Sample Mentor",
        "SECRET",
        "Resume review",
        sample_mentorship.goal,
    ]:
        assert private not in sent


@pytest.mark.parametrize("reply", [AIUnavailable("HTTP 429"), "not JSON", '{"summary": ""}'])
def test_no_summary_when_the_model_cannot_answer(iic_client, mentor_client, sample_mentorship, fake_ai, reply):
    give_feedback(mentor_client, sample_mentorship, "Steady progress.")
    fake_ai(reply)
    response = iic_client.post(summary_url(sample_mentorship.id))
    assert response.status_code == 503
    assert "feedback below is complete" in response.get_json()["message"]
    assert len(get_review(iic_client, sample_mentorship)["feedback"]) == 1  # the feedback still shows


def test_no_summary_without_a_provider(iic_client, mentor_client, sample_mentorship):
    give_feedback(mentor_client, sample_mentorship, "Steady progress.")
    assert iic_client.post(summary_url(sample_mentorship.id)).status_code == 503


def test_nothing_to_summarise_without_feedback(iic_client, sample_mentorship, fake_ai):
    fake = fake_ai('{"summary": "Nothing."}')
    assert iic_client.post(summary_url(sample_mentorship.id)).status_code == 409
    assert fake.calls == []


# The wellbeing check on a student's feedback


def test_the_rules_flag_a_worrying_comment_without_a_model(iic_client, student_client, sample_mentorship):
    feedback = give_feedback(student_client, sample_mentorship, WORRYING)

    flag = get_review(iic_client, sample_mentorship)["flag"]
    assert flag["feedback_id"] == feedback["id"]
    assert flag["quote"] == "Honestly I feel completely overwhelmed and can't sleep before deadlines."
    assert flag["why"] == "It mentions feeling overwhelmed, stressed or burnt out."
    assert (flag["source"], flag["status"], flag["resolved_at"]) == ("rules", "open", None)

    rows = iic_client.get("/api/monitoring").get_json()["rows"]
    assert rows[0]["id"] == sample_mentorship.id and rows[0]["flags"] == ["wellbeing"]
    assert iic_client.get("/api/monitoring", query_string={"flag": "wellbeing"}).get_json()["rows"] == rows
    entry = db.session.query(AuditLog).filter_by(action="raise_flag", entity_id=sample_mentorship.id).one()
    assert entry.actor_user_id is None
    assert entry.details == f"Wellbeing check (rule-based) flagged the student's feedback {feedback['id']}."
    assert WORRYING not in entry.details  # the comment stays out of the audit log


def test_the_models_flag_quotes_the_comment(iic_client, student_client, sample_mentorship, student_user, fake_ai):
    comment = f"I feel like I'm falling behind everyone and it's getting to me. Reach me at {student_user.email}."
    fake = fake_ai(
        '```json\n{"concern": true, "quote": "it\'s getting to me", "why": "The student sounds discouraged."}\n```'
    )
    give_feedback(student_client, sample_mentorship, comment)

    flag = get_review(iic_client, sample_mentorship)["flag"]
    assert (flag["quote"], flag["why"], flag["source"]) == (
        "it's getting to me",
        "The student sounds discouraged.",
        "model",
    )
    sent = fake.calls[0]["user"]
    assert "[email]" in sent and student_user.email not in sent
    assert "Sample Student" not in sent and "Sample Mentor" not in sent


def test_a_quote_not_in_the_comment_is_replaced_by_the_comment(iic_client, student_client, sample_mentorship, fake_ai):
    fake_ai('{"concern": true, "quote": "words the student never wrote", "why": "Sounds low."}')
    give_feedback(student_client, sample_mentorship, "Not a great month.")
    assert get_review(iic_client, sample_mentorship)["flag"]["quote"] == "Not a great month."


def test_the_model_can_clear_a_mild_keyword(student_client, sample_mentorship, fake_ai):
    fake_ai('{"concern": false}')
    give_feedback(student_client, sample_mentorship, "I was stressed about exams, but the plan helped a lot.")
    assert wellbeing_flags(sample_mentorship) == []


def test_self_harm_is_flagged_even_when_the_model_sees_no_concern(
    iic_client, student_client, sample_mentorship, fake_ai
):
    fake_ai('{"concern": false}')
    give_feedback(student_client, sample_mentorship, "Exams again. Some days I don't want to be here anymore.")
    flag = get_review(iic_client, sample_mentorship)["flag"]
    assert flag["quote"] == "Some days I don't want to be here anymore."
    assert (flag["why"], flag["source"]) == ("It mentions self-harm or not wanting to live.", "rules")


@pytest.mark.parametrize("reply", [AIUnavailable("timeout"), "not JSON", '{"concern": "maybe"}', '{"concern": true}'])
def test_the_rules_check_when_the_model_cannot(iic_client, student_client, sample_mentorship, fake_ai, reply):
    fake_ai(reply)
    give_feedback(student_client, sample_mentorship, WORRYING)
    assert get_review(iic_client, sample_mentorship)["flag"]["source"] == "rules"


def test_an_ordinary_comment_raises_nothing(student_client, sample_mentorship):
    give_feedback(student_client, sample_mentorship, FINE)
    assert wellbeing_flags(sample_mentorship) == []


def test_only_a_students_comment_is_checked(student_client, mentor_client, sample_mentorship, fake_ai):
    fake = fake_ai()
    give_feedback(mentor_client, sample_mentorship, WORRYING)
    give_feedback(student_client, sample_mentorship, None)
    assert fake.calls == []
    assert wellbeing_flags(sample_mentorship) == []


def test_a_newer_flagged_comment_moves_the_open_flag(iic_client, student_client, sample_mentorship):
    give_feedback(student_client, sample_mentorship, WORRYING)
    later = give_feedback(student_client, sample_mentorship, "I feel so isolated in this course.")
    assert len(wellbeing_flags(sample_mentorship)) == 1
    flag = get_review(iic_client, sample_mentorship)["flag"]
    assert (flag["feedback_id"], flag["why"]) == (later["id"], "It mentions feeling lonely or isolated.")


def test_a_failing_check_never_loses_the_feedback(student_client, sample_mentorship, monkeypatch):
    def broken(comment):
        raise RuntimeError("a bug")

    monkeypatch.setattr(wellbeing, "check", broken)
    give_feedback(student_client, sample_mentorship, WORRYING)
    assert db.session.query(Feedback).filter_by(mentorship_id=sample_mentorship.id).count() == 1
    assert wellbeing_flags(sample_mentorship) == []


def test_the_rules_quote_the_sentence_and_read_curly_apostrophes():
    assert rule_check("All good. I can’t cope with the workload!") == {
        "quote": "I can’t cope with the workload!",
        "why": "It mentions feeling overwhelmed, stressed or burnt out.",
        "serious": False,
    }
    assert rule_check("Feeling hopeless") == {
        "quote": "Feeling hopeless",
        "why": "It sounds hopeless.",
        "serious": True,
    }
    assert rule_check("Everyone would be better off without me.")["serious"] is True
    assert rule_check("Nothing seems worth it anymore.")["why"] == "It sounds hopeless."
    assert rule_check(FINE) is None
    assert rule_check("x" * 400 + " overwhelmed")["quote"].endswith("…")


# IIC's answer


@pytest.mark.parametrize("outcome", ["reviewed", "dismissed"])
def test_iic_answers_the_flag_and_nothing_else_changes(
    iic_client, student_client, sample_mentorship, iic_user, outcome
):
    give_feedback(student_client, sample_mentorship, WORRYING)
    notifications = db.session.query(Notification).count()

    response = iic_client.post(resolve_url(sample_mentorship.id), json={"outcome": outcome})
    assert response.status_code == 200
    assert response.get_json()["status"] == outcome
    assert response.get_json()["resolved_at"] is not None

    body = get_review(iic_client, sample_mentorship)
    assert body["flag"]["status"] == outcome
    assert body["status"] == "active"  # the mentorship is unchanged
    assert db.session.query(Notification).count() == notifications  # and nobody was contacted
    assert iic_client.get("/api/monitoring").get_json()["rows"][0]["flags"] == []
    answer = {"reviewed": "I'll follow up", "dismissed": "Not a concern"}[outcome]
    entry = db.session.query(AuditLog).filter_by(action="resolve_flag").one()
    assert (entry.actor_user_id, entry.details) == (iic_user.id, f"Wellbeing flag: {answer}.")
    assert any(e["action"] == "resolve_flag" for e in body["history"])


def test_answering_needs_an_open_flag_and_a_known_outcome(iic_client, student_client, sample_mentorship):
    assert iic_client.post(resolve_url(sample_mentorship.id), json={"outcome": "reviewed"}).status_code == 409
    give_feedback(student_client, sample_mentorship, WORRYING)
    response = iic_client.post(resolve_url(sample_mentorship.id), json={"outcome": "ignored"})
    assert response.status_code == 422
    assert "outcome" in response.get_json()["errors"]["json"]
    assert iic_client.post(resolve_url(sample_mentorship.id), json={"outcome": "dismissed"}).status_code == 200
    assert iic_client.post(resolve_url(sample_mentorship.id), json={"outcome": "dismissed"}).status_code == 409


def test_the_flag_stays_open_when_the_mentorship_ends(iic_client, student_client, sample_mentorship, iic_user):
    give_feedback(student_client, sample_mentorship, WORRYING)
    flags.raise_flag(sample_mentorship, flags.INACTIVE, now=datetime.now(UTC), rule="session_inactive")
    end_by_iic(sample_mentorship, reason="case", details="Ended after a case.", actor=iic_user)
    db.session.commit()

    assert {(f.flag_type, f.status) for f in sample_mentorship.monitoring_flags} == {
        ("inactive", "resolved"),
        ("wellbeing", "active"),
    }
    rows = iic_client.get("/api/monitoring").get_json()["rows"]
    assert [(row["id"], row["flags"]) for row in rows] == [(sample_mentorship.id, ["wellbeing"])]
    assert iic_client.post(resolve_url(sample_mentorship.id), json={"outcome": "reviewed"}).status_code == 200
    assert iic_client.get("/api/monitoring").get_json()["rows"] == []


# IIC only: the flag and the student's comment never reach the participants (SCRUM-185)


def test_the_flag_and_the_comment_are_shown_to_iic_only(
    iic_client, student_client, mentor_client, sample_mentorship, fake_ai
):
    fake_ai('{"concern": true, "quote": "I feel completely overwhelmed", "why": "The student sounds overwhelmed."}')
    give_feedback(student_client, sample_mentorship, WORRYING)
    assert get_review(iic_client, sample_mentorship)["flag"]["status"] == "open"
    mid = sample_mentorship.id

    # Neither participant is told, and neither page mentions the check or what it said.
    for viewer, path in [
        (student_client, "/api/mentorships/me"),
        (student_client, f"/api/mentorships/{mid}"),
        (student_client, "/api/notifications"),
        (mentor_client, f"/api/mentorships/{mid}"),
        (mentor_client, f"/api/mentors/mentorships/{mid}"),
        (mentor_client, "/api/mentors/me/dashboard"),
        (mentor_client, "/api/notifications"),
    ]:
        response = viewer.get(path)
        assert response.status_code == 200, path
        text = response.get_data(as_text=True).lower()
        assert "wellbeing" not in text and "sounds overwhelmed" not in text, path

    # The mentor never sees the student's comment (US-08: feedback is for IIC).
    for path in (f"/api/mentorships/{mid}", f"/api/mentors/mentorships/{mid}", "/api/mentors/me/dashboard"):
        assert "completely overwhelmed" not in mentor_client.get(path).get_data(as_text=True), path

    # Only IIC's views carry the flag.
    assert iic_client.get("/api/monitoring").get_json()["rows"][0]["flags"] == ["wellbeing"]
    for viewer in (student_client, mentor_client):
        assert viewer.get("/api/monitoring").status_code == 403
        assert viewer.get(review_url(mid)).status_code == 403


def test_feedback_response_does_not_wait_for_the_wellbeing_check(tmp_path, monkeypatch):
    import threading

    from app import create_app
    from app.auth import services as auth_services
    from app.auth.tokens import issue_token
    from app.config import TestingConfig
    from app.mentors.models import Mentor
    from app.mentorships.models import Mentorship
    from app.monitoring import review
    from app.problems.models import Problem
    from app.students.models import Student

    monkeypatch.setattr(TestingConfig, "SQLALCHEMY_DATABASE_URI", f"sqlite:///{tmp_path / 'feedback.db'}")
    async_app = create_app("testing")
    async_app.config["ASYNC_WELLBEING_CHECK"] = True

    started = threading.Event()
    release = threading.Event()
    threads = []

    class SlowProvider:
        def complete(self, system, user, *, max_tokens=400):
            started.set()
            assert release.wait(timeout=5)
            return '{"concern": true, "quote": "overwhelmed", "why": "Stressed."}'

    real_schedule = review.schedule_wellbeing_check

    def capture_thread(feedback):
        thread = real_schedule(feedback)
        if thread is not None:
            threads.append(thread)
        return thread

    monkeypatch.setattr(review, "schedule_wellbeing_check", capture_thread)

    with async_app.app_context():
        db.create_all()
        auth_services.ensure_roles()
        try:
            student_user = auth_services.create_user(
                "s-async@ds.study.iitm.ac.in", password="pw-123456", roles=[STUDENT], verified=True
            )
            mentor_user = auth_services.create_user(
                "m-async@example.com", password="pw-123456", roles=[MENTOR], verified=True
            )
            student = Student(user_id=student_user.id, student_number="24F0009999", name="Async Student")
            mentor = Mentor(user_id=mentor_user.id, name="Async Mentor", verification_status="active", capacity=2)
            db.session.add_all([student, mentor])
            db.session.flush()
            problem = Problem(student=student, title="Async test", description="x" * 40, status="mentor_assigned")
            db.session.add(problem)
            db.session.flush()
            mentorship = Mentorship(problem=problem, mentor=mentor, status="active")
            db.session.add(mentorship)
            db.session.commit()
            token, _ = issue_token(student_user)
            mentorship_id = mentorship.id
            async_app.extensions["ai_provider"] = SlowProvider()

            response = async_app.test_client().post(
                FEEDBACK,
                json={"mentorship_id": mentorship_id, "progress_status": "some_progress", "comment": WORRYING},
                headers={"Authorization": f"Bearer {token}"},
            )
            assert response.status_code == 201
            assert started.wait(timeout=2)
            assert not release.is_set()  # response already returned before the slow AI call finished
            assert len(threads) == 1

            release.set()
            threads[0].join(timeout=5)
            db.session.expire_all()
            flag = (
                db.session.query(MonitoringFlag).filter_by(mentorship_id=mentorship_id, flag_type=flags.WELLBEING).one()
            )
            assert (flag.status, flag.source) == ("active", "model")
        finally:
            release.set()
            for t in threads:
                t.join(timeout=2)
            db.session.remove()
            db.drop_all()
