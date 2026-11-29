"""flask run-checks: run C11's checks once (Milestone 2 tech stack: "Timed checks").

    flask run-checks                                # as of now; what the scheduler runs
    flask run-checks --now "2026-12-05 09:00"       # as if it were that time (UTC), for demos
    flask run-checks --only session_reminders

The checks are safe to run again, so the scheduler can run them every hour. The backend README
shows how to schedule it.
"""

from datetime import UTC

import click

from .runner import run_checks

TIME_FORMATS = ["%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M", "%Y-%m-%d"]


@click.command("run-checks")
@click.option(
    "--now",
    type=click.DateTime(formats=TIME_FORMATS),
    help='Run as if it were this time, in UTC like every stored time, such as "2026-12-05 09:00".',
)
@click.option("--only", multiple=True, metavar="CHECK", help="Run only this check. Repeat for more.")
def run_checks_command(now, only):
    """Send the reminders that are due and raise the flags that are due (C11)."""
    try:
        outcomes = run_checks(now=now.replace(tzinfo=UTC) if now else None, only=only)
    except ValueError as error:  # an unknown check name
        raise click.BadParameter(str(error), param_hint="--only") from error
    for outcome in outcomes:
        click.echo(f"{outcome.check}: {outcome.count}" if outcome.ok else f"{outcome.check}: FAILED ({outcome.error})")
    failed = [outcome.check for outcome in outcomes if not outcome.ok]
    if failed:
        raise click.ClickException(f"{len(failed)} check(s) failed: {', '.join(failed)}. See the log.")
