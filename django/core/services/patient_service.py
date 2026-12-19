from datetime import date

from ..repositories import patient_repository
from .exceptions import NotFoundError, ValidationError

MIN_SEARCH_DIGITS = 3


def search(ci):
    """Buscador por CI: al menos 3 dígitos para no devolver media base de datos."""
    ci = (ci or "").strip()
    if not ci.isdigit() or len(ci) < MIN_SEARCH_DIGITS:
        raise ValidationError(
            "invalid_search",
            f"Escribe al menos {MIN_SEARCH_DIGITS} dígitos del CI.",
            {"ci": "Solo números, mínimo 3."},
        )
    return patient_repository.search_by_id_card_prefix(ci)


def get(patient_id):
    patient = patient_repository.get(patient_id)
    if patient is None:
        raise NotFoundError("patient_not_found", "No existe un paciente con ese identificador.")
    return patient


def _days_in_month(year, month):
    following = date(year + (month == 12), month % 12 + 1, 1)
    return (following - date(year, month, 1)).days


def add_months(day, months):
    """Suma meses; si el día no existe en el mes de llegada, usa el último día."""
    total = day.month - 1 + months
    year, month = day.year + total // 12, total % 12 + 1
    return date(year, month, min(day.day, _days_in_month(year, month)))


def age_on(birthdate, today=None):
    """Edad exacta en años, meses y días, como la muestra la ficha del paciente."""
    today = today or date.today()
    months = (today.year - birthdate.year) * 12 + today.month - birthdate.month
    if today.day < birthdate.day:
        months -= 1
    days = (today - add_months(birthdate, months)).days
    return {"years": months // 12, "months": months % 12, "days": days}


def is_adult(birthdate, min_age, today=None):
    """R05: tiene `min_age` años cumplidos a la fecha (el día del cumpleaños cuenta)."""
    today = today or date.today()
    return add_months(birthdate, 12 * min_age) <= today
