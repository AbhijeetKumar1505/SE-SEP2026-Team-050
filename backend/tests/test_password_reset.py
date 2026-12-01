"""SCRUM-172: resetting a forgotten password with a one-hour emailed link (C1)."""

import re
from datetime import timedelta

import pytest

from app.audit.models import AuditLog
from app.auth.models import IIC, MENTOR, RESET_PASSWORD, STUDENT, EmailVerification
from app.extensions import db, mail
from app.models import utcnow

from .conftest import PASSWORD

REQUEST = "/api/auth/password-reset"
NEW_PASSWORD = "a-brand-new-password"


def ask(client, email):
    with mail.record_messages() as outbox:
        response = client.post(REQUEST, json={"email": email})
    assert response.status_code == 204
    return outbox


def token_for(client, user):
    [email] = ask(client, user.email)
    return re.search(r"/reset-password/(\S+)$", email.body).group(1)


def reset(client, token, password=NEW_PASSWORD):
    return client.post(f"{REQUEST}/{token}", json={"password": password})


def login(client, user, password):
    return client.post("/api/auth/login", json={"email": user.email, "password": password})


# Asking for a link


@pytest.mark.parametrize("role", [STUDENT, MENTOR, IIC])
def test_anyone_who_can_log_in_gets_a_one_hour_link(client, make_user, role):
    user = make_user(role)
    [email] = ask(client, f"  {user.email.upper()} ")
    assert email.recipients == [user.email]
    assert email.subject == "Reset your IITM BS Mentoring password"
    assert "It works once, for one hour." in email.body
    assert re.search(r"Open this link: http://localhost:5173/reset-password/\S+$", email.body)
    link = db.session.query(EmailVerification).filter_by(user_id=user.id, purpose=RESET_PASSWORD).one()
    assert (
        timedelta(minutes=59)
        < link.expires_at.replace(tzinfo=None) - utcnow().replace(tzinfo=None)
        <= timedelta(hours=1)
    )


def test_the_answer_is_the_same_for_an_unknown_email(client):
    assert ask(client, "nobody@ds.study.iitm.ac.in") == []


def test_accounts_that_cannot_log_in_yet_get_no_link(client, make_user):
    unverified = make_user(STUDENT, verified=False)  # uses the sign-up link instead
    no_password = make_user(MENTOR)
    no_password.password_hash = None  # a mentor who has not activated their account
    db.session.commit()
    assert ask(client, unverified.email) == []
    assert ask(client, no_password.email) == []


def test_the_email_must_look_like_one(client):
    response = client.post(REQUEST, json={"email": "not-an-email"})
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) == {"email"}


# Using the link


def test_the_link_sets_a_new_password(client, make_user):
    user = make_user(STUDENT)
    token = token_for(client, user)
    with mail.record_messages() as outbox:
        response = reset(client, token)
    assert response.status_code == 204
    assert login(client, user, NEW_PASSWORD).status_code == 200
    assert login(client, user, PASSWORD).status_code == 401
    [notice] = outbox
    assert notice.subject == "Your IITM BS Mentoring password was changed"
    assert notice.body.endswith("Open this link: http://localhost:5173/forgot-password")
    entry = db.session.query(AuditLog).filter_by(action="reset_password").one()
    assert (entry.entity_type, entry.entity_id, entry.actor_user_id) == ("user", user.id, user.id)


def test_a_link_works_once(client, make_user):
    token = token_for(client, make_user(STUDENT))
    assert reset(client, token).status_code == 204
    response = reset(client, token, "yet-another-password")
    assert response.status_code == 410
    assert response.get_json()["message"] == "This link has already been used. Ask for a new one if you need to."


def test_a_link_expires_after_an_hour(client, make_user):
    user = make_user(STUDENT)
    token = token_for(client, user)
    link = db.session.query(EmailVerification).filter_by(user_id=user.id, purpose=RESET_PASSWORD).one()
    link.expires_at = utcnow() - timedelta(seconds=1)
    db.session.commit()
    response = reset(client, token)
    assert response.status_code == 410
    assert response.get_json()["message"] == "This link has expired. Ask for a new one."
    assert login(client, user, PASSWORD).status_code == 200


def test_a_new_link_replaces_the_old_one(client, make_user):
    user = make_user(STUDENT)
    old = token_for(client, user)
    new = token_for(client, user)
    assert reset(client, old).status_code == 404
    assert reset(client, new).status_code == 204


def test_an_unknown_link_gets_404(client):
    response = reset(client, "not-a-real-token")
    assert response.status_code == 404
    assert response.get_json()["message"].startswith("This link is not valid.")


def test_a_reset_link_cannot_verify_an_email_or_activate_a_mentor(client, make_user):
    user = make_user(MENTOR)
    token = token_for(client, user)
    assert client.post("/api/auth/verify-email", json={"token": token}).status_code == 404
    assert client.get(f"/api/mentors/activation/{token}").status_code == 404


@pytest.mark.parametrize("password", ["short", "x" * 129])
def test_the_new_password_follows_the_rules(client, make_user, password):
    user = make_user(STUDENT)
    token = token_for(client, user)
    response = reset(client, token, password)
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) == {"password"}
    assert reset(client, token).status_code == 204  # a refused password does not use the link up
