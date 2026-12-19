from ..models import Patient

SEARCH_LIMIT = 10


def search_by_id_card_prefix(prefix):
    """Pacientes cuyo CI empieza con `prefix` (como en el buscador del diseño)."""
    return list(Patient.objects.filter(id_card__startswith=prefix).order_by("id_card")[:SEARCH_LIMIT])


def get(patient_id):
    return Patient.objects.filter(pk=patient_id).first()
