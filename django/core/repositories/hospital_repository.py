from ..models import Hospital

FIRST_LEVELS = ["1", "1_integral"]


def first_level():
    return Hospital.objects.filter(level__in=FIRST_LEVELS).order_by("name")


def get(hospital_id):
    return Hospital.objects.filter(id=hospital_id).first()
