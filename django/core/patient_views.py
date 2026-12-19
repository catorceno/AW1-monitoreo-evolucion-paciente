from django.http import JsonResponse
from django.views.decorators.http import require_GET

from . import serializers
from .auth.decorators import requires_auth
from .services import patient_service


@require_GET
@requires_auth()  # R03: todos los roles consultan pacientes y expedientes
def search_patients(request):
    """GET /api/patients?ci=867 → pacientes cuyo CI empieza así (máx. 10)."""
    patients = patient_service.search(request.GET.get("ci"))
    return JsonResponse([serializers.patient_summary(p) for p in patients], safe=False)


@require_GET
@requires_auth()
def get_patient(request, patient_id):
    """GET /api/patients/<id> → ficha con edad en años, meses y días."""
    return JsonResponse(serializers.patient_detail(patient_service.get(patient_id)))
