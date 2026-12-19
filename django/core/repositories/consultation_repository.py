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
