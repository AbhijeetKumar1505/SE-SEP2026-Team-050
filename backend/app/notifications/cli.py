"""flask send-emails: send the emails waiting in the email outbox (MAIL_OUTBOX, the hosted demo).

    flask send-emails               # what GitHub Actions runs: send-emails.yml and the hourly checks
    flask send-emails --limit 20

It prints only counts, because the GitHub logs of this public repository must not show addresses or
email text. The seeded demo accounts are never emailed: their addresses are made up. See outbox.py.
"""

import click

from ..seed import DEMO_EMAILS
from .outbox import MailServerError, send_queued_emails


@click.command("send-emails")
@click.option("--limit", default=100, show_default=True, type=click.IntRange(min=1), help="Send at most this many.")
def send_emails_command(limit):
    """Send the emails waiting in the email outbox, oldest first."""
    try:
        counts = send_queued_emails(limit=limit, skip=DEMO_EMAILS)
    except MailServerError as error:
        raise click.ClickException(f"{error} The emails stay queued for the next run.") from error
    click.echo(f"sent: {counts['sent']}")
    click.echo(f"not sent, seeded demo accounts: {counts['skipped']}")
    click.echo(f"failed, tried again next run: {counts['retry']}")
    click.echo(f"given up: {counts['given_up']}")
    click.echo(f"still queued: {counts['waiting']}")
