"""Reglas comunes a toda acción de registro: R01 (turno) y R02 (asignación activa)."""

from django.utils import timezone

from .exceptions import ForbiddenError


def now_local():
    """Hora actual en America/La_Paz. Las pruebas la reemplazan para fijar la hora."""
    return timezone.localtime()


def is_on_shift(shift, now):
    """¿La hora `now` cae dentro del turno?

    El turno noche cruza la medianoche (19:30 a 07:30): en ese caso la hora
    vale si es posterior al inicio O anterior al fin.
    """
    current = now.time()
    if shift.start_time < shift.end_time:
        return shift.start_time <= current < shift.end_time
    return current >= shift.start_time or current < shift.end_time


def require_can_write(assignment, now=None):
    """R02 y R01: solo una asignación activa y dentro de su turno puede registrar.

    Ver información fuera del turno sí está permitido: esta función solo se
    llama desde los servicios que registran.
    """
    if assignment.fired_date is not None:
        raise ForbiddenError("inactive_assignment", "Tu asignación ya no está activa.")
    now = now or now_local()
    if not is_on_shift(assignment.shift, now):
        start = assignment.shift.start_time.strftime("%H:%M")
        end = assignment.shift.end_time.strftime("%H:%M")
        raise ForbiddenError(
            "out_of_shift",
            f"Fuera de tu turno ({start} a {end}) solo puedes ver información, no registrar.",
        )
