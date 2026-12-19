"""Convierte modelos en diccionarios para JSON (equivale a la carpeta views/ de Flask).

En Django la palabra "vista" ya se usa para el controlador que atiende la
petición, por eso aquí se llaman serializadores.
"""

from .services import patient_service


def patient_summary(patient):
    """Fila del buscador."""
    return {"id": patient.id, "name": patient.name, "id_card": patient.id_card}


def patient_detail(patient):
    """Ficha del paciente en la pantalla de nueva consulta."""
    return {
        **patient_summary(patient),
        "age": patient_service.age_on(patient.birthdate),
        "sex": patient.sex,
        "occupation": patient.occupation,
        "contact": patient.contact,
        "address": patient.address,
    }


def consultation(consultation):
    return {
        "id": consultation.id,
        "patient": patient_summary(consultation.patient),
        "specialist_id": consultation.specialist_id,
        "reason": consultation.reason,
        "diagnosis": consultation.diagnosis,
        "treatment": consultation.treatment,
        "recorded_at": consultation.recorded_at.isoformat(timespec="seconds"),
    }
