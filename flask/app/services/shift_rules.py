"""R01: solo se registra dentro del turno. Misma lógica que en Django."""
from datetime import datetime
from zoneinfo import ZoneInfo

from flask import current_app

from .exceptions import ForbiddenError


def now_local():
    return datetime.now(ZoneInfo(current_app.config["TIME_ZONE"]))


def is_on_shift(start_time, end_time, now):
    current = now.time()
    if start_time < end_time:
        return start_time <= current < end_time
    # El turno noche cruza la medianoche (19:30 a 07:30)
    return current >= start_time or current < end_time


def require_can_write(assignment, now=None):
    """La asignación ya llega activa (R02 se valida al autenticar); falta el turno."""
    now = now or now_local()
    start, end = assignment["start_time"], assignment["end_time"]
    if not is_on_shift(start, end, now):
        raise ForbiddenError(
            "out_of_shift",
            f"Fuera de tu turno ({start:%H:%M} a {end:%H:%M}): puedes consultar, pero no registrar.",
        )
