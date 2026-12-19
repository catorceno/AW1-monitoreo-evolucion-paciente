"""HU-09: visitas pendientes del médico general."""
from datetime import date, datetime

from core.models import Evolution, HomeHospitalization, Visit

from .conftest import at
from .test_visits import center, director, gp, make_hospitalization, staff  # noqa: F401 (fixtures)


def make_visit(hospitalization, director, gp, hour, day=date(2026, 12, 19)):
    return Visit.objects.create(
        home_hospitalization=hospitalization, designating_director=director, designated_gp=gp,
        visit_date=day, scheduled_at=at(hour, day=day),
    )


def get(client, ci=None):
    return client.get("/api/visits/pending", {"ci": ci} if ci else {})


def test_lists_only_own_visits_ordered_by_time(login_as, director, gp, staff, make_hospitalization, fixed_now):
    """CA1"""
    other_gp = staff("general_practitioner", "afternoon")
    # R15: un médico tiene una visita por día de turno, así que van en días distintos
    late = make_visit(make_hospitalization(), director, gp, 12)
    early = make_visit(make_hospitalization(), director, gp, 8, day=date(2026, 12, 18))
    make_visit(make_hospitalization(), director, other_gp, 15)
    res = get(login_as(gp))
    assert res.status_code == 200
    body = res.json()
    assert [v["id"] for v in body] == [early.id, late.id]
    assert body[1]["address"] == "Av. Perimetral #570"
    assert body[1]["patient"]["name"] == "Paciente"
    assert datetime.fromisoformat(body[1]["scheduled_at"]) == at(12)


def test_started_flag(login_as, director, gp, make_hospitalization, fixed_now):
    """R18: la lista avisa si la hora ya llegó (fixed_now = 10:00)"""
    make_visit(make_hospitalization(), director, gp, 9)
    make_visit(make_hospitalization(), director, gp, 11, day=date(2026, 12, 20))
    body = get(login_as(gp)).json()
    assert [v["started"] for v in body] == [True, False]


def test_visit_with_evolution_disappears(login_as, director, gp, make_hospitalization, fixed_now):
    """CA2"""
    visit = make_visit(make_hospitalization(), director, gp, 9)
    file = visit.home_hospitalization.consultation.patient.clinical_file
    Evolution.objects.create(clinical_file=file, visit=visit, assessment="favorable", observations="Estable")
    assert get(login_as(gp)).json() == []


def test_closed_hospitalization_not_listed(login_as, director, gp, staff, make_hospitalization, fixed_now):
    """R11: una internación cerrada ya no se visita"""
    visit = make_visit(make_hospitalization(), director, gp, 9)
    HomeHospitalization.objects.filter(id=visit.home_hospitalization_id).update(
        state="discharged", end_date=date(2026, 12, 19), discharging_gp=staff()
    )
    assert get(login_as(gp)).json() == []


def test_empty_list(login_as, gp, fixed_now):
    """CA3"""
    res = get(login_as(gp))
    assert res.status_code == 200
    assert res.json() == []


def test_filter_by_ci(login_as, director, gp, make_hospitalization, fixed_now):
    a = make_visit(make_hospitalization(), director, gp, 9)
    make_visit(make_hospitalization(), director, gp, 11, day=date(2026, 12, 20))
    ci = a.home_hospitalization.consultation.patient.id_card
    assert [v["id"] for v in get(login_as(gp), ci).json()] == [a.id]
    assert get(login_as(gp), "abc").status_code == 400


def test_other_roles_forbidden(login_as, director, fixed_now):
    """R03"""
    res = get(login_as(director))
    assert res.status_code == 403
    assert res.json()["error"] == "forbidden_role"
