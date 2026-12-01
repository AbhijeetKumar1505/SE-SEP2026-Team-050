"""System endpoints that belong to no user story: a health check for the host and for CI."""

from flask import current_app
from marshmallow import Schema, fields

from .auth.access import get_current_user  # noqa: F401
from .openapi import ApiBlueprint
from .settings.services import guidance_options

blp = ApiBlueprint("system", __name__, url_prefix="/api", description="Health check for the host and CI.")


class HealthSchema(Schema):
    status = fields.String(required=True, metadata={"example": "ok"})
    version = fields.String(required=True, metadata={"example": "0.1.0"})


class GuidanceOptionsSchema(Schema):
    options = fields.List(
        fields.String(),
        required=True,
        metadata={"example": ["Direction first, then detailed steps", "Written review before we speak"]},
    )


@blp.route("/health")
@blp.response(200, HealthSchema)
def health():
    """Report that the API is running

    Used by the host's health check and by CI. Needs no login.
    """
    return {"status": "ok", "version": current_app.config["API_VERSION"]}


@blp.route("/guidance-options")
@blp.stories("US-20")
@blp.auth()
@blp.response(200, GuidanceOptionsSchema)
def get_guidance_options():
    """List fixed guidance preference options

    Returns the predefined options a student may pick zero or more of when submitting or editing
    a problem (US-20).
    """
    return {"options": guidance_options()}
