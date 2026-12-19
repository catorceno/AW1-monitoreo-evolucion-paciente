"""HU-05: la evolución de la consulta (signos vitales + observaciones)."""
from ..repositories import consultation_repository, evolution_repository
from . import consultation_service, shift_rules, vital_sign_service
from .exceptions import BusinessRuleError, ConflictError, NotFoundError
from .roles import require_role

MAX_OBSERVATIONS = 2000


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
