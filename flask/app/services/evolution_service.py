"""HU-05 y HU-10: la evolución de la consulta y la de la visita (signos vitales + observaciones)."""
from ..repositories import consultation_repository, evolution_repository
from . import consultation_service, shift_rules, visit_service, vital_sign_service
from .exceptions import BusinessRuleError, ConflictError, NotFoundError
from .roles import require_role

MAX_OBSERVATIONS = 2000
ASSESSMENTS = ("stationary", "expectant", "favorable", "unfavorable")


def _observations_errors(data):
    observations = data.get("observations")
    if not isinstance(observations, str) or not observations.strip():
        return {"observations": "Ingresa las observaciones."}
    if len(observations.strip()) > MAX_OBSERVATIONS:
        return {"observations": f"Máximo {MAX_OBSERVATIONS} caracteres."}
    return {}


def create_for_consultation(assignment, consultation_id, data, now=None):
    require_role(assignment, "specialist")  # R03
    shift_rules.require_can_write(assignment, now)  # R01
    consultation = consultation_service.get_own(assignment, consultation_id)

    # R16: esta evolución sale de la consulta; no puede traer además una visita
    if data.get("visit_id") is not None:
        raise BusinessRuleError("invalid_evolution_source", "La evolución viene de una consulta o de una visita, no de ambas.")
    # R07: la valoración es solo de las visitas
    if data.get("assessment") not in (None, ""):
        raise BusinessRuleError("assessment_not_allowed", "La evolución de una consulta no lleva valoración.")
    # R06: una evolución por consulta
    if evolution_repository.exists_for_consultation(consultation.id):
        raise ConflictError("consultation_evolution_exists", "Esta consulta ya tiene su evolución registrada.")

    values = vital_sign_service.validate_measurements(data.get("measurements"), _observations_errors(data))  # R19

    clinical_file = consultation_repository.clinical_file_of(consultation.id_patient)
    if clinical_file is None:
        raise NotFoundError("clinical_file_not_found", "El paciente no tiene expediente clínico.")

    evolution = evolution_repository.create(
        clinical_file_id=clinical_file.id,
        consultation_id=consultation.id,
        observations=data["observations"].strip(),
        values=values,
    )
    if evolution is None:  # otro registro llegó primero (UNIQUE en la base)
        raise ConflictError("consultation_evolution_exists", "Esta consulta ya tiene su evolución registrada.")
    return evolution


def create_for_visit(assignment, visit_id, data, now=None):
    """HU-10. El orden de los chequeos decide qué error ve el médico primero."""
    require_role(assignment, "general_practitioner")  # R03
    now = now or shift_rules.now_local()
    shift_rules.require_can_write(assignment, now)  # R01
    visit = visit_service.get_own(assignment, visit_id)  # R17

    hospitalization = visit.home_hospitalization
    # R11: una internación cerrada no admite evoluciones
    if hospitalization.state != "active":
        raise ConflictError("hospitalization_closed", "La internación ya está cerrada.")
    # R16: esta evolución sale de la visita; no puede traer además una consulta
    if data.get("consultation_id") is not None:
        raise BusinessRuleError("invalid_evolution_source", "La evolución viene de una consulta o de una visita, no de ambas.")
    # R18: una evolución por visita, y no antes de la hora
    if evolution_repository.exists_for_visit(visit.id):
        raise ConflictError("visit_evolution_exists", "Esta visita ya tiene su evolución registrada.")
    if not visit_service.has_started(visit, now):
        raise BusinessRuleError(
            "visit_not_started",
            f"La visita está programada para las {visit_service.scheduled_at(visit).astimezone(now.tzinfo):%H:%M}.",
        )
    # R07: la visita sí lleva valoración
    assessment = data.get("assessment")
    if assessment in (None, ""):
        raise BusinessRuleError("assessment_required", "Elige la valoración del paciente.", {"assessment": "Elige una valoración."})
    extra_errors = _observations_errors(data)
    if assessment not in ASSESSMENTS:
        extra_errors["assessment"] = "Valoración no válida."

    values = vital_sign_service.validate_measurements(data.get("measurements"), extra_errors)  # R19

    clinical_file = consultation_repository.clinical_file_of(hospitalization.consultation.id_patient)
    if clinical_file is None:
        raise NotFoundError("clinical_file_not_found", "El paciente no tiene expediente clínico.")

    evolution = evolution_repository.create(
        clinical_file_id=clinical_file.id,
        visit_id=visit.id,
        assessment=assessment,
        observations=data["observations"].strip(),
        values=values,
    )
    if evolution is None:  # otro registro llegó primero (UNIQUE de id_visit)
        raise ConflictError("visit_evolution_exists", "Esta visita ya tiene su evolución registrada.")
    return evolution
