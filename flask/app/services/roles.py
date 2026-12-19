from .exceptions import ForbiddenError


def require_role(assignment, *roles):
    """R03: cada acción la hace su rol."""
    if assignment["role"] not in roles:
        raise ForbiddenError("forbidden_role", "Tu rol no puede realizar esta acción.")
