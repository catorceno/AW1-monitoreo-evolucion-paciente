"""HU-02: cualquier médico ve el expediente de cualquier paciente (excepción de R04).

Es solo lectura, así que no depende del turno (CA4): R01 limita lo que se escribe.
"""
from ..repositories import clinical_file_repository
from .exceptions import NotFoundError
from .roles import require_role

ROLES = ("specialist", "director", "general_practitioner")


def get(assignment, patient_id):
    require_role(assignment, *ROLES)  # R03
    patient = clinical_file_repository.get_patient(patient_id)
    if patient is None:
        raise NotFoundError("patient_not_found", "El paciente no existe.")
    clinical_file = clinical_file_repository.get_by_patient(patient.id)
    if clinical_file is None:
        raise NotFoundError("clinical_file_not_found", "El paciente no tiene expediente clínico.")
    evolutions = clinical_file_repository.evolutions_of(clinical_file.id)
    sources = clinical_file_repository.sources_of(clinical_file.id)
    return patient, clinical_file, [(e, sources.get(e.id, {})) for e in evolutions]
