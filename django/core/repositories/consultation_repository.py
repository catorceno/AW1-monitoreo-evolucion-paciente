from ..models import Consultation


def create(patient, specialist_assignment, reason, diagnosis, treatment):
    consultation = Consultation.objects.create(
        patient=patient,
        specialist=specialist_assignment,
        reason=reason,
        diagnosis=diagnosis,
        treatment=treatment,
    )
    # recorded_at lo pone PostgreSQL (db_default=Now()); se relee para devolverlo
    consultation.refresh_from_db(fields=["recorded_at"])
    return consultation


def get_detail(consultation_id):
    """La consulta con todo lo que muestra su pantalla de detalle, en pocas consultas SQL."""
    return (
        Consultation.objects.select_related(
            "patient", "home_hospitalization__designated_hospital", "evolution"
        )
        .prefetch_related("evolution__measurements__vital_sign")
        .filter(id=consultation_id)
        .first()
    )


def by_specialist(specialist_id, ci=None, oldest_first=False):
    """HU-03: las consultas de esa asignación (su hospital), con paciente, evolución e internación.

    `select_related` trae todo en una sola consulta SQL por página.
    """
    order = ("recorded_at", "id") if oldest_first else ("-recorded_at", "-id")
    query = Consultation.objects.select_related("patient", "evolution", "home_hospitalization").filter(
        specialist_id=specialist_id
    )
    if ci:
        query = query.filter(patient__id_card__startswith=ci)
    return query.order_by(*order)
