from ..models import Assignment


def get_active_by_email(email):
    """Asignación activa (sin fired_date) del médico con ese correo, o None."""
    return (
        Assignment.objects.select_related("doctor", "hospital", "shift")
        .filter(doctor__email__iexact=email, fired_date__isnull=True)
        .first()
    )
