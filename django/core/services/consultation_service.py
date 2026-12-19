from ..repositories import consultation_repository
from . import patient_service, roles, shift_rules
from .exceptions import BusinessRuleError, ForbiddenError, NotFoundError, ValidationError

MIN_PATIENT_AGE = 18  # R05
TEXT_FIELDS = {
    "reason": "el motivo de consulta",
    "diagnosis": "el diagnóstico",
    "treatment": "el tratamiento",
}
MAX_TEXT_LENGTH = 2000


def create(assignment, data, now=None):
    """HU-04: el especialista registra la consulta de un paciente.

    Orden de las comprobaciones: quién (R03), cuándo (R02, R01), qué datos
    (validación) y a quién (R05). Así el mensaje que ve el médico es el de la
    causa más general primero.
    """
    roles.require_role(assignment, "specialist")  # R03
    now = now or shift_rules.now_local()
    shift_rules.require_can_write(assignment, now)  # R02 y R01

    cleaned = _validate(data)
    patient = patient_service.get(cleaned["patient_id"])  # 404 patient_not_found
    if not patient_service.is_adult(patient.birthdate, MIN_PATIENT_AGE, now.date()):  # R05
        raise BusinessRuleError(
            "patient_underage",
            f"El paciente debe tener al menos {MIN_PATIENT_AGE} años para registrar la consulta.",
        )

    return consultation_repository.create(
        patient, assignment, cleaned["reason"], cleaned["diagnosis"], cleaned["treatment"]
    )


def _validate(data):
    fields = {}
    cleaned = {}

    try:
        cleaned["patient_id"] = int(data.get("patient_id"))
    except (TypeError, ValueError):
        fields["patient_id"] = "Selecciona un paciente."

    for name, label in TEXT_FIELDS.items():
        value = data.get(name)
        value = value.strip() if isinstance(value, str) else ""
        if not value:
            fields[name] = f"Ingresa {label}."
        elif len(value) > MAX_TEXT_LENGTH:
            fields[name] = f"Máximo {MAX_TEXT_LENGTH} caracteres."
        cleaned[name] = value

    if fields:
        raise ValidationError("validation_error", "Revisa los campos marcados.", fields)
    return cleaned


def get_own(assignment, consultation_id):
    """Detalle de la consulta: solo para el especialista que la registró (R03 y R04)."""
    roles.require_role(assignment, "specialist")
    consultation = consultation_repository.get_detail(consultation_id)
    if consultation is None:
        raise NotFoundError("consultation_not_found", "La consulta no existe.")
    if consultation.specialist_id != assignment.id:
        raise ForbiddenError("not_consultation_owner", "Solo el especialista que registró la consulta puede verla.")
    return consultation
