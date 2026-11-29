"""C11: run the checks once, each in its own transaction. `flask run-checks` calls this.

    from app.monitoring.runner import run_checks

    run_checks()                                   # as of now
    run_checks(now=datetime(2026, 12, 5, 9, 0, tzinfo=UTC), only=["session_reminders"])

Each check's changes are committed as soon as it finishes, which also sends its emails. A check that
fails is rolled back and logged, and the others still run. A run of every check is recorded in
CHECK_RUN, for the monitoring view's "Last daily check".
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime

from flask import current_app

from ..extensions import db
from ..models import as_utc, utcnow
from . import checks
from .models import CheckRun


@dataclass(frozen=True)
class Outcome:
    """What one check did: how many reminders or flags, or the error that stopped it."""

    check: str
    count: int = 0
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def run_checks(now: datetime | None = None, only: Iterable[str] | None = None) -> list[Outcome]:
    """Run every check, or only the named ones, as of now (or of the given time, read as UTC if naive)."""
    now = utcnow() if now is None else as_utc(now)
    names = list(only) if only else list(checks.CHECKS)
    unknown = [name for name in names if name not in checks.CHECKS]
    if unknown:
        raise ValueError(f"No check named {', '.join(unknown)}. The checks are: {', '.join(checks.CHECKS)}.")

    outcomes = []
    for name in names:
        try:
            count = checks.CHECKS[name](now)
            db.session.commit()
        except Exception as error:  # one broken check must not stop the others
            db.session.rollback()
            current_app.logger.exception("The %s check failed; its changes were rolled back", name)
            outcomes.append(Outcome(name, error=f"{type(error).__name__}: {error}"))
        else:
            current_app.logger.info("The %s check as of %s: %d", name, now.isoformat(timespec="minutes"), count)
            outcomes.append(Outcome(name, count))
    if not only:
        failed = [outcome.check for outcome in outcomes if not outcome.ok]
        db.session.add(CheckRun(ran_at=now, count=sum(o.count for o in outcomes), failed=", ".join(failed) or None))
        db.session.commit()
    return outcomes
