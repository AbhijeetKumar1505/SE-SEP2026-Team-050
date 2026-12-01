"""US-21 / US-01: IIC's timing windows, default mentor capacity and approved email domains (C4)."""

from datetime import timedelta

import pytest

from app.audit.models import AuditLog
from app.auth.models import IIC, MENTOR, STUDENT
from app.extensions import db
from app.mentors.models import Mentor
from app.monitoring import escalations
from app.settings.models import EmailDomain, TimingWindow
from app.settings.services import approved_domain

TIMING = "/api/settings/timing"
DOMAINS = "/api/settings/domains"
DEFAULTS = {
    "accept_hours": 72,
    "reminder_hours": 48,
    "first_session_days": 10,
    "inactive_days": 14,
    "reassign_days": 7,
    "feedback_days": 14,
    "feedback_overdue_days": 7,
    "default_capacity": 1,
}


def hours(rule):
    return db.session.query(TimingWindow).filter_by(rule_name=rule).one().hours


# Who can use them


@pytest.mark.parametrize("role", [STUDENT, MENTOR])
def test_only_iic_sees_or_changes_the_settings(client, login_as, role):
    for method, path, body in (
        ("get", TIMING, None),
        ("put", TIMING, DEFAULTS),
        ("get", DOMAINS, None),
        ("post", DOMAINS, {"domain": "es.study.iitm.ac.in"}),
        ("delete", f"{DOMAINS}/ds.study.iitm.ac.in", None),
    ):
        call = getattr(client, method)
        assert call(path, json=body).status_code == 401
        assert call(path, json=body, headers=login_as(role)).status_code == 403
    assert client.get(TIMING, headers=login_as(IIC)).status_code == 200


# Timing windows and default capacity


def test_the_design_defaults_until_iic_changes_them(iic_client):
    assert iic_client.get(TIMING).get_json() == DEFAULTS


def test_iic_changes_the_windows_and_the_checks_use_them(iic_client, iic_user):
    changed = {**DEFAULTS, "accept_hours": 96, "inactive_days": 10, "default_capacity": 2}
    response = iic_client.put(TIMING, json=changed)
    assert response.status_code == 200
    assert response.get_json() == changed
    assert iic_client.get(TIMING).get_json() == changed
    assert hours("assignment_response") == 96
    assert hours("session_inactive") == 240
    assert escalations._hours("session_inactive", escalations.INACTIVE_HOURS) == timedelta(days=10)

    entry = db.session.query(AuditLog).filter_by(action="update_timing_windows").one()
    assert entry.actor_user_id == iic_user.id
    assert entry.details == "accept_hours 72 → 96; inactive_days 14 → 10; default_capacity 1 → 2."


def test_the_monitoring_view_shows_the_new_windows(iic_client):
    iic_client.put(TIMING, json={**DEFAULTS, "reassign_days": 3})
    assert iic_client.get("/api/monitoring").get_json()["settings"]["reassign_days"] == 3


def test_saving_the_same_values_logs_nothing(iic_client):
    assert iic_client.put(TIMING, json=DEFAULTS).get_json() == DEFAULTS
    assert db.session.query(AuditLog).filter_by(action="update_timing_windows").count() == 0


def test_a_disabled_or_missing_window_is_set_and_enabled(iic_client):
    db.session.query(TimingWindow).filter_by(rule_name="session_inactive").one().enabled = False
    db.session.delete(db.session.query(TimingWindow).filter_by(rule_name="feedback_overdue").one())
    db.session.commit()
    iic_client.put(TIMING, json={**DEFAULTS, "inactive_days": 20, "feedback_overdue_days": 5})
    window = db.session.query(TimingWindow).filter_by(rule_name="session_inactive").one()
    assert (window.hours, window.enabled) == (480, True)
    assert hours("feedback_overdue") == 120


@pytest.mark.parametrize(
    ("changes", "field", "message"),
    [
        ({"accept_hours": 0}, "accept_hours", "Enter 1 to 720 hours."),
        ({"accept_hours": 721}, "accept_hours", "Enter 1 to 720 hours."),
        ({"inactive_days": 91}, "inactive_days", "Enter 1 to 90 days."),
        ({"inactive_days": 1.5}, "inactive_days", "Not a valid integer."),
        ({"default_capacity": 21}, "default_capacity", "Enter 1 to 20 students."),
        ({"reminder_hours": 72}, "reminder_hours", "Remind the mentor before the response window ends."),
    ],
)
def test_the_values_are_checked(iic_client, changes, field, message):
    response = iic_client.put(TIMING, json={**DEFAULTS, **changes})
    assert response.status_code == 422
    assert response.get_json()["errors"]["json"] == {field: [message]}
    assert iic_client.get(TIMING).get_json() == DEFAULTS


def test_every_value_is_needed(iic_client):
    values = dict(DEFAULTS)
    del values["feedback_days"]
    response = iic_client.put(TIMING, json=values)
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) == {"feedback_days"}


def test_a_window_set_in_hours_shows_as_part_days(iic_client):
    db.session.query(TimingWindow).filter_by(rule_name="session_inactive").one().hours = 36
    db.session.commit()
    assert iic_client.get(TIMING).get_json()["inactive_days"] == 1.5


def test_a_new_mentor_starts_with_the_default_capacity(iic_client, sample_mentor):
    iic_client.put(TIMING, json={**DEFAULTS, "default_capacity": 3})
    response = iic_client.post("/api/mentors", json={"name": "New Mentor", "email": "new.mentor@example.com"})
    assert response.status_code == 201, response.get_json()
    assert db.session.get(Mentor, response.get_json()["id"]).capacity == 3
    db.session.refresh(sample_mentor)
    assert sample_mentor.capacity == 2  # current mentors keep theirs


# Approved email domains


def test_iic_lists_the_domains_with_their_accounts(iic_client, student_user):
    assert iic_client.get(DOMAINS).get_json() == [{"domain": "ds.study.iitm.ac.in", "users": 2}]  # IIC and student


def test_iic_approves_a_domain(iic_client, iic_user):
    response = iic_client.post(DOMAINS, json={"domain": "  ES.Study.IITM.ac.in "})
    assert response.status_code == 201
    assert response.get_json() == {"domain": "es.study.iitm.ac.in", "users": 0}
    assert approved_domain("new.student@es.study.iitm.ac.in") is not None
    assert [d["domain"] for d in iic_client.get(DOMAINS).get_json()] == ["ds.study.iitm.ac.in", "es.study.iitm.ac.in"]
    entry = db.session.query(AuditLog).filter_by(action="approve_email_domain").one()
    assert (entry.actor_user_id, entry.details) == (iic_user.id, "Approved es.study.iitm.ac.in.")


@pytest.mark.parametrize("domain", ["", "localhost", "not a domain", "bad_domain.com", "x" * 250 + ".com"])
def test_a_domain_must_look_like_one(iic_client, domain):
    response = iic_client.post(DOMAINS, json={"domain": domain})
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) == {"domain"}


def test_an_approved_domain_cannot_be_added_twice(iic_client):
    response = iic_client.post(DOMAINS, json={"domain": "ds.study.iitm.ac.in"})
    assert response.status_code == 409
    assert response.get_json()["message"] == "ds.study.iitm.ac.in is already approved."


def test_iic_removes_a_domain_and_its_accounts_keep_working(iic_client, student_user):
    iic_client.post(DOMAINS, json={"domain": "es.study.iitm.ac.in"})
    response = iic_client.delete(f"{DOMAINS}/ds.study.iitm.ac.in")
    assert response.status_code == 204
    assert approved_domain("someone.new@ds.study.iitm.ac.in") is None  # no new sign-ups
    assert db.session.query(EmailDomain).filter_by(domain="ds.study.iitm.ac.in").one().enabled is False
    assert student_user.email_domain_id is not None
    assert iic_client.get("/api/auth/me").status_code == 200  # an account on it still works
    assert [d["domain"] for d in iic_client.get(DOMAINS).get_json()] == ["es.study.iitm.ac.in"]
    assert db.session.query(AuditLog).filter_by(action="remove_email_domain").count() == 1


def test_a_removed_domain_can_be_approved_again(iic_client):
    iic_client.post(DOMAINS, json={"domain": "es.study.iitm.ac.in"})
    iic_client.delete(f"{DOMAINS}/ds.study.iitm.ac.in")
    assert iic_client.post(DOMAINS, json={"domain": "ds.study.iitm.ac.in"}).status_code == 201
    assert db.session.query(EmailDomain).filter_by(domain="ds.study.iitm.ac.in").count() == 1


def test_the_last_approved_domain_stays(iic_client):
    response = iic_client.delete(f"{DOMAINS}/ds.study.iitm.ac.in")
    assert response.status_code == 409
    assert response.get_json()["message"] == "Keep at least one approved domain, or no student can sign up."


def test_removing_an_unknown_domain_gets_404(iic_client):
    assert iic_client.delete(f"{DOMAINS}/nowhere.example.com").status_code == 404
