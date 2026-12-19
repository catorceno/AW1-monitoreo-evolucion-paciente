from ..repositories import consultation_repository, evolution_repository
from .exceptions import ForbiddenError, NotFoundError
from .roles import require_role


def get_own(assignment, consultation_id):
    """La consulta, solo para el especialista que la registró."""
    require_role(assignment, "specialist")
    consultation = consultation_repository.get(consultation_id)
    if consultation is None:
        raise NotFoundError("consultation_not_found", "La consulta no existe.")
    if consultation.id_specialist != assignment["id_assignment"]:
        raise ForbiddenError("not_consultation_owner", "Solo el especialista que registró la consulta puede verla aquí.")
    return consultation


def has_evolution(consultation):
    return evolution_repository.exists_for_consultation(consultation.id)
