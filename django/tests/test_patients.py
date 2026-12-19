"""Buscador de pacientes por CI y ficha (CA1 de HU-04)."""

import pytest


def test_search_by_id_card_prefix(login_as, specialist, make_patient):
    from datetime import date

    first = make_patient(date(1990, 1, 1), "Ana")
    second = make_patient(date(1991, 1, 1), "Luis")
    response = login_as(specialist).get(f"/api/patients?ci={first.id_card[:5]}")
    assert response.status_code == 200
    ids = [p["id"] for p in response.json()]
    assert ids == [first.id, second.id]


def test_search_without_results_is_empty(login_as, specialist, db):
    response = login_as(specialist).get("/api/patients?ci=999")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize("ci", ["", "12", "12a4"])
def test_search_needs_three_digits(login_as, specialist, ci):
    response = login_as(specialist).get(f"/api/patients?ci={ci}")
    assert response.status_code == 400
    assert response.json()["error"] == "invalid_search"


@pytest.mark.parametrize("role", ["specialist", "director", "general_practitioner"])
def test_every_role_can_search(login_as, make_assignment, adult, role):
    response = login_as(make_assignment(role)).get(f"/api/patients?ci={adult.id_card[:3]}")
    assert response.status_code == 200


def test_patient_detail(login_as, specialist, adult):
    body = login_as(specialist).get(f"/api/patients/{adult.id}").json()
    assert body["name"] == "Ana Rojas"
    assert set(body["age"]) == {"years", "months", "days"}
    assert body["sex"] == "female"


def test_unknown_patient_detail_is_404(login_as, specialist, db):
    response = login_as(specialist).get("/api/patients/999999")
    assert response.status_code == 404
    assert response.json()["error"] == "patient_not_found"
