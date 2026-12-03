"""C4 business rules: approved email domains (US-01), timing windows, the default mentor capacity and
topic tags (US-03, US-21). The settings page's windows are in timing.py."""

from flask_smorest import abort
from sqlalchemy import func

from ..audit import services as audit
from ..auth.models import User
from ..extensions import db
from ..problems.models import problem_tag
from .models import EmailDomain, Setting, TimingWindow, TopicTag

DEFAULT_CAPACITY = 1  # the design's default (C4), until IIC changes it
CAPACITY_SETTING = "default_mentor_capacity"

# US-20: fixed list of how students prefer to be guided (shown to IIC beside mentor style).
GUIDANCE_OPTIONS: tuple[str, ...] = (
    "Direction first, then detailed steps",
    "Direct, honest feedback on my plan",
    "Structured step-by-step action plan",
    "Regular check-ins to stay on track",
    "Written review before we speak",
    "Practical code or portfolio critique",
)


def guidance_options() -> list[str]:
    return list(GUIDANCE_OPTIONS)


def approved_domain(email: str) -> EmailDomain | None:
    """The enabled domain an email address belongs to, or None if it may not be used to sign up."""
    domain = email.rpartition("@")[2].strip().lower()
    if not domain:
        return None
    return db.session.query(EmailDomain).filter_by(domain=domain, enabled=True).one_or_none()


def list_domains() -> list[dict]:
    """The approved domains, with how many accounts use each."""
    users = dict(db.session.query(User.email_domain_id, func.count(User.id)).group_by(User.email_domain_id).all())
    domains = db.session.query(EmailDomain).filter_by(enabled=True).order_by(EmailDomain.domain).all()
    return [{"domain": d.domain, "users": users.get(d.id, 0)} for d in domains]


def add_domain(domain: str, *, actor: User) -> dict:
    """Approve a domain for sign-up. A domain removed before is approved again."""
    existing = db.session.query(EmailDomain).filter_by(domain=domain).one_or_none()
    if existing is not None and existing.enabled:
        abort(409, message=f"{domain} is already approved.")
    if existing is None:
        existing = EmailDomain(domain=domain)
        db.session.add(existing)
    existing.enabled = True
    db.session.flush()
    audit.record("approve_email_domain", "email_domain", existing.id, actor=actor, details=f"Approved {domain}.")
    db.session.commit()
    return next(d for d in list_domains() if d["domain"] == domain)


def remove_domain(domain: str, *, actor: User) -> None:
    """Stop new sign-ups from a domain. Accounts already on it keep working, so the row stays."""
    existing = db.session.query(EmailDomain).filter_by(domain=domain, enabled=True).one_or_none()
    if existing is None:
        abort(404, message=f"{domain} is not an approved domain.")
    if db.session.query(EmailDomain).filter_by(enabled=True).count() == 1:
        abort(409, message="Keep at least one approved domain, or no student can sign up.")
    existing.enabled = False
    audit.record("remove_email_domain", "email_domain", existing.id, actor=actor, details=f"Removed {domain}.")
    db.session.commit()


def timing_hours(rule_name: str, default: int) -> int:
    """The hours of an enabled timing window, or the given default when the rule is absent."""
    window = db.session.query(TimingWindow).filter_by(rule_name=rule_name).one_or_none()
    return window.hours if window is not None and window.enabled else default


def default_capacity() -> int:
    """How many students a new mentor can take at once until they agree to more (C3, C4)."""
    setting = db.session.query(Setting).filter_by(name=CAPACITY_SETTING).one_or_none()
    return setting.value if setting is not None else DEFAULT_CAPACITY


def set_default_capacity(value: int) -> None:
    """Applies to mentors added from now on; current mentors keep their capacity. The caller commits."""
    setting = db.session.query(Setting).filter_by(name=CAPACITY_SETTING).one_or_none()
    if setting is None:
        setting = Setting(name=CAPACITY_SETTING, description="Capacity a newly added mentor starts with")
        db.session.add(setting)
    setting.value = value


def _usage_counts() -> dict[int, int]:
    rows = (
        db.session.query(problem_tag.c.topic_tag_id, func.count(problem_tag.c.problem_id))
        .group_by(problem_tag.c.topic_tag_id)
        .all()
    )
    return dict(rows)


def serialize_tag(tag: TopicTag, counts: dict[int, int] | None = None) -> dict:
    counts = _usage_counts() if counts is None else counts
    return {
        "id": tag.id,
        "name": tag.name,
        "group": tag.category,
        "problems": counts.get(tag.id, 0),
        "active": not tag.retired,
    }


def list_tags() -> list[dict]:
    """Every tag, retired ones included, grouped by the order IIC sees them."""
    counts = _usage_counts()
    tags = db.session.query(TopicTag).order_by(TopicTag.category, TopicTag.name).all()
    return [serialize_tag(tag, counts) for tag in tags]


def add_tag(name: str, group: str, *, actor: User) -> dict:
    """Add a tag to IIC's list. Names are unique, ignoring case."""
    name = " ".join(name.split())
    if db.session.query(TopicTag.id).filter(func.lower(TopicTag.name) == name.lower()).first():
        abort(409, message=f"The topic tag {name!r} already exists.")
    tag = TopicTag(name=name, category=group.strip(), retired=False)
    db.session.add(tag)
    db.session.flush()
    audit.record("add_topic_tag", "topic_tag", tag.id, actor=actor, details=f"Added tag {name}.")
    db.session.commit()
    return serialize_tag(tag)


def set_tag_active(tag_id: int, active: bool, *, actor: User) -> dict:
    """Retire or restore a tag. Tags are never deleted, so past problems keep their topics."""
    tag = db.session.get(TopicTag, tag_id)
    if tag is None:
        abort(404, message=f"No topic tag with ID {tag_id}.")
    if tag.retired != (not active):
        tag.retired = not active
        audit.record(
            "restore_topic_tag" if active else "retire_topic_tag",
            "topic_tag",
            tag.id,
            actor=actor,
            details=f"{'Restored' if active else 'Retired'} tag {tag.name}.",
        )
        db.session.commit()
    return serialize_tag(tag)
