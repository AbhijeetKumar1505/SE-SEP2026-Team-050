"""The email outbox of the hosted demo (MAIL_OUTBOX): emails saved with the change, sent later.

Render's free plan blocks outgoing SMTP, so the hosted API does not send email itself. notify() and
send_email() save each email in the email_outbox table, in the same transaction as the change that
raised it. Once that change commits, the API asks GitHub to run .github/workflows/send-emails.yml
(request_sending), and that run sends the emails through Gmail with `flask send-emails`
(send_queued_emails). The hourly scheduled checks run the same command too, so an email still goes
out if GitHub could not be asked.

Each email is sent in its own transaction and deleted once it is sent. One that fails is tried again
on the next run. After MAX_ATTEMPTS failures, or when it has waited longer than MAX_AGE, it is given
up, and its dashboard notice is marked failed. Two runs at once never send the same email, because
each run locks the row it is sending (SELECT ... FOR UPDATE SKIP LOCKED on PostgreSQL).

The repository is public, so the GitHub logs show only counts and outbox IDs, never addresses or text.
"""

import json
import smtplib
import socket
import threading
import urllib.request
from collections import Counter
from contextlib import ExitStack, suppress
from datetime import timedelta

from flask import current_app
from flask_mail import Message

from ..extensions import db, mail
from ..models import as_utc, utcnow
from .models import FAILED, SENT, Notification, OutboxEmail

MAX_ATTEMPTS = 5
MAX_AGE = timedelta(hours=24)  # an older reminder is no use, and the links in it have expired
SMTP_TIMEOUT_SECONDS = 30  # Flask-Mail sets no timeout, so a blocked port would hang the run
# A broken connection to the mail server, not a problem with one email: stop, and keep the emails queued.
CONNECTION_ERRORS = (smtplib.SMTPServerDisconnected, ConnectionError, TimeoutError)

GITHUB_API = "https://api.github.com"
SENDER_WORKFLOW = "send-emails.yml"
SENDER_BRANCH = "main"
DISPATCH_TIMEOUT_SECONDS = 10


class MailServerError(Exception):
    """The mail server could not be reached or refused the login. Nothing was lost: the emails stay queued."""


def send_queued_emails(*, limit: int = 100, skip: frozenset[str] = frozenset()) -> Counter:
    """Send up to limit emails from the outbox, oldest first.

    skip holds addresses never to email, such as the seeded demo accounts: their emails are dropped
    and their notices count as sent. Returns the counts "sent", "skipped", "retry" (failed, tried
    again next run), "given_up" and "waiting" (still in the outbox afterwards).
    Raises MailServerError if the mail server cannot be reached.
    """
    counts = Counter(sent=0, skipped=0, retry=0, given_up=0)
    previous_timeout = socket.getdefaulttimeout()
    socket.setdefaulttimeout(SMTP_TIMEOUT_SECONDS)  # smtplib uses it when no timeout is passed
    try:
        with ExitStack() as stack:
            connection = None  # opened at the first email to send, so an empty outbox never logs in
            last_id = 0
            for _ in range(limit):
                email = _claim_next(after=last_id)
                if email is None:
                    break
                last_id = email.id

                if utcnow() - as_utc(email.created_at) > MAX_AGE:
                    current_app.logger.warning("Gave up on queued email %s: it waited more than %s", email.id, MAX_AGE)
                    _give_up(email)
                    counts["given_up"] += 1
                elif email.recipient.lower() in skip:
                    _finish(email)
                    counts["skipped"] += 1
                else:
                    if connection is None:
                        connection = _connect(stack)
                    try:
                        connection.send(Message(subject=email.subject, recipients=[email.recipient], body=email.body))
                    except CONNECTION_ERRORS as error:
                        db.session.rollback()
                        raise MailServerError(
                            f"The connection to the mail server broke ({type(error).__name__})."
                        ) from error
                    except Exception as error:  # this email only, such as an address the server refuses
                        _record_failure(email, error, counts)
                    else:
                        _finish(email)
                        counts["sent"] += 1
                db.session.commit()
    finally:
        socket.setdefaulttimeout(previous_timeout)

    counts["waiting"] = db.session.query(OutboxEmail).count()
    return counts


def _claim_next(after: int) -> OutboxEmail | None:
    """The oldest queued email after the given ID that no other run is sending, locked until the commit."""
    return (
        db.session.query(OutboxEmail)
        .filter(OutboxEmail.id > after)
        .order_by(OutboxEmail.id)
        .with_for_update(skip_locked=True)
        .first()
    )


def _connect(stack: ExitStack):
    """Open and log in to the mail server (nothing to open with MAIL_SUPPRESS_SEND), closed with the stack."""
    connection = mail.connect()
    try:
        connection.__enter__()
    except Exception as error:
        db.session.rollback()  # releases the claimed email, which stays queued
        raise MailServerError(f"Could not connect to the mail server ({type(error).__name__}).") from error
    stack.callback(_close, connection)
    return connection


def _close(connection) -> None:
    with suppress(Exception):  # a connection that already broke cannot say goodbye
        connection.__exit__(None, None, None)


def _record_failure(email: OutboxEmail, error: Exception, counts: Counter) -> None:
    email.attempts += 1
    current_app.logger.warning(
        "Queued email %s was not sent (attempt %s of %s): %s",
        email.id,
        email.attempts,
        MAX_ATTEMPTS,
        type(error).__name__,
    )
    if email.attempts >= MAX_ATTEMPTS:
        _give_up(email)
        counts["given_up"] += 1
    else:
        counts["retry"] += 1


def _finish(email: OutboxEmail) -> None:
    _set_notice_status(email, status=SENT, sent_at=utcnow())
    db.session.delete(email)


def _give_up(email: OutboxEmail) -> None:
    _set_notice_status(email, status=FAILED, sent_at=None)
    db.session.delete(email)


def _set_notice_status(email: OutboxEmail, **values) -> None:
    if email.notification_id is not None:
        db.session.query(Notification).filter(Notification.id == email.notification_id).update(values)


# Waking the sender


def request_sending() -> None:
    """Ask GitHub Actions to run send-emails.yml now, if EMAIL_DISPATCH_REPO and EMAIL_DISPATCH_TOKEN are set.

    The request runs in the background, so the person who caused the email does not wait for GitHub.
    If it fails, the email waits for the hourly run.
    """
    repo = current_app.config.get("EMAIL_DISPATCH_REPO")
    token = current_app.config.get("EMAIL_DISPATCH_TOKEN")
    if not (repo and token):
        return
    url = f"{GITHUB_API}/repos/{repo}/actions/workflows/{SENDER_WORKFLOW}/dispatches"
    threading.Thread(target=dispatch, args=(url, token, current_app.logger), daemon=True).start()


def dispatch(url: str, token: str, log) -> bool:
    """Start the workflow at url through GitHub's API. Returns whether GitHub accepted the request."""
    request = urllib.request.Request(
        url,
        data=json.dumps({"ref": SENDER_BRANCH}).encode(),
        method="POST",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "iitm-bs-mentoring-api",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=DISPATCH_TIMEOUT_SECONDS):
            return True  # 204 No Content; urlopen raises for an error status
    except Exception as error:
        log.warning("Could not ask GitHub to send the queued emails (%s); the hourly run will send them.", error)
        return False
