"""HU-02: expediente clínico. R03 (todos los roles médicos) y la excepción de R04."""
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest
from sqlalchemy import text

from conftest import AUTH, make_assignment
from app.models import ClinicalFile, Consultation, Evolution, HomeHospitalization, Measurement, Patient, Visit, VitalSign, db

# Médicos, asignaciones y hospitales los crea Django; en SQLite se crean a mano lo justo
_DJANGO_TABLES = [
    "CREATE TABLE hospitals (id_hospital INTEGER PRIMARY KEY, name TEXT)",
    "CREATE TABLE doctors (id_doctor INTEGER PRIMARY KEY, name TEXT)",
    "CREATE TABLE assignments (id_assignment INTEGER PRIMARY KEY, id_doctor INTEGER, id_hospital INTEGER)",
    "INSERT INTO hospitals VALUES (1, 'Hospital San Juan de Dios'), (2, 'Centro de Salud Fátima')",
    "INSERT INTO doctors VALUES (1, 'Dra. Especialista'), (5, 'Dr. General')",
    "INSERT INTO assignments VALUES (1, 1, 1), (5, 5, 2)",
]


def _utc(day, hour):
    return datetime(2026, 12, day, hour, tzinfo=timezone.utc)


def _evolution(clinical_file, recorded_at, observations, consultation=None, visit=None, assessment=None, temperature="36.8"):
    signs = {s.name: s for s in db.session.execute(db.select(VitalSign)).scalars()}
    evolution = Evolution(
        id_clinical_file=clinical_file.id, id_consultation=consultation, id_visit=visit, assessment=assessment,
        observations=observations, recorded_at=recorded_at,
        measurements=[Measurement(id_vital_sign=signs["temperature"].id, value=Decimal(temperature))],
    )
    db.session.add(evolution)
    return evolution


@pytest.fixture
def django_tables(app):
    for statement in _DJANGO_TABLES:
        db.session.execute(text(statement))


@pytest.fixture
def patient_file(django_tables):
    """Paciente con una evolución de consulta (hospital 1) y otra de visita (centro 2)."""
    patient = Patient(name="Luis Fernando Rojas", id_card="8673022", birthdate=date(1980, 3, 2))
    db.session.add(patient)
    db.session.flush()
    clinical_file = ClinicalFile(id_patient=patient.id, admission="Ingresa por neumonía.", clinical_history="Hipertenso.")
    db.session.add(clinical_file)
    consultation = Consultation(id_patient=patient.id, id_specialist=1, reason="Tos", diagnosis="Neumonía", treatment="t")
    db.session.add(consultation)
    db.session.flush()
    hospitalization = HomeHospitalization(id_consultation=consultation.id, address="Av. Perimetral", state="active")
    db.session.add(hospitalization)
    db.session.flush()
    visit = Visit(id_home_hospitalization=hospitalization.id, id_designated_gp=5, visit_date=date(2026, 12, 19),
                  scheduled_at=_utc(19, 13))
    db.session.add(visit)
    db.session.flush()
    _evolution(clinical_file, _utc(18, 14), "Ingresa febril.", consultation=consultation.id, temperature="38.5")
    _evolution(clinical_file, _utc(19, 13), "Mejora.", visit=visit.id, assessment="favorable")
    db.session.commit()
    return patient


def _get(client, patient_id):
    return client.get(f"/api/patients/{patient_id}/clinical-file", headers=AUTH)


def test_shows_admission_history_and_evolutions_newest_first(client, specialist, patient_file):
    response = _get(client, patient_file.id)
    assert response.status_code == 200
    body = response.get_json()
    assert body["patient"]["id_card"] == "8673022"
    assert body["admission"] == "Ingresa por neumonía."
    assert body["clinical_history"] == "Hipertenso."
    assert [e["observations"] for e in body["evolutions"]] == ["Mejora.", "Ingresa febril."]  # CA1


def test_includes_evolutions_from_other_hospitals(client, specialist, patient_file):
    """CA2: la evolución de la visita es del centro 2 y el especialista es del hospital 1."""
    visit, consultation = _get(client, patient_file.id).get_json()["evolutions"]
    assert (visit["source"], visit["hospital"], visit["doctor"]) == ("visit", "Centro de Salud Fátima", "Dr. General")
    assert visit["assessment"] == "favorable"
    assert (consultation["source"], consultation["hospital"]) == ("consultation", "Hospital San Juan de Dios")
    assert consultation["diagnosis"] == "Neumonía"


def test_measurements_carry_their_alert(client, specialist, patient_file):
    consultation = _get(client, patient_file.id).get_json()["evolutions"][1]
    temperature = consultation["measurements"][0]
    assert (temperature["vital_sign"], temperature["value"]) == ("temperature", 38.5)
    assert temperature["alert"]["name"] == "Fiebre"


@pytest.mark.parametrize("role", ["director", "general_practitioner"])
def test_every_medical_role_can_read_it(client, login_as, patient_file, role):
    """Excepción de R04: el expediente se ve desde cualquier hospital y cualquier rol médico."""
    login_as(make_assignment(id_assignment=9, role=role, id_hospital=7))
    assert _get(client, patient_file.id).status_code == 200


def test_off_shift_can_still_read_it(client, specialist, fixed_now, patient_file):
    """CA4: fuera de turno es solo lectura, no se bloquea."""
    fixed_now(hour=3)
    assert _get(client, patient_file.id).status_code == 200


def test_unknown_patient_is_404(client, specialist, app):
    response = _get(client, 999)
    assert response.status_code == 404
    assert response.get_json()["error"] == "patient_not_found"


def test_patient_without_clinical_file_is_404(client, specialist, app):
    patient = Patient(name="Sin expediente", id_card="1234567", birthdate=date(1990, 1, 1))
    db.session.add(patient)
    db.session.commit()
    response = _get(client, patient.id)
    assert response.status_code == 404
    assert response.get_json()["error"] == "clinical_file_not_found"


def test_patient_without_evolutions_has_empty_list(client, specialist, django_tables):
    patient = Patient(name="Nuevo", id_card="7654321", birthdate=date(1990, 1, 1))
    db.session.add(patient)
    db.session.flush()
    db.session.add(ClinicalFile(id_patient=patient.id, admission="a", clinical_history="h"))
    db.session.commit()
    assert _get(client, patient.id).get_json()["evolutions"] == []


def test_requires_a_token(client, app):
    assert client.get("/api/patients/1/clinical-file").status_code == 401
