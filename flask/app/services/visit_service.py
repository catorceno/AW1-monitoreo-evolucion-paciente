"""La visita vista por el médico general designado (HU-10)."""
from datetime import timezone

from ..repositories import evolution_repository, visit_repository
from . import shift_rules
from .exceptions import ForbiddenError, NotFoundError
from .roles import require_role


def get_own(assignment, visit_id):
    """R17: solo el médico general designado ve y registra la visita."""
    require_role(assignment, "general_practitioner")
    visit = visit_repository.get(visit_id)
    if visit is None:
        raise NotFoundError("visit_not_found", "La visita no existe.")
    if visit.id_designated_gp != assignment["id_assignment"]:
        raise ForbiddenError("not_designated_doctor", "Solo el médico designado registra la evolución de esta visita.")
    return visit


def scheduled_at(visit):
    """PostgreSQL devuelve la hora con zona; SQLite (pruebas) la guarda en UTC sin zona."""
    moment = visit.scheduled_at
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def has_started(visit, now=None):
    """R18: la evolución se registra desde la hora programada."""
    return scheduled_at(visit) <= (now or shift_rules.now_local())


def has_evolution(visit):
    return evolution_repository.exists_for_visit(visit.id)
