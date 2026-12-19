from conftest import AUTH


def test_requires_token(client):
    assert client.get("/api/vital-signs").status_code == 401


def test_catalog_with_ranges_and_thresholds(client, specialist):
    res = client.get("/api/vital-signs", headers=AUTH)
    assert res.status_code == 200
    signs = res.get_json()
    assert [s["name"] for s in signs] == [
        "temperature", "oxygen_saturation", "heart_rate", "respiratory_rate", "bp_systolic", "bp_diastolic",
    ]
    temperature = signs[0]
    assert temperature["unit"] == "°C"
    assert temperature["decimals"] == 1
    assert temperature["valid"] == {"min": 30.0, "max": 45.0}
    assert temperature["normal"] == {"min": 36.0, "max": 37.5}
    assert {"name": "Fiebre", "min": 37.6, "max": 45.0, "alert_level": 2} in temperature["thresholds"]
