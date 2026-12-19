from ..models import HomeHospitalization


def exists_for_consultation(consultation_id):
    return HomeHospitalization.objects.filter(consultation_id=consultation_id).exists()


def patient_has_active(patient_id):
    """R10: la internación cuelga de la consulta, así que se busca por el paciente de la consulta."""
    return HomeHospitalization.objects.filter(
        consultation__patient_id=patient_id, state=HomeHospitalization.State.ACTIVE
    ).exists()


def create(consultation, hospital, address):
    hospitalization = HomeHospitalization.objects.create(
        consultation=consultation, designated_hospital=hospital, address=address
    )
    # start_date y state los pone PostgreSQL (db_default); se releen para devolverlos
    hospitalization.refresh_from_db(fields=["start_date", "state"])
    return hospitalization
