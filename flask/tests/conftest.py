"""Igual que en el práctico: SQLite en memoria + create_all, sin tocar la base real.

El token de Auth0 y la asignación se simulan: lo que se prueba son las reglas.
"""
from datetime import date, datetime, time
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

import app.auth.decorators as decorators
from app import create_app
from app.models import ClinicalFile, Consultation, Patient, Threshold, VitalSign, db
from app.services import auth_service, shift_rules

LA_PAZ = ZoneInfo("America/La_Paz")

# Mismo catálogo que la migración 0002 de Django (subconjunto de umbrales)
CATALOG = [
    ("temperature", "°C", "30", "45", "36", "37.5", [("Hipotermia", "30", "35.9", 2), ("Fiebre", "37.6", "45", 2)]),
    ("heart_rate", "lpm", "40", "200", "60", "100", [("Bradicardia", "40", "59", 2), ("Taquicardia", "101", "200", 2)]),
    ("respiratory_rate", "rpm", "1", "40", "16", "20", [("Bradipnea", "1", "15", 2), ("Taquipnea", "21", "40", 2)]),
    ("oxygen_saturation", "%", "1", "100", "95", "100", [("Hipoxia grave", "1", "85", 3), ("Hipoxia leve", "91", "94", 1)]),
    ("bp_systolic", "mmHg", "1", "190", "81", "120", [("Crisis hipertensiva", "181", "190", 3)]),
    ("bp_diastolic", "mmHg", "1", "130", "71", "79", [("Hipotensión", "1", "70", 2)]),
]

AUTH = {"Authorization": "Bearer token-de-prueba"}


@pytest.fixture
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "AUTH0_DOMAIN": "test.local"})
    with app.app_context():
        db.create_all()
        for name, unit, vmin, vmax, nmin, nmax, thresholds in CATALOG:
            sign = VitalSign(name=name, unit=unit, valid_min=Decimal(vmin), valid_max=Decimal(vmax),
                             normal_min=Decimal(nmin), normal_max=Decimal(nmax))
            db.session.add(sign)
            db.session.flush()
            for t_name, t_min, t_max, level in thresholds:
                db.session.add(Threshold(id_vital_sign=sign.id, name=t_name, min=Decimal(t_min),
                                         max=Decimal(t_max), alert_level=level))
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def make_assignment(**overrides):
    """Como la devuelve assignment_repository: un dict."""
    assignment = {
        "id_assignment": 1, "role": "specialist", "id_doctor": 1, "doctor_name": "Dra. Prueba",
        "email": "especialista@vitalia.com", "id_hospital": 1, "hospital_name": "Hospital San Juan de Dios",
        "level": "2", "shift_name": "morning", "start_time": time(7, 30), "end_time": time(13, 30),
    }
    assignment.update(overrides)
    return assignment


@pytest.fixture
def login_as(monkeypatch):
    """`login_as(make_assignment(role="director"))`: el próximo request entra con esa asignación."""

    def _login(assignment):
        monkeypatch.setattr(decorators, "verify_decode_jwt", lambda token: {"sub": "auth0|prueba"})
        monkeypatch.setattr(auth_service, "current_assignment", lambda payload: assignment)
        return assignment

    return _login


@pytest.fixture
def specialist(login_as):
    return login_as(make_assignment())


@pytest.fixture
def fixed_now(monkeypatch):
    """Fija la hora (por defecto 10:00, dentro del turno mañana)."""

    def _set(hour=10, minute=0):
        monkeypatch.setattr(shift_rules, "now_local", lambda: datetime(2026, 12, 19, hour, minute, tzinfo=LA_PAZ))

    _set()
    return _set


@pytest.fixture
def consultation(app):
    """Consulta del especialista 1, con paciente y expediente."""
    patient = Patient(name="Ana María Rojas Pérez", id_card="8673021", birthdate=date(2005, 7, 18))
    db.session.add(patient)
    db.session.flush()
    db.session.add(ClinicalFile(id_patient=patient.id))
    consultation = Consultation(id_patient=patient.id, id_specialist=1, reason="Dolor", diagnosis="Gastritis",
                                treatment="Omeprazol")
    db.session.add(consultation)
    db.session.commit()
    return consultation


@pytest.fixture
def payload():
    return {
        "observations": "Paciente estable, refiere menos dolor.",
        "measurements": {
            "temperature": 36.8, "oxygen_saturation": 97, "heart_rate": 78,
            "respiratory_rate": 18, "bp_systolic": 118, "bp_diastolic": 76,
        },
    }
