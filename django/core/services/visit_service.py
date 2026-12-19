"""HU-07 y HU-08: el director ve las internaciones activas de su centro y designa la visita del día."""
import re
from datetime import time

from django.core.paginator import Paginator
from django.db import IntegrityError, transaction

from ..models import Assignment, HomeHospitalization
from ..repositories import assignment_repository, hospitalization_repository, visit_repository
from . import roles, shift_rules
from .exceptions import BusinessRuleError, ConflictError, ForbiddenError, NotFoundError, ValidationError

PAGE_SIZE = 10
MAX_VISITS_PER_DAY = 1  # R14 (el UNIQUE de la base sostiene este 1)
_TIME = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def today(director, now=None):
    """El "hoy" del director: en el turno noche, después de medianoche sigue siendo el día anterior."""
    return shift_rules.shift_day(director.shift, now or shift_rules.now_local())


def list_active(director, ci=None, page=1, now=None):
    """CA1 de HU-07: internaciones activas del centro, paginadas en el servidor, con la visita de hoy."""
    roles.require_role(director, "director")
    if ci and not ci.isdigit():
        raise ValidationError("invalid_search", "El CI solo tiene números.")
    day = today(director, now)
    paginator = Paginator(hospitalization_repository.active_for_center(director.hospital_id, ci), PAGE_SIZE)
    page_obj = paginator.get_page(page)
    rows = list(page_obj.object_list)
    visits = visit_repository.visits_on(day, [h.id for h in rows])
    return {"day": day, "page": page_obj, "rows": [(h, visits.get(h.id)) for h in rows]}


def get_for_director(director, hospitalization_id):
    """R12 / CA4 de HU-07: una internación de otro centro responde 403."""
    roles.require_role(director, "director")
    hospitalization = hospitalization_repository.get(hospitalization_id)
    if hospitalization is None:
        raise NotFoundError("hospitalization_not_found", "La internación no existe.")
    if hospitalization.designated_hospital_id != director.hospital_id:
        raise ForbiddenError("hospitalization_not_in_your_center", "La internación no es de tu centro de salud.")
    return hospitalization


def general_practitioners(director, now=None):
    """Médicos generales activos del centro y si ya tienen visita hoy (la lista del modal)."""
    roles.require_role(director, "director")
    day = today(director, now)
    gps = list(assignment_repository.general_practitioners_of(director.hospital_id))
    busy = visit_repository.busy_gp_ids_on(day, [gp.id for gp in gps])
    return [(gp, gp.id in busy) for gp in gps]


def _validate(data):
    fields = {}
    gp_id = data.get("gp_id")
    if isinstance(gp_id, bool) or not isinstance(gp_id, int):
        fields["gp_id"] = "Selecciona el médico."
    raw_time = data.get("scheduled_time")
    match = _TIME.match(raw_time) if isinstance(raw_time, str) else None
    if not match:
        fields["scheduled_time"] = "Ingresa la hora en formato HH:MM."
    if fields:
        raise ValidationError("validation_error", "Revisa los datos de la visita.", fields)
    return gp_id, time(int(match[1]), int(match[2]))


def _check_designated_gp(director, gp, scheduled_at):
    """R13: médico general, activo, del mismo centro y de turno a la hora de la visita."""
    if gp is None or gp.role != Assignment.Role.GENERAL_PRACTITIONER:
        reason = "El médico designado debe ser un médico general."
    elif gp.fired_date is not None:
        reason = "El médico designado ya no está activo."
    elif gp.hospital_id != director.hospital_id:
        reason = "El médico designado trabaja en otro centro de salud."
    elif not shift_rules.is_on_shift(gp.shift, scheduled_at):
        start, end = gp.shift.start_time.strftime("%H:%M"), gp.shift.end_time.strftime("%H:%M")
        reason = f"El médico no está de turno a esa hora (su turno es de {start} a {end})."
    else:
        return
    raise BusinessRuleError("invalid_designated_doctor", reason, {"gp_id": reason})


def designate(director, hospitalization_id, data, now=None):
    """HU-08: la visita del día para una internación activa del centro."""
    roles.require_role(director, "director")  # R03
    now = now or shift_rules.now_local()
    shift_rules.require_can_write(director, now)  # R02 y R01
    hospitalization = get_for_director(director, hospitalization_id)  # R12
    if hospitalization.state != HomeHospitalization.State.ACTIVE:  # R11
        raise ConflictError("hospitalization_closed", "La internación ya está cerrada.")

    gp_id, at_time = _validate(data)
    day = today(director, now)
    if visit_repository.hospitalization_has_visit_on(hospitalization.id, day):  # R14
        raise ConflictError("visit_already_scheduled_today", "Esta internación ya tiene su visita de hoy.")

    gp = assignment_repository.get(gp_id)
    if gp is not None:
        scheduled_at = shift_rules.moment_in_shift_day(gp.shift, day, at_time, now.tzinfo)
    else:
        scheduled_at = None
    _check_designated_gp(director, gp, scheduled_at)  # R13
    if scheduled_at < now:
        message = "La hora programada ya pasó en el turno de hoy."
        raise BusinessRuleError("scheduled_time_passed", message, {"scheduled_time": message})
    if visit_repository.gp_has_visit_on(gp.id, day):  # R15
        raise ConflictError("doctor_already_has_visit", "Ese médico ya tiene una visita en su turno de hoy.")

    try:
        with transaction.atomic():
            return visit_repository.create(hospitalization, director, gp, day, scheduled_at)
    except IntegrityError:  # otra designación ganó la carrera (UNIQUE de R14 o R15)
        raise ConflictError("visit_already_scheduled_today", "Esta internación o este médico ya tienen visita hoy.")
