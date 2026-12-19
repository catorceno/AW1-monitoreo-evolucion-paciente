import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from . import serializers
from .auth.decorators import requires_auth
from .services import consultation_service, hospitalization_service
from .services.exceptions import ValidationError


def _json_body(request):
    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        raise ValidationError("invalid_json", "El cuerpo de la petición no es JSON válido.")
    if not isinstance(data, dict):
        raise ValidationError("invalid_json", "Se esperaba un objeto JSON.")
    return data


@csrf_exempt  # API con token Bearer, sin cookies de sesión: CSRF no aplica
@require_POST
@requires_auth(roles=["specialist"])  # R03
def create_consultation(request):
    """POST /api/consultations (HU-04). Las reglas viven en consultation_service."""
    consultation = consultation_service.create(request.assignment, _json_body(request))
    return JsonResponse(serializers.consultation(consultation), status=201)


@require_GET
@requires_auth(roles=["specialist"])
def consultation_detail(request, consultation_id):
    """GET /api/consultations/<id>: detalle con su evolución e internación (HU-06)."""
    consultation = consultation_service.get_own(request.assignment, consultation_id)
    return JsonResponse(serializers.consultation_detail(consultation))


@csrf_exempt
@require_POST
@requires_auth(roles=["specialist"])  # R03
def create_hospitalization(request, consultation_id):
    """POST /api/consultations/<id>/hospitalization (HU-06). Reglas en hospitalization_service."""
    hospitalization = hospitalization_service.create(request.assignment, consultation_id, _json_body(request))
    return JsonResponse(serializers.hospitalization(hospitalization), status=201)
