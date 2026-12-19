"""HU-11 y HU-12: internaciones visitadas por el médico general y su cierre. Reglas R01, R11, R20, R21."""
from datetime import date

import pytest

from core.models import Evolution, HomeHospitalization, Visit

from .conftest import at
from .test_visits import center, director, gp, make_hospitalization, staff  # noqa: F401 (fixtures)

_days = iter(range(1, 28))


def visit(hospitalization, director, gp, with_evolution=True):
    """Una visita (en un día distinto cada vez, por R14 y R15), con evolución si se pide."""
    day = date(2026, 11, next(_days))
    v = Visit.objects.create(
        home_hospitalization=hospitalization, designating_director=director, designated_gp=gp,
        visit_date=day, scheduled_at=at(9, day=day),
    )
    if with_evolution:
        file = hospitalization.consultation.patient.clinical_file
        Evolution.objects.create(clinical_file=file, visit=v, assessment="favorable", observations="Estable")
    return v


@pytest.fixture
def visited(make_hospitalization, director, gp):
    h = make_hospitalization()
    visit(h, director, gp)
    return h


def close(client, hospitalization, state="discharged"):
    return client.post(f"/api/hospitalizations/{hospitalization.id}/close", {"state": state}, content_type="application/json")


# ---------- HU-11 ----------

def test_lists_only_visited_with_evolution(login_as, director, gp, staff, make_hospitalization, visited, fixed_now):
    """CA1: solo donde registró al menos una evolución"""
    pending = make_hospitalization()
    visit(pending, director, gp, with_evolution=False)
    other = make_hospitalization()
    visit(other, director, staff())
    visit(visited, director, gp)  # dos visitas a la misma: aparece una sola vez
    res = login_as(gp).get("/api/my-hospitalizations")
    assert res.status_code == 200
    body = res.json()
    assert [r["id"] for r in body["results"]] == [visited.id]
    assert body["results"][0]["patient"]["name"] == "Paciente"
    assert body["results"][0]["state"] == "active"


def test_filter_by_state(login_as, director, gp, make_hospitalization, visited, fixed_now):
    closed = make_hospitalization()
    visit(closed, director, gp)
    HomeHospitalization.objects.filter(id=closed.id).update(state="deceased", end_date=date(2026, 12, 18), discharging_gp=gp)
    client = login_as(gp)
    assert [r["id"] for r in client.get("/api/my-hospitalizations", {"state": "active"}).json()["results"]] == [visited.id]
    rows = client.get("/api/my-hospitalizations", {"state": "deceased"}).json()["results"]
    assert [r["id"] for r in rows] == [closed.id]
    assert rows[0]["discharging_gp"]["id"] == gp.id
    assert client.get("/api/my-hospitalizations", {"state": "otro"}).status_code == 400


# ---------- HU-12 ----------

def test_discharge_sets_end_date(login_as, gp, visited, fixed_now):
    """R21 / CA1"""
    res = close(login_as(gp), visited, "hospitalized")
    assert res.status_code == 200, res.json()
    assert res.json()["state"] == "hospitalized"
    visited.refresh_from_db()
    assert visited.state == "hospitalized"
    assert visited.end_date == date(2026, 12, 19)
    assert visited.discharging_gp_id == gp.id


def test_gp_without_visit_cannot_discharge(login_as, director, staff, make_hospitalization, fixed_now):
    """R20 / CA2: tampoco cuenta una visita sin evolución"""
    other_gp = staff()
    h = make_hospitalization()
    visit(h, director, other_gp, with_evolution=False)
    res = close(login_as(other_gp), h)
    assert res.status_code == 403
    assert res.json()["error"] == "no_visit_to_hospitalization"


def test_closed_hospitalization_rejects_discharge(login_as, gp, visited, fixed_now):
    """R11 / CA3"""
    client = login_as(gp)
    assert close(client, visited).status_code == 200
    res = close(client, visited, "deceased")
    assert res.status_code == 409
    assert res.json()["error"] == "hospitalization_closed"


def test_closed_hospitalization_rejects_visit(login_as, director, gp, visited, fixed_now):
    """R11 / CA3: el director ya no puede designarle una visita"""
    assert close(login_as(gp), visited).status_code == 200
    res = login_as(director).post(
        f"/api/hospitalizations/{visited.id}/visits", {"gp_id": gp.id, "scheduled_time": "11:00"},
        content_type="application/json",
    )
    assert res.status_code == 409
    assert res.json()["error"] == "hospitalization_closed"


def test_closed_leaves_director_list(login_as, director, gp, visited, fixed_now):
    """CA4"""
    assert close(login_as(gp), visited).status_code == 200
    assert login_as(director).get("/api/hospitalizations").json()["results"] == []


def test_invalid_final_state(login_as, gp, visited, fixed_now):
    """R21: "active" no es un estado final"""
    res = close(login_as(gp), visited, "active")
    assert res.status_code == 422
    assert res.json()["error"] == "invalid_final_state"


def test_out_of_shift(login_as, gp, visited, fixed_now):
    """R01 (turno mañana)"""
    fixed_now(at(15))
    res = close(login_as(gp), visited)
    assert res.status_code == 403
    assert res.json()["error"] == "out_of_shift"


def test_director_cannot_close(login_as, director, visited, fixed_now):
    """R03"""
    res = close(login_as(director), visited)
    assert res.status_code == 403
    assert res.json()["error"] == "forbidden_role"
