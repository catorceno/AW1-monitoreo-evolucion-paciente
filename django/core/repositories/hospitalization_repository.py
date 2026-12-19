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


def active_for_center(hospital_id, ci=None):
    """R12: solo las internaciones activas del centro del director (CA1 de HU-07)."""
    query = (
        HomeHospitalization.objects.select_related("consultation__patient", "designated_hospital")
        .filter(designated_hospital_id=hospital_id, state=HomeHospitalization.State.ACTIVE)
        .order_by("-start_date", "-id")
    )
    if ci:
        query = query.filter(consultation__patient__id_card__startswith=ci)
    return query


def get(hospitalization_id):
    return (
        HomeHospitalization.objects.select_related("consultation__patient", "designated_hospital")
        .filter(id=hospitalization_id)
        .first()
    )


def visited_by_gp(gp_id, ci=None, state=None):
    """HU-11: internaciones donde el médico registró al menos una evolución de visita."""
    query = (
        HomeHospitalization.objects.select_related("consultation__patient", "designated_hospital", "discharging_gp__doctor")
        .filter(visits__designated_gp_id=gp_id, visits__evolution__isnull=False)
        .distinct()
        .order_by("-start_date", "-id")
    )
    if ci:
        query = query.filter(consultation__patient__id_card__startswith=ci)
    if state:
        query = query.filter(state=state)
    return query


def gp_has_visit_with_evolution(hospitalization_id, gp_id):
    """R20: al menos una visita de ese médico con evolución registrada."""
    return HomeHospitalization.objects.filter(
        id=hospitalization_id, visits__designated_gp_id=gp_id, visits__evolution__isnull=False
    ).exists()


def lock(hospitalization_id):
    """Relee la fila bloqueándola hasta el fin de la transacción: dos cierres a la vez no pasan los dos."""
    return HomeHospitalization.objects.select_for_update().filter(id=hospitalization_id).first()


def close(hospitalization, state, gp, end_date):
    hospitalization.state = state
    hospitalization.discharging_gp = gp
    hospitalization.end_date = end_date
    hospitalization.save(update_fields=["state", "discharging_gp", "end_date"])
    return hospitalization
