from functools import wraps

from django.http import JsonResponse

from ..services import auth_service
from .errors import AuthError
from .tokens import get_token_from_header, verify_decode_jwt


def requires_auth(roles=None):
    """`@requires_auth()` o `@requires_auth(roles=["specialist"])`.

    Tres filtros en orden: hay token (401), es válido (401), el usuario es un
    médico con asignación activa y del rol pedido (403). La asignación activa
    queda en `request.assignment` para la vista.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            try:
                payload = verify_decode_jwt(get_token_from_header(request))
                assignment = auth_service.current_assignment(payload)
                auth_service.check_role(assignment, roles)
            except AuthError as e:
                return JsonResponse(e.error, status=e.status_code)
            request.assignment = assignment
            return view(request, *args, **kwargs)

        return wrapper

    return decorator
