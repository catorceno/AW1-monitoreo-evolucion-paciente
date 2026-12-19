from django.http import JsonResponse
from django.views.decorators.http import require_GET

from . import serializers
from .auth.decorators import requires_auth
from .services import hospitalization_service


@require_GET
@requires_auth(roles=["specialist"])
def first_level_hospitals(request):
    """GET /api/hospitals/first-level: los centros que pueden hacer el seguimiento (R09)."""
    return JsonResponse([serializers.hospital(h) for h in hospitalization_service.first_level_hospitals()], safe=False)
