"""HU-09: el médico general ve sus visitas pendientes."""
from ..repositories import visit_repository
from . import roles, shift_rules
from .exceptions import ValidationError


def pending(gp, ci=None, now=None):
    """CA1 y CA2: solo sus visitas sin evolución, ordenadas por hora. `started` dice si ya puede registrar (R18)."""
    roles.require_role(gp, "general_practitioner")  # R03
    if ci and not ci.isdigit():
        raise ValidationError("invalid_search", "El CI solo tiene números.")
    now = now or shift_rules.now_local()
    return [(v, v.scheduled_at <= now) for v in visit_repository.pending_for_gp(gp.id, ci)]
