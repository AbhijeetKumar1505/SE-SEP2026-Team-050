"""SCRUM-191: the email outbox of the hosted demo (MAIL_OUTBOX) and flask send-emails.

Render's free plan blocks SMTP, so the hosted API saves emails in the email_outbox table and GitHub
Actions sends them. These tests cover saving, sending, retrying, giving up and waking the sender.
"""

import json
import smtplib
import socket
import threading
import time
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import pytest
from flask_mail import Connection

from app.extensions import db, mail
from app.models import utcnow
from app.notifications import outbox
from app.notifications import services as notifications
from app.notifications.models import FAILED, QUEUED, SENT, Notification, OutboxEmail
from app.notifications.templates import TEMPLATES, Template
from app.seed import DEMO_EMAILS
from tests.test_checks import plan

ADDRESS = "asha@ds.study.iitm.ac.in"


@pytest.fixture
def greeting(monkeypatch):
    monkeypatch.setitem(TEMPLATES, "greeting", Template(subject="Hello {name}", body="Your problem is {status}."))
    return "greeting"


@pytest.fixture
def outbox_mode(app):
    app.config["MAIL_OUTBOX"] = True


@pytest.fixture
def github(app, monkeypatch):
    """Dispatch configured, with GitHub's API replaced by a recorder, and the background thread run at once."""
    app.config.update(EMAIL_DISPATCH_REPO="team/repo", EMAIL_DISPATCH_TOKEN="github-token")
    calls = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def urlopen(request, timeout):
        calls.append(request)
        return Response()

    class RunNow:
        def __init__(self, target, args, daemon):
            self.target, self.args = target, args

        def start(self):
            self.target(*self.args)

    monkeypatch.setattr(outbox.urllib.request, "urlopen", urlopen)
    monkeypatch.setattr(outbox, "threading", SimpleNamespace(Thread=RunNow))
    return calls


class FakeSmtpServer:
    """A minimal SMTP server on localhost, in a thread: enough of the protocol for smtplib to send.

    silent=True accepts the connection and never answers, like a port a firewall swallows.
    """

    def __init__(self, *, silent=False):
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        self.silent = silent
        self.messages = []
        self.thread = threading.Thread(target=self.serve, daemon=True)
        self.thread.start()

    def serve(self):
        connection, _ = self.listener.accept()
        connection.settimeout(10)
        with connection, connection.makefile("rb") as reader:
            if self.silent:
                reader.read()  # until the client gives up and closes the connection
                return

            def reply(line):
                connection.sendall(f"{line}\r\n".encode())

            reply("220 fake ESMTP")
            lines = None  # the message being received, after DATA
            for raw in reader:
                line = raw.decode().rstrip("\r\n")
                if lines is not None:
                    if line == ".":
                        self.messages.append("\n".join(lines))
                        lines = None
                        reply("250 OK")
                    else:
                        lines.append(line)
                elif line[:4].upper() == "DATA":
                    lines = []
                    reply("354 End data with <CR><LF>.<CR><LF>")
                elif line[:4].upper() == "QUIT":
                    reply("221 Bye")
                    return
                else:  # EHLO, MAIL FROM, RCPT TO
                    reply("250 OK")


def use_mail_server(app, monkeypatch, port):
    """Send through the SMTP server on this port, as the hosted run does, instead of suppressing emails."""
    state = app.extensions["mail"]
    for name, value in {"server": "127.0.0.1", "port": port, "use_tls": False, "suppress": False}.items():
        monkeypatch.setattr(state, name, value)


def queue(user, greeting, **context):
    notice = notifications.notify(user, greeting, link="/student", name="Asha", status="Closed", **context)
    db.session.commit()
    return notice


def send_emails(app, *args):
    result = app.test_cli_runner().invoke(args=["send-emails", *args])
    db.session.expire_all()  # the command used its own session
    return result


def counts(output):
    return dict(line.rsplit(": ", 1) for line in output.splitlines())


# Saving: with MAIL_OUTBOX the API sends nothing itself


def test_notify_saves_the_email_with_the_change_and_sends_nothing(app, outbox_mode, student_user, greeting):
    with mail.record_messages() as sent:
        notice = queue(student_user, greeting)

    assert sent == []
    [email] = db.session.query(OutboxEmail).all()
    assert (email.notification_id, email.recipient, email.subject, email.attempts) == (
        notice.id,
        student_user.email,
        "Hello Asha",
        0,
    )
    assert email.body == "Your problem is Closed.\n\nOpen it on the platform: http://localhost:5173/student"
    assert db.session.get(Notification, notice.id).status == QUEUED


def test_send_email_saves_the_link_until_it_is_sent(app, outbox_mode, greeting):
    notifications.send_email(ADDRESS, greeting, link="/verify-email/abc", name="Asha", status="x")
    db.session.commit()

    [email] = db.session.query(OutboxEmail).all()
    assert email.notification_id is None
    assert email.body.endswith("Open this link: http://localhost:5173/verify-email/abc")


def test_a_rolled_back_change_leaves_nothing_in_the_outbox(app, outbox_mode, student_user, greeting, github):
    notifications.notify(student_user, greeting, name="Asha", status="Withdrawn")
    db.session.rollback()
    db.session.commit()

    assert db.session.query(OutboxEmail).count() == 0
    assert github == []  # nor wakes the sender


def test_without_the_outbox_emails_still_go_at_the_commit(app, student_user, greeting, github):
    with mail.record_messages() as sent:
        queue(student_user, greeting)

    assert len(sent) == 1
    assert db.session.query(OutboxEmail).count() == 0
    assert github == []


# Waking the sender on GitHub


def test_the_commit_asks_github_to_run_the_sender_once(app, outbox_mode, student_user, mentor_user, greeting, github):
    notifications.notify(student_user, greeting, name="Asha", status="x")
    notifications.notify(mentor_user, greeting, name="Rahul", status="x")
    db.session.commit()

    [request] = github
    assert request.full_url == "https://api.github.com/repos/team/repo/actions/workflows/send-emails.yml/dispatches"
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {"ref": "main"}
    assert request.get_header("Authorization") == "Bearer github-token"

    db.session.commit()  # a later commit with no new email does not ask again
    assert len(github) == 1


def test_without_a_token_the_hourly_run_sends_them(app, outbox_mode, student_user, greeting, github):
    app.config["EMAIL_DISPATCH_TOKEN"] = ""
    queue(student_user, greeting)
    assert github == []
    assert db.session.query(OutboxEmail).count() == 1


def test_github_failing_does_not_fail_the_change(app, outbox_mode, student_user, greeting, github, monkeypatch, caplog):
    def refuse(request, timeout):
        raise outbox.urllib.error.HTTPError(request.full_url, 401, "Unauthorized", {}, None)

    monkeypatch.setattr(outbox.urllib.request, "urlopen", refuse)
    notice = queue(student_user, greeting)

    assert db.session.get(Notification, notice.id) is not None
    assert db.session.query(OutboxEmail).count() == 1
    assert "Could not ask GitHub to send the queued emails (HTTP Error 401: Unauthorized)" in caplog.text
    assert "github-token" not in caplog.text


# flask send-emails


def test_the_command_sends_the_queued_emails_and_deletes_them(app, outbox_mode, student_user, greeting):
    notice = queue(student_user, greeting)
    notifications.send_email(ADDRESS, greeting, link="/reset-password/abc", name="Asha", status="x")
    db.session.commit()

    with mail.record_messages() as sent:
        result = send_emails(app)

    assert result.exit_code == 0, result.output
    assert counts(result.output) == {
        "sent": "2",
        "not sent, seeded demo accounts": "0",
        "failed, tried again next run": "0",
        "given up": "0",
        "still queued": "0",
    }
    assert [(m.recipients, m.subject) for m in sent] == [
        ([student_user.email], "Hello Asha"),
        ([ADDRESS], "Hello Asha"),
    ]
    assert sent[0].body.endswith("Open it on the platform: http://localhost:5173/student")
    assert db.session.query(OutboxEmail).count() == 0  # the reset link is no longer stored
    saved = db.session.get(Notification, notice.id)
    assert saved.status == SENT
    assert saved.sent_at is not None


def test_an_empty_outbox_never_connects_to_the_mail_server(app, monkeypatch):
    monkeypatch.setattr(mail, "connect", lambda: pytest.fail("connected with nothing to send"))
    result = send_emails(app)
    assert result.exit_code == 0, result.output
    assert counts(result.output)["sent"] == "0"


def test_the_command_sends_at_most_the_limit(app, outbox_mode, student_user, greeting):
    for _ in range(3):
        queue(student_user, greeting)
    result = send_emails(app, "--limit", "2")
    assert (counts(result.output)["sent"], counts(result.output)["still queued"]) == ("2", "1")


def test_seeded_demo_accounts_are_never_emailed(app, outbox_mode, make_user, greeting):
    demo = make_user("student", email=sorted(DEMO_EMAILS)[0])
    notice = queue(demo, greeting)

    with mail.record_messages() as sent:
        result = send_emails(app)

    assert sent == []
    assert counts(result.output)["not sent, seeded demo accounts"] == "1"
    assert db.session.query(OutboxEmail).count() == 0
    assert db.session.get(Notification, notice.id).status == SENT  # like MAIL_SUPPRESS_SEND: dealt with


def test_a_refused_email_is_tried_again_and_given_up_after_five_tries(
    app, outbox_mode, student_user, greeting, monkeypatch, caplog
):
    def refuse(self, message):
        raise smtplib.SMTPRecipientsRefused({message.recipients[0]: (550, b"No such user")})

    monkeypatch.setattr(Connection, "send", refuse)
    notice = queue(student_user, greeting)

    for attempt in range(1, outbox.MAX_ATTEMPTS):
        result = send_emails(app)
        assert result.exit_code == 0, result.output
        assert counts(result.output)["failed, tried again next run"] == "1"
        assert db.session.query(OutboxEmail).one().attempts == attempt
        assert db.session.get(Notification, notice.id).status == QUEUED

    result = send_emails(app)
    assert counts(result.output)["given up"] == "1"
    assert db.session.query(OutboxEmail).count() == 0
    assert db.session.get(Notification, notice.id).status == FAILED
    assert "SMTPRecipientsRefused" in caplog.text
    assert student_user.email not in caplog.text  # the public GitHub log shows no addresses


def test_one_refused_email_does_not_hold_up_the_others(
    app, outbox_mode, student_user, mentor_user, greeting, monkeypatch
):
    real_send = Connection.send

    def refuse_the_student(self, message):
        if message.recipients == [student_user.email]:
            raise smtplib.SMTPRecipientsRefused({student_user.email: (550, b"No such user")})
        return real_send(self, message)

    monkeypatch.setattr(Connection, "send", refuse_the_student)
    queue(student_user, greeting)
    queue(mentor_user, greeting)

    with mail.record_messages() as sent:
        result = send_emails(app)

    assert [m.recipients for m in sent] == [[mentor_user.email]]
    assert (counts(result.output)["sent"], counts(result.output)["failed, tried again next run"]) == ("1", "1")


@pytest.mark.parametrize("where", ["login", "sending"])
def test_a_mail_server_problem_stops_the_run_and_keeps_the_emails(
    app, outbox_mode, student_user, greeting, monkeypatch, where
):
    def broken(self, *args):
        if where == "login":
            raise smtplib.SMTPAuthenticationError(535, b"Username and Password not accepted")
        raise smtplib.SMTPServerDisconnected("Connection unexpectedly closed")

    monkeypatch.setattr(Connection, "__enter__" if where == "login" else "send", broken)
    notice = queue(student_user, greeting)
    queue(student_user, greeting)

    result = send_emails(app)

    assert result.exit_code == 1
    assert "The emails stay queued for the next run." in result.output
    assert [e.attempts for e in db.session.query(OutboxEmail)] == [0, 0]  # not the emails' fault
    assert db.session.get(Notification, notice.id).status == QUEUED


def test_an_email_older_than_a_day_is_given_up_unsent(app, outbox_mode, student_user, greeting):
    notice = queue(student_user, greeting)
    db.session.query(OutboxEmail).one().created_at = utcnow() - outbox.MAX_AGE - timedelta(minutes=1)
    db.session.commit()

    with mail.record_messages() as sent:
        result = send_emails(app)

    assert sent == []
    assert counts(result.output)["given up"] == "1"
    assert db.session.get(Notification, notice.id).status == FAILED


def test_the_mail_server_gets_a_timeout_and_the_default_comes_back(
    app, outbox_mode, student_user, greeting, monkeypatch
):
    seen = []
    monkeypatch.setattr(Connection, "send", lambda self, message: seen.append(socket.getdefaulttimeout()))
    queue(student_user, greeting)

    send_emails(app)

    assert seen == [outbox.SMTP_TIMEOUT_SECONDS]
    assert socket.getdefaulttimeout() is None


def test_emails_go_out_over_one_smtp_connection(app, outbox_mode, student_user, mentor_user, greeting, monkeypatch):
    server = FakeSmtpServer()
    use_mail_server(app, monkeypatch, server.port)
    queue(student_user, greeting)
    queue(mentor_user, greeting)

    sent = outbox.send_queued_emails()
    server.thread.join(timeout=10)  # ends when the sender says QUIT

    assert not server.thread.is_alive()
    assert sent["sent"] == 2
    assert len(server.messages) == 2  # both on the one connection the server accepted
    assert all("Subject: Hello Asha" in message for message in server.messages)
    assert db.session.query(OutboxEmail).count() == 0


def test_a_mail_server_that_never_answers_stops_the_run_after_the_timeout(
    app, outbox_mode, student_user, greeting, monkeypatch
):
    server = FakeSmtpServer(silent=True)
    use_mail_server(app, monkeypatch, server.port)
    monkeypatch.setattr(outbox, "SMTP_TIMEOUT_SECONDS", 1)
    queue(student_user, greeting)

    started = time.monotonic()
    with pytest.raises(outbox.MailServerError, match="Could not connect to the mail server") as error:
        outbox.send_queued_emails()

    assert "timed out" in str(error.value.__cause__)
    assert time.monotonic() - started < 5  # Flask-Mail alone would wait for ever
    assert db.session.query(OutboxEmail).one().attempts == 0
    server.thread.join(timeout=10)


def test_reminders_from_the_scheduled_checks_go_through_the_outbox(app, outbox_mode, sample_mentorship):
    plan(sample_mentorship, datetime.now(UTC) + timedelta(hours=3))
    assert app.test_cli_runner().invoke(args=["run-checks", "--only", "session_reminders"]).exit_code == 0
    db.session.expire_all()
    assert db.session.query(OutboxEmail).count() == 2  # the student and the mentor

    with mail.record_messages() as sent:
        result = send_emails(app)

    assert counts(result.output)["sent"] == "2"
    assert {m.subject for m in sent} == {e.subject for e in db.session.query(Notification)}
