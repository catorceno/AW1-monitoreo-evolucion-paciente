"""R01 (registrar solo dentro del turno) y R02 (solo asignaciones activas)."""

import pytest

from core.models import Consultation
from core.services import shift_rules
from core.services.exceptions import ForbiddenError

from .conftest import at


@pytest.mark.parametrize(
    "shift_name, hour, minute, expected",
    [
        ("morning", 7, 30, True),   # el inicio cuenta
        ("morning", 13, 29, True),
        ("morning", 13, 30, False),  # el fin ya es del turno siguiente
        ("morning", 6, 0, False),
        ("night", 23, 0, True),
        ("night", 2, 0, True),       # cruza la medianoche
        ("night", 7, 29, True),
        ("night", 7, 30, False),
        ("night", 12, 0, False),
    ],
)
def test_is_on_shift(shifts, shift_name, hour, minute, expected):
    assert shift_rules.is_on_shift(shifts[shift_name], at(hour, minute)) is expected


def test_night_shift_crosses_midnight(make_assignment):
    assignment = make_assignment("specialist", "night")
    shift_rules.require_can_write(assignment, at(1, 15))  # no lanza


def test_write_outside_shift_is_rejected(login_as, specialist, fixed_now, valid_consultation):
    fixed_now(at(20))  # turno mañana, son las 20:00
    response = login_as(specialist).post("/api/consultations", valid_consultation, content_type="application/json")
    assert response.status_code == 403
    assert response.json()["error"] == "out_of_shift"
    assert Consultation.objects.count() == 0


def test_read_outside_shift_is_allowed(login_as, specialist, fixed_now, adult):
    fixed_now(at(20))
    response = login_as(specialist).get(f"/api/patients?ci={adult.id_card[:4]}")
    assert response.status_code == 200
    assert response.json()[0]["id"] == adult.id


def test_fired_doctor_cannot_write(make_assignment):
    fired = make_assignment("specialist", "morning", fired=True)
    with pytest.raises(ForbiddenError) as error:
        shift_rules.require_can_write(fired, at(10))
    assert error.value.code == "inactive_assignment"


def test_fired_doctor_cannot_log_in(login_as, make_assignment, valid_consultation):
    """Por la API, un médico sin asignación activa ni siquiera pasa la autenticación."""
    fired = make_assignment("specialist", "morning", fired=True)
    response = login_as(fired).post("/api/consultations", valid_consultation, content_type="application/json")
    assert response.status_code == 403
    assert response.json()["error"] == "no_active_assignment"


def test_me_reports_on_shift(login_as, specialist, fixed_now):
    fixed_now(at(20))
    assert login_as(specialist).get("/api/me").json()["on_shift"] is False
    fixed_now(at(9))
    assert login_as(specialist).get("/api/me").json()["on_shift"] is True


