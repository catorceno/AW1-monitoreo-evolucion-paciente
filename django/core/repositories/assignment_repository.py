from ..models import Assignment


def get_active_by_email(email):
    """Asignación activa (sin fired_date) del médico con ese correo, o None."""
    return (
        Assignment.objects.select_related("doctor", "hospital", "shift")
        .filter(doctor__email__iexact=email, fired_date__isnull=True)
        .first()
    )


def general_practitioners_of(hospital_id):
    """Médicos generales activos del centro, con su turno (R13)."""
    return (
        Assignment.objects.select_related("doctor", "shift")
        .filter(hospital_id=hospital_id, role=Assignment.Role.GENERAL_PRACTITIONER, fired_date__isnull=True)
        .order_by("shift__start_time", "doctor__name")
    )


def get(assignment_id):
    return Assignment.objects.select_related("doctor", "hospital", "shift").filter(id=assignment_id).first()
