"""R03: cada acción la hace su rol. El decorador ya filtra por rol en la vista;
el servicio lo vuelve a comprobar para que la regla no dependa de la vista."""

from .exceptions import ForbiddenError


def require_role(assignment, *roles):
    if assignment.role not in roles:
        raise ForbiddenError("forbidden_role", "Tu rol no puede realizar esta acción.")
