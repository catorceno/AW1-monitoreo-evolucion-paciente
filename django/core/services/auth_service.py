from django.conf import settings

from ..auth.errors import AuthError
from ..repositories import assignment_repository
from . import shift_rules


def current_assignment(payload):
    """Del token de Auth0 a la asignación activa del médico (R02, R04).

    Auth0 solo dice quién es (correo); el rol, el hospital y el turno viven en
    `assignments`. Un médico tiene una sola asignación activa.
    """
    email = payload.get(settings.AUTH0_EMAIL_CLAIM)
    if not email:
        raise AuthError("email_missing", "El token no incluye el correo del usuario.", 401)
    assignment = assignment_repository.get_active_by_email(email)
    if assignment is None:
        raise AuthError("no_active_assignment", "No tienes una asignación activa en Vitalia.", 403)
    return assignment


def check_role(assignment, roles):
    """R03: cada acción la hace su rol."""
    if roles and assignment.role not in roles:
        raise AuthError("forbidden_role", "Tu rol no puede realizar esta acción.", 403)


def to_dict(assignment):
    return {
        "doctor": {"id": assignment.doctor.id, "name": assignment.doctor.name, "email": assignment.doctor.email},
        "role": assignment.role,
        "hospital": {"id": assignment.hospital.id, "name": assignment.hospital.name, "level": assignment.hospital.level},
        "shift": {
            "name": assignment.shift.name,
            "start_time": assignment.shift.start_time.strftime("%H:%M"),
            "end_time": assignment.shift.end_time.strftime("%H:%M"),
        },
        # R01: React deshabilita los botones de registro fuera del turno
        "on_shift": shift_rules.is_on_shift(assignment.shift, shift_rules.now_local()),
    }
