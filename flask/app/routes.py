from flask import Blueprint, g, jsonify
from sqlalchemy import text

from .auth.decorators import requires_auth
from .extensions import db
from .services import auth_service

bp = Blueprint("api", __name__)


@bp.get("/health")
def health():
    """Confirma que Flask responde y que llega a PostgreSQL."""
    try:
        db.session.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    status = 200 if database == "ok" else 503
    return jsonify(service="flask", status="ok", database=database), status


@bp.get("/me")
@requires_auth()
def me():
    """Mismo token, mismo usuario y mismo rol que en Django (requisito 1)."""
    return jsonify(auth_service.to_dict(g.assignment))
