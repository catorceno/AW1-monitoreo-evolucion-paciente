"""HU-06: internar al paciente en su domicilio y designar el centro que hará el seguimiento."""
from django.db import IntegrityError, transaction

from ..repositories import hospital_repository, hospitalization_repository
from . import consultation_service, roles, shift_rules
from .exceptions import BusinessRuleError, ConflictError, NotFoundError, ValidationError

MAX_ADDRESS = 255


def first_level_hospitals():
    """Solo se ofrecen centros de 1er nivel (CA4)."""
    return hospital_repository.first_level()


def _validate(data):
    fields = {}
    hospital_id = data.get("hospital_id")
    if isinstance(hospital_id, bool) or not isinstance(hospital_id, int):
        fields["hospital_id"] = "Selecciona el centro de salud."
    address = data.get("address")
    if not isinstance(address, str) or not address.strip():
        fields["address"] = "Ingresa la dirección del paciente."
    elif len(address.strip()) > MAX_ADDRESS:
        fields["address"] = f"Máximo {MAX_ADDRESS} caracteres."
    if fields:
        raise ValidationError("validation_error", "Revisa los datos de la internación.", fields)
    return hospital_id, address.strip()


def create(assignment, consultation_id, data, now=None):
    roles.require_role(assignment, "specialist")  # R03
    shift_rules.require_can_write(assignment, now or shift_rules.now_local())  # R02 y R01
    consultation = consultation_service.get_own(assignment, consultation_id)  # R04

    # CA1: se interna desde una consulta que ya tiene su evolución (HU-05)
    if not hasattr(consultation, "evolution"):
        raise BusinessRuleError(
            "consultation_without_evolution", "Registra primero la evolución de la consulta."
        )
    if hospitalization_repository.exists_for_consultation(consultation.id):  # R08
        raise ConflictError(
            "hospitalization_exists_for_consultation", "Esta consulta ya tiene una internación domiciliaria."
        )
    if hospitalization_repository.patient_has_active(consultation.patient_id):  # R10
        raise ConflictError("patient_already_hospitalized", "El paciente ya tiene una internación domiciliaria activa.")

    hospital_id, address = _validate(data)
    hospital = hospital_repository.get(hospital_id)
    if hospital is None:
        raise NotFoundError("hospital_not_found", "El centro de salud no existe.")
    if hospital.level not in hospital_repository.FIRST_LEVELS:  # R09
        raise BusinessRuleError(
            "hospital_not_first_level", "El seguimiento lo hace un centro de salud de 1er nivel o 1er nivel integral."
        )

    try:
        with transaction.atomic():
            return hospitalization_repository.create(consultation, hospital, address)
    except IntegrityError:  # otro registro ganó la carrera (UNIQUE id_consultation)
        raise ConflictError(
            "hospitalization_exists_for_consultation", "Esta consulta ya tiene una internación domiciliaria."
        )
