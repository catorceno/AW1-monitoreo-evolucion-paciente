from functools import wraps

from flask import g

from ..services import auth_service
from .tokens import get_token_from_header, verify_decode_jwt


def requires_auth(roles=None):
    """`@requires_auth()` o `@requires_auth(roles=["general_practitioner"])`.

    Hay token (401), es válido (401), es un médico con asignación activa y del
    rol pedido (403). La asignación queda en `g.assignment`.
    Las AuthError las convierte en JSON el manejador de `app/__init__.py`.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            payload = verify_decode_jwt(get_token_from_header())
            assignment = auth_service.current_assignment(payload)
            auth_service.check_role(assignment, roles)
            g.assignment = assignment
            return view(*args, **kwargs)

        return wrapper

    return decorator
