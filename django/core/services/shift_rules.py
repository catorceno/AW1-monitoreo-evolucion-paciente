"""Reglas comunes a toda acción de registro: R01 (turno) y R02 (asignación activa)."""

from datetime import datetime, timedelta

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


def shift_day(shift, moment):
    """Día al que pertenece `moment` dentro del turno (CA5 de HU-08).

    En el turno noche, lo que pasa después de medianoche cuenta para el día en
    que empezó el turno: el martes a las 02:00 del turno noche es "lunes".
    """
    crosses_midnight = shift.start_time > shift.end_time
    if crosses_midnight and moment.time() < shift.end_time:
        return moment.date() - timedelta(days=1)
    return moment.date()


def moment_in_shift_day(shift, day, at_time, tz):
    """La fecha y hora real de `at_time` dentro del turno que empieza el día `day`."""
    crosses_midnight = shift.start_time > shift.end_time
    date = day + timedelta(days=1) if crosses_midnight and at_time < shift.end_time else day
    return datetime.combine(date, at_time, tzinfo=tz)
