from django.http import JsonResponse

from .services.exceptions import AppError


class AppErrorMiddleware:
    """Único lugar donde los errores de los servicios se traducen a HTTP + JSON.

    Equivale a `register_error_handlers` de Flask: si una vista deja escapar
    un AppError, aquí se convierte en {"error": code, "message": ...}.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        return self.get_response(request)

    def process_exception(self, request, exception):
        if isinstance(exception, AppError):
            return JsonResponse(exception.to_dict(), status=exception.status_code)
        return None
