from django.http import JsonResponse
from django.views.decorators.http import require_GET

from . import serializers
from .auth.decorators import requires_auth
from .services import my_consultation_service


@require_GET
@requires_auth(roles=["specialist"])  # R03
def my_consultations(request):
    """GET /api/my-consultations?ci=867&order=oldest&page=2 (HU-03). Paginada, filtrada y ordenada aquí."""
    page = my_consultation_service.list_mine(
        request.assignment, request.GET.get("ci") or None, request.GET.get("order") or None, request.GET.get("page")
    )
    return JsonResponse(
        {
            "page": page.number,
            "pages": page.paginator.num_pages,
            "total": page.paginator.count,
            "results": [serializers.my_consultation_row(c) for c in page.object_list],
        }
    )
