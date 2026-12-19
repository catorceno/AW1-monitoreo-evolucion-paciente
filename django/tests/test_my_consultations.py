"""HU-03: mis consultas. R03 (solo especialistas) y R04 (solo las suyas)."""
from datetime import timedelta

from core.models import Consultation, HomeHospitalization

from .conftest import at
from .test_hospitalizations import first_level, make_consultation  # noqa: F401 (fixture)

URL = "/api/my-consultations"


def _registered(patient, specialist, moment, with_evolution=True):
    """Consulta con su hora fija: recorded_at la pone PostgreSQL, aquí se corrige."""
    consultation = make_consultation(patient, specialist, with_evolution)
    Consultation.objects.filter(id=consultation.id).update(recorded_at=moment)
    return consultation


def test_only_mine_newest_first(login_as, specialist, make_assignment, make_patient, adult):
    """CA1: solo las del especialista, de la más reciente a la más antigua."""
    old = _registered(adult, specialist, at(8))
    new = _registered(adult, specialist, at(11))
    _registered(adult, make_assignment("specialist"), at(10))  # de otro especialista (R04)
    res = login_as(specialist).get(URL)
    assert res.status_code == 200
    body = res.json()
    assert [r["id"] for r in body["results"]] == [new.id, old.id]
    assert body["total"] == 2


def test_order_oldest_first(login_as, specialist, adult):
    old = _registered(adult, specialist, at(8))
    new = _registered(adult, specialist, at(11))
    res = login_as(specialist).get(URL, {"order": "oldest"})
    assert [r["id"] for r in res.json()["results"]] == [old.id, new.id]


def test_invalid_order(login_as, specialist):
    res = login_as(specialist).get(URL, {"order": "random"})
    assert res.status_code == 400
    assert res.json()["error"] == "invalid_order"


def test_filter_by_ci(login_as, specialist, adult, make_patient):
    """CA2: el filtro lo aplica el servidor."""
    from datetime import date

    other = make_patient(date(1985, 1, 1), "Otro paciente")
    mine = _registered(adult, specialist, at(9))
    _registered(other, specialist, at(10))
    res = login_as(specialist).get(URL, {"ci": adult.id_card[:7]})
    assert [r["id"] for r in res.json()["results"]] == [mine.id]
    assert login_as(specialist).get(URL, {"ci": "12a"}).json()["error"] == "invalid_search"


def test_paginated_in_server(login_as, specialist, adult):
    for minute in range(12):
        _registered(adult, specialist, at(8) + timedelta(minutes=minute), with_evolution=False)
    client = login_as(specialist)
    first = client.get(URL).json()
    second = client.get(URL, {"page": 2}).json()
    assert (first["pages"], first["total"], len(first["results"])) == (2, 12, 10)
    assert len(second["results"]) == 2


def test_row_shows_evolution_and_hospitalization(login_as, specialist, adult, first_level):
    """CA3: desde la lista se sabe si tiene evolución y si quedó internado."""
    with_h = _registered(adult, specialist, at(11))
    HomeHospitalization.objects.create(consultation=with_h, designated_hospital=first_level, address="Calle 1", state="active")
    without = _registered(adult, specialist, at(9), with_evolution=False)
    rows = {r["id"]: r for r in login_as(specialist).get(URL).json()["results"]}
    assert rows[with_h.id]["has_evolution"] is True
    assert rows[with_h.id]["hospitalization"]["state"] == "active"
    assert rows[without.id]["has_evolution"] is False
    assert rows[without.id]["hospitalization"] is None


def test_empty_list(login_as, specialist):
    """CA4: lista vacía, no un error."""
    body = login_as(specialist).get(URL).json()
    assert (body["results"], body["total"]) == ([], 0)


def test_only_specialist(login_as, make_assignment):
    res = login_as(make_assignment("general_practitioner")).get(URL)
    assert res.status_code == 403
