from django.db import connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET

from .auth.decorators import requires_auth
from .services import auth_service


@require_GET
def health(request):
    """Confirma que Django responde y que llega a PostgreSQL."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        database = "ok"
    except Exception:
        database = "error"
    status = 200 if database == "ok" else 503
    return JsonResponse({"service": "django", "status": "ok", "database": database}, status=status)


@require_GET
@requires_auth()
def me(request):
    """Quién soy: médico, rol, hospital y turno de la asignación activa (HU-01)."""
    return JsonResponse(auth_service.to_dict(request.assignment))
