"""Fixtures comunes. Las pruebas usan una base de PostgreSQL temporal que
pytest-django crea y borra sola (test_<POSTGRES_DB>).

El token de Auth0 no se pide de verdad: `login_as` reemplaza la verificación
del JWT por un payload con el correo del médico, así se prueba todo lo demás
(asignación, rol, turno, reglas) igual que en producción.
"""

from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest
from django.conf import settings
from django.test import Client

from core.auth import decorators
from core.models import Assignment, ClinicalFile, Doctor, Hospital, Patient, Shift
from core.services import shift_rules

LA_PAZ = ZoneInfo("America/La_Paz")


def at(hour, minute=0, day=date(2026, 12, 19)):
    """Un momento del día en La Paz, para fijar la hora en las pruebas."""
    return datetime.combine(day, time(hour, minute), tzinfo=LA_PAZ)


@pytest.fixture
def shifts(db):
    return {
        "morning": Shift.objects.create(name="morning", start_time=time(7, 30), end_time=time(13, 30)),
        "afternoon": Shift.objects.create(name="afternoon", start_time=time(13, 30), end_time=time(19, 30)),
        "night": Shift.objects.create(name="night", start_time=time(19, 30), end_time=time(7, 30)),
    }


@pytest.fixture
def hospital(db):
    return Hospital.objects.create(name="Hospital San Juan de Dios", level="3", address="Santa Cruz")


@pytest.fixture
def make_assignment(shifts, hospital):
    counter = iter(range(1000000, 9999999))

    def make(role="specialist", shift="morning", fired=False, email=None):
        n = next(counter)
        doctor = Doctor.objects.create(
            email=email or f"medico{n}@vitalia.com", name=f"Médico {n}", id_card=str(n), contact="70000000"
        )
        return Assignment.objects.create(
            doctor=doctor, hospital=hospital, shift=shifts[shift], role=role,
            hire_date=date(2026, 1, 1), fired_date=date(2026, 6, 1) if fired else None,
        )

    return make


@pytest.fixture
def specialist(make_assignment):
    return make_assignment("specialist", "morning")


@pytest.fixture
def make_patient(db):
    counter = iter(range(8000000, 8999999))

    def make(birthdate, name="Paciente de prueba"):
        patient = Patient.objects.create(
            name=name, id_card=str(next(counter)), birthdate=birthdate, sex="female",
            occupation="Estudiante", contact="76468337", address="Santa Cruz",
        )
        ClinicalFile.objects.create(patient=patient, admission="-", clinical_history="-")
        return patient

    return make


@pytest.fixture
def adult(make_patient):
    return make_patient(date(1990, 5, 10), "Ana Rojas")


@pytest.fixture
def fixed_now(monkeypatch):
    """`fixed_now(at(10))` fija la hora que ven los servicios."""

    def fix(moment):
        monkeypatch.setattr(shift_rules, "now_local", lambda: moment)

    fix(at(10))  # por defecto, 10:00: dentro del turno mañana
    return fix


@pytest.fixture
def login_as(monkeypatch):
    """Devuelve un cliente HTTP autenticado como el médico de la asignación dada."""

    def login(assignment):
        payload = {settings.AUTH0_EMAIL_CLAIM: assignment.doctor.email}
        monkeypatch.setattr(decorators, "verify_decode_jwt", lambda token: payload)
        return Client(HTTP_AUTHORIZATION="Bearer token-de-prueba", HTTP_HOST="localhost")

    return login


@pytest.fixture
def valid_consultation(adult):
    return {
        "patient_id": adult.id,
        "reason": "Fiebre de tres días.",
        "diagnosis": "Neumonía adquirida en la comunidad.",
        "treatment": "Amoxicilina 500 mg cada 8 horas.",
    }


