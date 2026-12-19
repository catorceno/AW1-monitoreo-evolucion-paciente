from flask import current_app

from ..auth.errors import AuthError
from ..repositories import assignment_repository


def current_assignment(payload):
    """Del token de Auth0 a la asignación activa del médico (R02, R04)."""
    email = payload.get(current_app.config["AUTH0_EMAIL_CLAIM"])
    if not email:
        raise AuthError("email_missing", "El token no incluye el correo del usuario.", 401)
    assignment = assignment_repository.get_active_by_email(email)
    if assignment is None:
        raise AuthError("no_active_assignment", "No tienes una asignación activa en Vitalia.", 403)
    return assignment


def check_role(assignment, roles):
    """R03: cada acción la hace su rol."""
    if roles and assignment["role"] not in roles:
        raise AuthError("forbidden_role", "Tu rol no puede realizar esta acción.", 403)


def to_dict(a):
    return {
        "doctor": {"id": a["id_doctor"], "name": a["doctor_name"], "email": a["email"]},
        "role": a["role"],
        "hospital": {"id": a["id_hospital"], "name": a["hospital_name"], "level": a["level"]},
        "shift": {
            "name": a["shift_name"],
            "start_time": a["start_time"].strftime("%H:%M"),
            "end_time": a["end_time"].strftime("%H:%M"),
        },
    }
