"""HU-07 y HU-08: lista del director y designación de la visita. Reglas R01, R11 a R15."""
from datetime import date, timedelta
from itertools import count

import pytest

from core.models import Assignment, Consultation, Doctor, HomeHospitalization, Hospital, HospitalShift, Visit

from .conftest import at

_ids = count(2000000)


@pytest.fixture
def center(shifts):
    center = Hospital.objects.create(name="Centro de Salud Fátima", level="1_integral", address="Santa Cruz")
    for shift in shifts.values():
        HospitalShift.objects.create(hospital=center, shift=shift)
    return center


@pytest.fixture
def staff(shifts, center):
    def make(role="general_practitioner", shift="morning", hospital=None, fired=False):
        n = next(_ids)
        doctor = Doctor.objects.create(email=f"m{n}@vitalia.com", name=f"Médico {n}", id_card=str(n), contact="70000000")
        return Assignment.objects.create(
            doctor=doctor, hospital=hospital or center, shift=shifts[shift], role=role,
            hire_date=date(2026, 1, 1), fired_date=date(2026, 6, 1) if fired else None,
        )

    return make


@pytest.fixture
def director(staff):
    return staff("director", "morning")


@pytest.fixture
def gp(staff):
    return staff("general_practitioner", "morning")


@pytest.fixture
def make_hospitalization(specialist, make_patient, center):
    def make(hospital=None, state="active", ci_name="Paciente"):
        patient = make_patient(date(1990, 1, 1), ci_name)
        consultation = Consultation.objects.create(
            patient=patient, specialist=specialist, reason="r", diagnosis="d", treatment="t"
        )
        return HomeHospitalization.objects.create(
            consultation=consultation, designated_hospital=hospital or center, address="Av. Perimetral #570"
        )

    return make


@pytest.fixture
def hospitalization(make_hospitalization):
    return make_hospitalization()


def designate(client, hospitalization, gp, hhmm="11:00"):
    return client.post(
        f"/api/hospitalizations/{hospitalization.id}/visits",
        {"gp_id": gp.id, "scheduled_time": hhmm},
        content_type="application/json",
    )


# ---------- HU-07: lista ----------

def test_director_sees_only_active_of_own_center(login_as, director, make_hospitalization, hospital, staff, fixed_now):
    """R12 / CA1"""
    mine = make_hospitalization()
    make_hospitalization(hospital=Hospital.objects.create(name="Otro", level="1", address="x"))
    closed = make_hospitalization()
    HomeHospitalization.objects.filter(id=closed.id).update(
        state="discharged", end_date=date(2026, 12, 18), discharging_gp=staff()
    )
    data = login_as(director).get("/api/hospitalizations").json()
    assert [r["id"] for r in data["results"]] == [mine.id]
    assert data["total"] == 1


def test_list_is_paginated(login_as, director, make_hospitalization, fixed_now):
    for _ in range(12):
        make_hospitalization()
    client = login_as(director)
    first = client.get("/api/hospitalizations").json()
    second = client.get("/api/hospitalizations?page=2").json()
    assert (first["pages"], first["total"], len(first["results"]), len(second["results"])) == (2, 12, 10, 2)


def test_list_filters_by_ci(login_as, director, make_hospitalization, fixed_now):
    target = make_hospitalization()
    make_hospitalization()
    ci = target.consultation.patient.id_card
    data = login_as(director).get(f"/api/hospitalizations?ci={ci}").json()
    assert [r["id"] for r in data["results"]] == [target.id]


def test_list_marks_today_visit(login_as, director, gp, hospitalization, fixed_now):
    """CA2 y CA3 de HU-07"""
    client = login_as(director)
    assert client.get("/api/hospitalizations").json()["results"][0]["today_visit"] is None
    assert designate(client, hospitalization, gp).status_code == 201
    row = client.get("/api/hospitalizations").json()["results"][0]
    assert row["today_visit"]["gp"]["id"] == gp.id


def test_director_cannot_see_other_center(login_as, director, make_hospitalization, fixed_now):
    """CA4 de HU-07"""
    other = make_hospitalization(hospital=Hospital.objects.create(name="Otro", level="1", address="x"))
    res = login_as(director).get(f"/api/hospitalizations/{other.id}")
    assert res.status_code == 403
    assert res.json()["error"] == "hospitalization_not_in_your_center"


def test_only_director_lists(login_as, gp):
    res = login_as(gp).get("/api/hospitalizations")
    assert res.status_code == 403


def test_gp_list_marks_busy(login_as, director, gp, staff, hospitalization, fixed_now):
    staff("general_practitioner", "morning", fired=True)
    staff("specialist", "morning")
    client = login_as(director)
    designate(client, hospitalization, gp)
    options = client.get("/api/general-practitioners").json()
    assert [(o["id"], o["busy_today"]) for o in options] == [(gp.id, True)]


# ---------- HU-08: designar ----------

def test_designates_visit(login_as, director, gp, hospitalization, fixed_now):
    res = designate(login_as(director), hospitalization, gp, "11:30")
    assert res.status_code == 201, res.json()
    data = res.json()
    assert data["visit_date"] == "2026-12-19"
    assert data["scheduled_at"].startswith("2026-12-19T11:30")
    assert data["gp"]["id"] == gp.id


def test_second_visit_same_day_rejected(login_as, director, gp, staff, hospitalization, fixed_now):
    """R14"""
    client = login_as(director)
    assert designate(client, hospitalization, gp).status_code == 201
    res = designate(client, hospitalization, staff())
    assert res.status_code == 409
    assert res.json()["error"] == "visit_already_scheduled_today"


def test_gp_one_visit_per_shift(login_as, director, gp, make_hospitalization, fixed_now):
    """R15"""
    client = login_as(director)
    assert designate(client, make_hospitalization(), gp).status_code == 201
    res = designate(client, make_hospitalization(), gp)
    assert res.status_code == 409
    assert res.json()["error"] == "doctor_already_has_visit"


@pytest.mark.parametrize(
    "kind",
    ["not_gp", "fired", "other_center", "off_shift"],
)
def test_invalid_designated_doctor(login_as, director, staff, hospitalization, fixed_now, kind):
    """R13: médico general, activo, del mismo centro y de turno a esa hora"""
    other = Hospital.objects.create(name="Otro", level="1", address="x")
    doctor = {
        "not_gp": lambda: staff("specialist"),
        "fired": lambda: staff(fired=True),
        "other_center": lambda: staff(hospital=other),
        "off_shift": lambda: staff(shift="afternoon"),
    }[kind]()
    res = designate(login_as(director), hospitalization, doctor, "11:00")
    assert res.status_code == 422
    assert res.json()["error"] == "invalid_designated_doctor"


def test_night_visit_counts_for_the_day_the_shift_started(login_as, staff, hospitalization, fixed_now):
    """CA5: director de noche a las 23:00 designa una visita a las 02:00 → cuenta para el 19"""
    director = staff("director", "night")
    night_gp = staff("general_practitioner", "night")
    fixed_now(at(23))
    res = designate(login_as(director), hospitalization, night_gp, "02:00")
    assert res.status_code == 201, res.json()
    assert res.json()["visit_date"] == "2026-12-19"
    assert res.json()["scheduled_at"].startswith("2026-12-20T02:00")


def test_after_midnight_still_same_day(login_as, staff, hospitalization, fixed_now):
    """CA5: a las 02:30 del 20, el turno noche sigue siendo el día 19 (R14 lo ve como el mismo día)"""
    director = staff("director", "night")
    night_gp = staff("general_practitioner", "night")
    Visit.objects.create(
        home_hospitalization=hospitalization, designating_director=director, designated_gp=night_gp,
        visit_date=date(2026, 12, 19), scheduled_at=at(21),
    )
    fixed_now(at(2, 30, day=date(2026, 12, 20)))
    res = designate(login_as(director), hospitalization, staff("general_practitioner", "night"), "05:00")
    assert res.status_code == 409
    assert res.json()["error"] == "visit_already_scheduled_today"


def test_scheduled_time_passed(login_as, director, gp, hospitalization, fixed_now):
    res = designate(login_as(director), hospitalization, gp, "08:00")  # son las 10:00
    assert res.status_code == 422
    assert res.json()["error"] == "scheduled_time_passed"


def test_closed_hospitalization_rejects_visit(login_as, director, gp, staff, hospitalization, fixed_now):
    """R11"""
    HomeHospitalization.objects.filter(id=hospitalization.id).update(
        state="deceased", end_date=date(2026, 12, 18), discharging_gp=staff()
    )
    res = designate(login_as(director), hospitalization, gp)
    assert res.status_code == 409
    assert res.json()["error"] == "hospitalization_closed"


def test_director_cannot_assign_other_center(login_as, director, gp, make_hospitalization, fixed_now):
    """R12"""
    other = make_hospitalization(hospital=Hospital.objects.create(name="Otro", level="1", address="x"))
    res = designate(login_as(director), other, gp)
    assert res.status_code == 403
    assert res.json()["error"] == "hospitalization_not_in_your_center"


def test_director_out_of_shift(login_as, director, gp, hospitalization, fixed_now):
    """R01"""
    fixed_now(at(15))
    res = designate(login_as(director), hospitalization, gp, "16:00")
    assert res.status_code == 403
    assert res.json()["error"] == "out_of_shift"


def test_validation(login_as, director, hospitalization, fixed_now):
    res = login_as(director).post(
        f"/api/hospitalizations/{hospitalization.id}/visits", {"gp_id": "x", "scheduled_time": "25:00"},
        content_type="application/json",
    )
    assert res.status_code == 400
    assert set(res.json()["fields"]) == {"gp_id", "scheduled_time"}
