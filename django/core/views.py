from django.db import connection
from django.http import JsonResponse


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
