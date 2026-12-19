"""HU-05 y sus reglas: R01, R03, R06, R07, R16, R19."""
from conftest import AUTH, make_assignment


def post(client, consultation_id, body):
    return client.post(f"/api/consultations/{consultation_id}/evolution", json=body, headers=AUTH)


def test_registers_evolution_with_six_measurements(client, specialist, fixed_now, consultation, payload):
    res = post(client, consultation.id, payload)
    assert res.status_code == 201, res.get_json()
    body = res.get_json()
    assert body["consultation_id"] == consultation.id
    assert body["visit_id"] is None
    assert body["assessment"] is None
    assert body["observations"] == payload["observations"]
    assert len(body["measurements"]) == 6
    temperature = next(m for m in body["measurements"] if m["vital_sign"] == "temperature")
    assert temperature["value"] == 36.8
    assert temperature["alert"] == {"level": 0, "name": "Normal"}


def test_measurement_is_classified_by_threshold(client, specialist, fixed_now, consultation, payload):
    payload["measurements"]["oxygen_saturation"] = 80
    body = post(client, consultation.id, payload).get_json()
    saturation = next(m for m in body["measurements"] if m["vital_sign"] == "oxygen_saturation")
    assert saturation["alert"] == {"level": 3, "name": "Hipoxia grave"}


def test_second_consultation_evolution_rejected(client, specialist, fixed_now, consultation, payload):
    """R06"""
    assert post(client, consultation.id, payload).status_code == 201
    res = post(client, consultation.id, payload)
    assert res.status_code == 409
    assert res.get_json()["error"] == "consultation_evolution_exists"


def test_consultation_evolution_without_assessment(client, specialist, fixed_now, consultation, payload):
    """R07"""
    res = post(client, consultation.id, {**payload, "assessment": "favorable"})
    assert res.status_code == 422
    assert res.get_json()["error"] == "assessment_not_allowed"


def test_evolution_single_source(client, specialist, fixed_now, consultation, payload):
    """R16"""
    res = post(client, consultation.id, {**payload, "visit_id": 7})
    assert res.status_code == 422
    assert res.get_json()["error"] == "invalid_evolution_source"


def test_missing_vital_sign(client, specialist, fixed_now, consultation, payload):
    """R19"""
    del payload["measurements"]["heart_rate"]
    payload["measurements"]["bp_diastolic"] = ""
    res = post(client, consultation.id, payload)
    assert res.status_code == 422
    body = res.get_json()
    assert body["error"] == "missing_vital_sign"
    assert set(body["fields"]) == {"heart_rate", "bp_diastolic"}


def test_value_out_of_range(client, specialist, fixed_now, consultation, payload):
    """R19: el rango sale de la tabla vital_signs"""
    payload["measurements"]["temperature"] = 46
    payload["measurements"]["oxygen_saturation"] = 101
    res = post(client, consultation.id, payload)
    assert res.status_code == 422
    body = res.get_json()
    assert body["error"] == "vital_sign_out_of_range"
    assert body["fields"]["temperature"] == "Fuera del rango válido (30 a 45 °C)."
    assert set(body["fields"]) == {"temperature", "oxygen_saturation"}


def test_range_limits_are_valid(client, specialist, fixed_now, consultation, payload):
    payload["measurements"]["temperature"] = 45
    payload["measurements"]["heart_rate"] = 40
    assert post(client, consultation.id, payload).status_code == 201


def test_systolic_lower_than_diastolic(client, specialist, fixed_now, consultation, payload):
    """R19 (agregada): la sistólica debe ser mayor que la diastólica"""
    payload["measurements"]["bp_systolic"] = 70
    payload["measurements"]["bp_diastolic"] = 75
    res = post(client, consultation.id, payload)
    assert res.status_code == 422
    assert res.get_json()["error"] == "invalid_blood_pressure"


def test_format_errors_return_400_with_fields(client, specialist, fixed_now, consultation, payload):
    payload["measurements"]["heart_rate"] = 78.5  # entero
    payload["measurements"]["temperature"] = 36.85  # 1 decimal
    payload["measurements"]["glucose"] = 90  # no existe
    payload["observations"] = "   "
    res = post(client, consultation.id, payload)
    assert res.status_code == 400
    assert set(res.get_json()["fields"]) == {"heart_rate", "temperature", "glucose", "observations"}


def test_decimal_comma_accepted(client, specialist, fixed_now, consultation, payload):
    payload["measurements"]["temperature"] = "36,9"
    assert post(client, consultation.id, payload).status_code == 201


def test_out_of_shift_rejected(client, specialist, fixed_now, consultation, payload):
    """R01"""
    fixed_now(14, 0)
    res = post(client, consultation.id, payload)
    assert res.status_code == 403
    assert res.get_json()["error"] == "out_of_shift"


def test_night_shift_crosses_midnight(client, login_as, fixed_now, consultation, payload):
    """R01: el turno noche (19:30 a 07:30) sigue vigente a las 2 AM"""
    from datetime import time

    login_as(make_assignment(shift_name="night", start_time=time(19, 30), end_time=time(7, 30)))
    fixed_now(2, 0)
    assert post(client, consultation.id, payload).status_code == 201


def test_only_specialist(client, login_as, fixed_now, consultation, payload):
    """R03"""
    login_as(make_assignment(role="general_practitioner"))
    res = post(client, consultation.id, payload)
    assert res.status_code == 403
    assert res.get_json()["error"] == "forbidden_role"


def test_only_consultation_owner(client, login_as, fixed_now, consultation, payload):
    login_as(make_assignment(id_assignment=99))
    res = post(client, consultation.id, payload)
    assert res.status_code == 403
    assert res.get_json()["error"] == "not_consultation_owner"


def test_consultation_not_found(client, specialist, fixed_now, payload):
    res = post(client, 12345, payload)
    assert res.status_code == 404
    assert res.get_json()["error"] == "consultation_not_found"


def test_invalid_json(client, specialist, fixed_now, consultation):
    res = client.post(f"/api/consultations/{consultation.id}/evolution", data="hola", headers=AUTH)
    assert res.status_code == 400
    assert res.get_json()["error"] == "invalid_json"


def test_get_consultation_reports_evolution(client, specialist, fixed_now, consultation, payload):
    url = f"/api/consultations/{consultation.id}"
    assert client.get(url, headers=AUTH).get_json()["has_evolution"] is False
    post(client, consultation.id, payload)
    body = client.get(url, headers=AUTH).get_json()
    assert body["has_evolution"] is True
    assert body["patient_id"] == consultation.id_patient
