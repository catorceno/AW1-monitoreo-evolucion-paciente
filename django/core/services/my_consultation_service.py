"""HU-03: el especialista ve las consultas que registró (R04: solo las suyas)."""
from django.core.paginator import Paginator

from ..repositories import consultation_repository
from . import roles
from .exceptions import ValidationError

PAGE_SIZE = 10
ORDERS = {"recent": False, "oldest": True}  # CA1: por defecto, de la más reciente a la más antigua


def list_mine(specialist, ci=None, order=None, page=1):
    roles.require_role(specialist, "specialist")  # R03
    if ci and not ci.isdigit():
        raise ValidationError("invalid_search", "El CI solo tiene números.")
    order = order or "recent"
    if order not in ORDERS:
        raise ValidationError("invalid_order", "Orden no válido.", {"order": "Elige un orden de la lista."})
    # La asignación es de un hospital: filtrar por ella cumple "del hospital de su asignación" (CA1)
    query = consultation_repository.by_specialist(specialist.id, ci, ORDERS[order])
    return Paginator(query, PAGE_SIZE).get_page(page)
