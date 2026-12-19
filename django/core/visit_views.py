from django.http import JsonResponse
from django.views.decorators.http import require_GET

from . import serializers
from .auth.decorators import requires_auth
from .services import gp_visit_service


@require_GET
@requires_auth(roles=["general_practitioner"])  # R03
def pending_visits(request):
    """GET /api/visits/pending?ci=867 (HU-09). La evolución de la visita la registra Flask (HU-10)."""
    rows = gp_visit_service.pending(request.assignment, request.GET.get("ci") or None)
    return JsonResponse([serializers.pending_visit(v, started) for v, started in rows], safe=False)
