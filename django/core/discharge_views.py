from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_POST

from . import serializers
from .auth.decorators import requires_auth
from .consultation_views import _json_body
from .services import discharge_service


@require_GET
@requires_auth(roles=["general_practitioner"])  # R03
def my_hospitalizations(request):
    """GET /api/my-hospitalizations?ci=867&state=active&page=2 (HU-11)."""
    page = discharge_service.list_visited(
        request.assignment, request.GET.get("ci") or None, request.GET.get("state") or None, request.GET.get("page")
    )
    return JsonResponse(
        {
            "page": page.number,
            "pages": page.paginator.num_pages,
            "total": page.paginator.count,
            "results": [serializers.gp_hospitalization_row(h) for h in page.object_list],
        }
    )


@csrf_exempt
@require_POST
@requires_auth(roles=["general_practitioner"])
def close_hospitalization(request, hospitalization_id):
    """POST /api/hospitalizations/<id>/close {"state": "discharged"} (HU-12). Reglas en discharge_service."""
    hospitalization = discharge_service.close(request.assignment, hospitalization_id, _json_body(request))
    return JsonResponse(serializers.gp_hospitalization_row(hospitalization))
