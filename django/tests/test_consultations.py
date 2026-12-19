"""HU-04: registrar una consulta. Reglas R03 (rol) y R05 (paciente adulto)."""

from datetime import date

import pytest

from core.models import Consultation
from core.services import patient_service

from .conftest import at


def post(client, data):
    return client.post("/api/consultations", data, content_type="application/json")


def test_specialist_registers_consultation(login_as, specialist, fixed_now, valid_consultation, adult):
    response = post(login_as(specialist), valid_consultation)
    assert response.status_code == 201
    body = response.json()
    assert body["patient"]["id"] == adult.id
    assert body["specialist_id"] == specialist.id
    assert body["diagnosis"] == "Neumonía adquirida en la comunidad."
    saved = Consultation.objects.get(pk=body["id"])
    assert saved.specialist_id == specialist.id


def test_text_is_trimmed(login_as, specialist, fixed_now, valid_consultation):
    valid_consultation["reason"] = "   Dolor torácico   "
    body = post(login_as(specialist), valid_consultation).json()
    assert body["reason"] == "Dolor torácico"


def test_underage_patient_rejected(login_as, specialist, fixed_now, make_patient, valid_consultation):
    minor = make_patient(date(2010, 1, 1))
    valid_consultation["patient_id"] = minor.id
    response = post(login_as(specialist), valid_consultation)
    assert response.status_code == 422
    assert response.json()["error"] == "patient_underage"
    assert Consultation.objects.count() == 0


def test_patient_turning_18_today_accepted(login_as, specialist, fixed_now, make_patient, valid_consultation):
    today = date(2026, 12, 19)
    fixed_now(at(10, day=today))
    turning = make_patient(date(2008, 12, 19))
    valid_consultation["patient_id"] = turning.id
    assert post(login_as(specialist), valid_consultation).status_code == 201


def test_patient_turning_18_tomorrow_rejected(login_as, specialist, fixed_now, make_patient, valid_consultation):
    fixed_now(at(10, day=date(2026, 12, 19)))
    almost = make_patient(date(2008, 12, 20))
    valid_consultation["patient_id"] = almost.id
    assert post(login_as(specialist), valid_consultation).status_code == 422


def test_unknown_patient_returns_404(login_as, specialist, fixed_now, valid_consultation):
    valid_consultation["patient_id"] = 999999
    response = post(login_as(specialist), valid_consultation)
    assert response.status_code == 404
    assert response.json()["error"] == "patient_not_found"


@pytest.mark.parametrize("missing", ["reason", "diagnosis", "treatment", "patient_id"])
def test_missing_field_is_reported(login_as, specialist, fixed_now, valid_consultation, missing):
    valid_consultation[missing] = "   " if missing != "patient_id" else None
    response = post(login_as(specialist), valid_consultation)
    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "validation_error"
    assert list(body["fields"]) == [missing]


def test_invalid_json_is_rejected(login_as, specialist, fixed_now):
    response = login_as(specialist).post("/api/consultations", "no-es-json", content_type="application/json")
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_json"


@pytest.mark.parametrize("role", ["director", "general_practitioner"])
def test_only_specialist_registers(login_as, make_assignment, fixed_now, valid_consultation, role):
    other = make_assignment(role, "morning")
    response = post(login_as(other), valid_consultation)
    assert response.status_code == 403
    assert response.json()["error"] == "forbidden_role"


def test_requires_token(db, valid_consultation):
    from django.test import Client

    response = Client(HTTP_HOST="localhost").post("/api/consultations", valid_consultation, content_type="application/json")
    assert response.status_code == 401


@pytest.mark.parametrize(
    "birthdate, today, expected",
    [
        (date(2005, 7, 18), date(2026, 12, 19), {"years": 21, "months": 5, "days": 1}),
        (date(2000, 1, 31), date(2026, 3, 1), {"years": 26, "months": 1, "days": 1}),
        (date(2004, 2, 29), date(2026, 2, 28), {"years": 21, "months": 11, "days": 30}),
        (date(2008, 12, 19), date(2026, 12, 19), {"years": 18, "months": 0, "days": 0}),
    ],
)
def test_age_in_years_months_days(birthdate, today, expected):
    assert patient_service.age_on(birthdate, today) == expected
