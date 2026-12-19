"""HU-06 y sus reglas: R01, R03, R04, R08, R09, R10."""
from datetime import date

import pytest

from core.models import Consultation, Evolution, HomeHospitalization, Hospital

from .conftest import at


@pytest.fixture
def first_level(db):
    return Hospital.objects.create(name="Centro de Salud Los Bosques", level="1", address="Santa Cruz")


def make_consultation(patient, specialist, with_evolution=True):
    consultation = Consultation.objects.create(
        patient=patient, specialist=specialist, reason="Dolor", diagnosis="Neumonía", treatment="Reposo"
    )
    if with_evolution:
        Evolution.objects.create(
            clinical_file=patient.clinical_file, consultation=consultation, observations="Estable"
        )
    return consultation


@pytest.fixture
def consultation(adult, specialist):
    return make_consultation(adult, specialist)


def url(consultation):
    return f"/api/consultations/{consultation.id}/hospitalization"


def post(client, consultation, body):
    return client.post(url(consultation), body, content_type="application/json")


@pytest.fixture
def body(first_level):
    return {"hospital_id": first_level.id, "address": "Av. Perimetral #570"}


def test_creates_active_hospitalization(login_as, specialist, fixed_now, consultation, body, first_level):
    res = post(login_as(specialist), consultation, body)
    assert res.status_code == 201, res.json()
    data = res.json()
    assert data["state"] == "active"
    assert data["end_date"] is None
    assert data["start_date"] == date.today().isoformat()
    assert data["hospital"]["name"] == first_level.name
    assert data["address"] == "Av. Perimetral #570"


def test_integral_center_is_valid(login_as, specialist, fixed_now, consultation, body):
    integral = Hospital.objects.create(name="Centro Fátima", level="1_integral", address="Santa Cruz")
    assert post(login_as(specialist), consultation, {**body, "hospital_id": integral.id}).status_code == 201


def test_second_hospitalization_same_consultation(login_as, specialist, fixed_now, consultation, body):
    """R08"""
    client = login_as(specialist)
    assert post(client, consultation, body).status_code == 201
    res = post(client, consultation, body)
    assert res.status_code == 409
    assert res.json()["error"] == "hospitalization_exists_for_consultation"


def test_patient_with_active_hospitalization(login_as, specialist, fixed_now, adult, consultation, body):
    """R10: otra consulta del mismo paciente no puede abrir una segunda internación activa"""
    client = login_as(specialist)
    assert post(client, consultation, body).status_code == 201
    other = make_consultation(adult, specialist)
    res = post(client, other, body)
    assert res.status_code == 409
    assert res.json()["error"] == "patient_already_hospitalized"


def test_closed_hospitalization_allows_new_one(login_as, specialist, make_assignment, fixed_now, adult, consultation, body):
    """R10 solo mira las activas"""
    client = login_as(specialist)
    assert post(client, consultation, body).status_code == 201
    HomeHospitalization.objects.filter(consultation=consultation).update(
        state="discharged", end_date=date.today(), discharging_gp=make_assignment("general_practitioner")
    )
    assert post(client, make_consultation(adult, specialist), body).status_code == 201


def test_designated_hospital_must_be_first_level(login_as, specialist, fixed_now, consultation, body, hospital):
    """R09: `hospital` es de 3er nivel"""
    res = post(login_as(specialist), consultation, {**body, "hospital_id": hospital.id})
    assert res.status_code == 422
    assert res.json()["error"] == "hospital_not_first_level"


def test_requires_evolution(login_as, specialist, fixed_now, adult, body):
    """CA1: se interna desde una consulta con evolución"""
    consultation = make_consultation(adult, specialist, with_evolution=False)
    res = post(login_as(specialist), consultation, body)
    assert res.status_code == 422
    assert res.json()["error"] == "consultation_without_evolution"


def test_validation_errors(login_as, specialist, fixed_now, consultation):
    res = post(login_as(specialist), consultation, {"hospital_id": "x", "address": "  "})
    assert res.status_code == 400
    assert set(res.json()["fields"]) == {"hospital_id", "address"}


def test_hospital_not_found(login_as, specialist, fixed_now, consultation, body):
    res = post(login_as(specialist), consultation, {**body, "hospital_id": 999999})
    assert res.status_code == 404
    assert res.json()["error"] == "hospital_not_found"


def test_out_of_shift(login_as, specialist, fixed_now, consultation, body):
    """R01"""
    fixed_now(at(15))
    res = post(login_as(specialist), consultation, body)
    assert res.status_code == 403
    assert res.json()["error"] == "out_of_shift"


def test_only_specialist(login_as, make_assignment, fixed_now, consultation, body):
    """R03"""
    res = post(login_as(make_assignment("director")), consultation, body)
    assert res.status_code == 403
    assert res.json()["error"] == "forbidden_role"


def test_only_consultation_owner(login_as, make_assignment, fixed_now, consultation, body):
    """R04: otro especialista no gestiona consultas ajenas"""
    res = post(login_as(make_assignment("specialist")), consultation, body)
    assert res.status_code == 403
    assert res.json()["error"] == "not_consultation_owner"


def test_first_level_list(login_as, specialist, first_level, hospital):
    """CA4: la lista solo ofrece centros de 1er nivel"""
    res = login_as(specialist).get("/api/hospitals/first-level")
    assert res.status_code == 200
    assert [h["name"] for h in res.json()] == [first_level.name]


def test_detail_shows_evolution_and_hospitalization(login_as, specialist, fixed_now, consultation, body):
    client = login_as(specialist)
    detail = client.get(f"/api/consultations/{consultation.id}").json()
    assert detail["evolution"]["observations"] == "Estable"
    assert detail["hospitalization"] is None
    post(client, consultation, body)
    detail = client.get(f"/api/consultations/{consultation.id}").json()
    assert detail["hospitalization"]["state"] == "active"
    assert detail["hospitalization"]["state_label"] == "Activa"


def test_detail_not_found(login_as, specialist):
    res = login_as(specialist).get("/api/consultations/999999")
    assert res.status_code == 404
    assert res.json()["error"] == "consultation_not_found"
