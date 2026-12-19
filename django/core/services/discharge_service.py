"""HU-11 y HU-12: el médico general ve las internaciones que visitó y las cierra."""
from django.core.paginator import Paginator
from django.db import transaction

from ..models import HomeHospitalization
from ..repositories import hospitalization_repository
from . import roles, shift_rules
from .exceptions import BusinessRuleError, ConflictError, ForbiddenError, NotFoundError, ValidationError

PAGE_SIZE = 10
State = HomeHospitalization.State
FINAL_STATES = (State.DISCHARGED, State.HOSPITALIZED, State.DECEASED)  # R21


def list_visited(gp, ci=None, state=None, page=1):
    """CA1 de HU-11: paginadas y filtrables por estado en el servidor."""
    roles.require_role(gp, "general_practitioner")  # R03
    if ci and not ci.isdigit():
        raise ValidationError("invalid_search", "El CI solo tiene números.")
    if state and state not in State.values:
        raise ValidationError("invalid_state", "Estado no válido.", {"state": "Elige un estado de la lista."})
    paginator = Paginator(hospitalization_repository.visited_by_gp(gp.id, ci, state), PAGE_SIZE)
    return paginator.get_page(page)


def close(gp, hospitalization_id, data, now=None):
    """HU-12. La fila se bloquea para que el estado leído sea el que se cierra."""
    roles.require_role(gp, "general_practitioner")  # R03
    now = now or shift_rules.now_local()
    shift_rules.require_can_write(gp, now)  # R02 y R01
    state = data.get("state")

    with transaction.atomic():
        hospitalization = hospitalization_repository.lock(hospitalization_id)
        if hospitalization is None:
            raise NotFoundError("hospitalization_not_found", "La internación no existe.")
        if hospitalization.state != State.ACTIVE:  # R11 / CA3
            raise ConflictError("hospitalization_closed", "La internación ya está cerrada.")
        if not hospitalization_repository.gp_has_visit_with_evolution(hospitalization.id, gp.id):  # R20 / CA2
            raise ForbiddenError(
                "no_visit_to_hospitalization", "Solo cierra la internación un médico que la visitó (con evolución)."
            )
        if state not in FINAL_STATES:  # R21
            raise BusinessRuleError(
                "invalid_final_state", "Elige alta, hospitalización o defunción.", {"state": "Elige un estado final."}
            )
        return hospitalization_repository.close(hospitalization, state, gp, now.date())
