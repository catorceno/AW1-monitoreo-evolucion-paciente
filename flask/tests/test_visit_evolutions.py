"""HU-10 y sus reglas: R01, R03, R07, R11, R16, R17, R18, R19."""
from datetime import date, datetime, timezone

import pytest

from conftest import AUTH, LA_PAZ, make_assignment
from app.models import ClinicalFile, Consultation, Evolution, HomeHospitalization, Patient, Visit, db

GP_ID = 5


def at(hour, minute=0):
    """Hora de La Paz guardada en UTC (SQLite no guarda la zona)."""
    return datetime(2026, 12, 19, hour, minute, tzinfo=LA_PAZ).astimezone(timezone.utc)


@pytest.fixture
def gp(login_as):
    return login_as(make_assignment(id_assignment=GP_ID, role="general_practitioner", doctor_name="Dr. General"))


@pytest.fixture
def make_visit(app):
    def make(hour=9, designated_gp=GP_ID, state="active", ci="8673022"):
        patient = Patient(name="Luis Fernando Rojas", id_card=ci, birthdate=date(1980, 3, 2))
        db.session.add(patient)
        db.session.flush()
        db.session.add(ClinicalFile(id_patient=patient.id))
        consultation = Consultation(id_patient=patient.id, id_specialist=1, reason="r", diagnosis="d", treatment="t")
        db.session.add(consultation)
        db.session.flush()
        hospitalization = HomeHospitalization(id_consultation=consultation.id, address="Av. Perimetral #570", state=state)
        db.session.add(hospitalization)
        db.session.flush()
        visit = Visit(id_home_hospitalization=hospitalization.id, id_designated_gp=designated_gp,
                      visit_date=date(2026, 12, 19), scheduled_at=at(hour))
        db.session.add(visit)
        db.session.commit()
        return visit

    return make


@pytest.fixture
def visit(make_visit):
    return make_visit()


@pytest.fixture
def body(payload):
    return {**payload, "assessment": "favorable"}


def post(client, visit_id, data):
    return client.post(f"/api/visits/{visit_id}/evolution", json=data, headers=AUTH)


def test_registers_visit_evolution(client, gp, fixed_now, visit, body):
    """CA1"""
    res = post(client, visit.id, body)
    assert res.status_code == 201, res.get_json()
    data = res.get_json()
    assert data["visit_id"] == visit.id
    assert data["consultation_id"] is None
    assert data["assessment"] == "favorable"
    assert len(data["measurements"]) == 6
    assert db.session.execute(db.select(Evolution).filter_by(id_visit=visit.id)).scalar_one().id_consultation is None


def test_get_visit(client, gp, fixed_now, visit):
    data = client.get(f"/api/visits/{visit.id}", headers=AUTH).get_json()
    assert data["address"] == "Av. Perimetral #570"
    assert data["started"] is True
    assert data["has_evolution"] is False


def test_evolution_before_scheduled_time_rejected(client, gp, fixed_now, make_visit, body):
    """R18 / CA2 (fixed_now = 10:00)"""
    visit = make_visit(hour=11)
    res = post(client, visit.id, body)
    assert res.status_code == 422
    assert res.get_json()["error"] == "visit_not_started"
    assert "11:00" in res.get_json()["message"]


def test_other_gp_cannot_register(client, gp, fixed_now, make_visit, body):
    """R17 / CA3"""
    visit = make_visit(designated_gp=99)
    res = post(client, visit.id, body)
    assert res.status_code == 403
    assert res.get_json()["error"] == "not_designated_doctor"
    assert client.get(f"/api/visits/{visit.id}", headers=AUTH).status_code == 403


def test_second_visit_evolution_rejected(client, gp, fixed_now, visit, body):
    """R18 / CA4"""
    assert post(client, visit.id, body).status_code == 201
    res = post(client, visit.id, body)
    assert res.status_code == 409
    assert res.get_json()["error"] == "visit_evolution_exists"


def test_visit_evolution_requires_assessment(client, gp, fixed_now, visit, payload):
    """R07 / CA5"""
    res = post(client, visit.id, payload)
    assert res.status_code == 422
    assert res.get_json()["error"] == "assessment_required"


def test_invalid_assessment(client, gp, fixed_now, visit, body):
    res = post(client, visit.id, {**body, "assessment": "excelente"})
    assert res.status_code == 400
    assert "assessment" in res.get_json()["fields"]


def test_closed_hospitalization_rejects_evolution(client, gp, fixed_now, make_visit, body):
    """R11"""
    visit = make_visit(state="discharged")
    res = post(client, visit.id, body)
    assert res.status_code == 409
    assert res.get_json()["error"] == "hospitalization_closed"


def test_visit_evolution_single_source(client, gp, fixed_now, visit, body):
    """R16"""
    res = post(client, visit.id, {**body, "consultation_id": 3})
    assert res.status_code == 422
    assert res.get_json()["error"] == "invalid_evolution_source"


def test_out_of_range_value(client, gp, fixed_now, visit, body):
    """R19"""
    body["measurements"]["temperature"] = 50
    res = post(client, visit.id, body)
    assert res.status_code == 422
    assert res.get_json()["error"] == "vital_sign_out_of_range"


def test_out_of_shift(client, gp, fixed_now, visit, body):
    """R01 (turno mañana 07:30 a 13:30)"""
    fixed_now(15)
    res = post(client, visit.id, body)
    assert res.status_code == 403
    assert res.get_json()["error"] == "out_of_shift"


def test_specialist_cannot_register(client, specialist, fixed_now, visit, body):
    """R03"""
    res = post(client, visit.id, body)
    assert res.status_code == 403
    assert res.get_json()["error"] == "forbidden_role"


def test_missing_visit(client, gp, fixed_now, body):
    res = post(client, 999, body)
    assert res.status_code == 404
    assert res.get_json()["error"] == "visit_not_found"
