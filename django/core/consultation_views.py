import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import serializers
from .auth.decorators import requires_auth
from .services import consultation_service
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
