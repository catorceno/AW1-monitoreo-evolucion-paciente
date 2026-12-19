
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from . import serializers
from .auth.decorators import requires_auth
from .consultation_views import _json_body
from .services import visit_service


@require_GET
@requires_auth(roles=["director"])  # R03
def list_hospitalizations(request):
    """GET /api/hospitalizations?ci=867&page=2 (HU-07). Paginado en el servidor."""
    result = visit_service.list_active(request.assignment, request.GET.get("ci") or None, request.GET.get("page"))
    page = result["page"]
    return JsonResponse(
        {
            "day": result["day"].isoformat(),
            "page": page.number,
            "pages": page.paginator.num_pages,
            "total": page.paginator.count,
            "results": [serializers.hospitalization_row(h, v) for h, v in result["rows"]],
        }
    )


@require_GET
@requires_auth(roles=["director"])
def get_hospitalization(request, hospitalization_id):
    """GET /api/hospitalizations/<id>: 403 si es de otro centro (R12)."""
    hospitalization = visit_service.get_for_director(request.assignment, hospitalization_id)
    return JsonResponse(serializers.hospitalization(hospitalization))


@require_GET
@requires_auth(roles=["director"])
def list_general_practitioners(request):
    """GET /api/general-practitioners: médicos generales activos del centro, con su turno (modal de HU-08)."""
    gps = visit_service.general_practitioners(request.assignment)
    return JsonResponse([serializers.gp_option(gp, busy) for gp, busy in gps], safe=False)


@csrf_exempt
@require_POST
@requires_auth(roles=["director"])
def designate_visit(request, hospitalization_id):
    """POST /api/hospitalizations/<id>/visits (HU-08). Reglas en visit_service."""
    visit = visit_service.designate(request.assignment, hospitalization_id, _json_body(request))
    return JsonResponse(serializers.visit(visit), status=201)
