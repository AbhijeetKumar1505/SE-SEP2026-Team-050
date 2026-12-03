from ..auth.access import get_current_user
from ..openapi import ApiBlueprint
from . import services, timing
from .schemas import (
    DomainCreateSchema,
    DomainSchema,
    TagCreateSchema,
    TagSchema,
    TagUpdateSchema,
    TimingSchema,
    TimingUpdateSchema,
)

blp = ApiBlueprint(
    "settings",
    __name__,
    url_prefix="/api/settings",
    description=("C4 Settings and tags: Topic tags, approved email domains and timing windows (US-01, US-03, US-21)."),
)


@blp.route("/tags")
@blp.stories("US-03", "US-21")
@blp.auth()
@blp.response(200, TagSchema(many=True))
def list_tags():
    """List topic tags

    Every tag IIC has, with the number of problems using it. `active` is false once a tag is retired:
    retired tags stay here so past problems and insights keep their topics, but students cannot choose
    them for a new problem.
    """
    return services.list_tags()


@blp.route("/tags", methods=["POST"])
@blp.stories("US-21")
@blp.auth("iic")
@blp.errors(409, 422)
@blp.arguments(TagCreateSchema)
@blp.response(201, TagSchema)
def add_tag(values):
    """Add a topic tag

    Adds a tag to IIC's shared list. The name is unique, ignoring case, so a duplicate gets 409.
    """
    return services.add_tag(values["name"], values["group"], actor=get_current_user())


@blp.route("/tags/<int:tag_id>", methods=["PUT"])
@blp.stories("US-21")
@blp.auth("iic")
@blp.errors(404)
@blp.arguments(TagUpdateSchema)
@blp.response(200, TagSchema)
def update_tag(values, tag_id):
    """Retire or restore a topic tag

    IIC retires a tag instead of deleting it, so old problems keep their topics. Sending the same
    value again changes nothing.
    """
    return services.set_tag_active(tag_id, values["active"], actor=get_current_user())


# ---- Timing windows and default capacity (C4, US-21) ----


@blp.route("/timing")
@blp.stories("US-21")
@blp.auth("iic")
@blp.response(200, TimingSchema)
def get_timing():
    """Get the timing windows and default capacity

    The windows the scheduled checks use, as IIC set them (the design's defaults until then): the
    mentor's response window and reminder in hours, and the first-session, *Inactive*,
    *Reassignment needed* and feedback windows in days. Also the capacity a new mentor starts with.
    """
    return timing.timing_settings()


@blp.route("/timing", methods=["PUT"])
@blp.stories("US-21")
@blp.auth("iic")
@blp.errors(422)
@blp.arguments(TimingUpdateSchema)
@blp.response(200, TimingSchema)
def update_timing(values):
    """Change the timing windows and default capacity

    Send every value as a whole number. The checks use the new windows from their next run. The
    reminder must come before the response window ends (422 otherwise). The default capacity applies
    to mentors added from now on; current mentors keep theirs. The audit log records what changed.
    """
    return timing.update_timing(values, actor=get_current_user())


# ---- Approved email domains (US-01) ----


@blp.route("/domains")
@blp.stories("US-01")
@blp.auth("iic")
@blp.response(200, DomainSchema(many=True))
def list_domains():
    """List the approved email domains

    Students can sign up only with an email on one of these domains, such as ds.study.iitm.ac.in.
    `users` is how many accounts are on each.
    """
    return services.list_domains()


@blp.route("/domains", methods=["POST"])
@blp.stories("US-01")
@blp.auth("iic")
@blp.errors(409, 422)
@blp.arguments(DomainCreateSchema)
@blp.response(201, DomainSchema)
def add_domain(values):
    """Approve an email domain

    New students can sign up with it straight away. A domain that was removed is approved again; one
    that is already approved gets 409.
    """
    return services.add_domain(values["domain"], actor=get_current_user())


@blp.route("/domains/<string:domain>", methods=["DELETE"])
@blp.stories("US-01")
@blp.auth("iic")
@blp.errors(404, 409)
@blp.response(204)
def remove_domain(domain):
    """Remove an approved email domain

    New sign-ups from it are refused. Accounts already on it keep working. The last approved domain
    can't be removed (409), or no student could sign up.
    """
    services.remove_domain(domain.strip().lower(), actor=get_current_user())
