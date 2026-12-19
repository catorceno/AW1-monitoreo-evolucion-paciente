"""Catálogo de signos vitales y umbrales (entrevistas 4 a 9, docs/entrevistas-evidencia-notas).

Es una migración de datos: el catálogo es parte del esquema, así que `migrate`
lo deja cargado en cualquier base (también en la de pruebas). Para cambiar un
rango se edita la fila en `vital_signs` (R19), no el código.
"""

from django.db import migrations

# (nombre, unidad, válido mín, válido máx, normal mín, normal máx, [(umbral, mín, máx, nivel)])
# Nivel de alerta: 1 leve (amarillo), 2 moderada (naranja), 3 grave (rojo)
CATALOG = [
    ("temperature", "°C", "30", "45", "36", "37.5", [
        ("Hipotermia", "30", "35.9", 2),
        ("Fiebre", "37.6", "45", 2),
    ]),
    ("heart_rate", "lpm", "40", "200", "60", "100", [
        ("Bradicardia", "40", "59", 2),
        ("Taquicardia", "101", "200", 2),
    ]),
    ("respiratory_rate", "rpm", "1", "40", "16", "20", [
        ("Bradipnea", "1", "15", 2),
        ("Taquipnea", "21", "40", 2),
    ]),
    ("oxygen_saturation", "%", "1", "100", "95", "100", [
        ("Hipoxia grave", "1", "85", 3),
        ("Hipoxia moderada", "86", "90", 2),
        ("Hipoxia leve", "91", "94", 1),
    ]),
    ("bp_systolic", "mmHg", "1", "190", "81", "120", [
        ("Hipotensión", "1", "80", 2),
        ("Elevada", "121", "129", 1),
        ("Hipertensión grado 1", "130", "139", 1),
        ("Hipertensión grado 2", "140", "180", 2),
        ("Crisis hipertensiva", "181", "190", 3),
    ]),
    ("bp_diastolic", "mmHg", "1", "130", "71", "79", [
        ("Hipotensión", "1", "70", 2),
        ("Hipertensión grado 1", "80", "89", 1),
        ("Hipertensión grado 2", "90", "120", 2),
        ("Crisis hipertensiva", "121", "130", 3),
    ]),
]


def load_catalog(apps, schema_editor):
    VitalSign = apps.get_model("core", "VitalSign")
    Threshold = apps.get_model("core", "Threshold")
    for name, unit, valid_min, valid_max, normal_min, normal_max, thresholds in CATALOG:
        sign, _ = VitalSign.objects.update_or_create(
            name=name,
            defaults={
                "unit": unit,
                "valid_min": valid_min,
                "valid_max": valid_max,
                "normal_min": normal_min,
                "normal_max": normal_max,
            },
        )
        Threshold.objects.filter(vital_sign=sign).delete()
        Threshold.objects.bulk_create(
            Threshold(vital_sign=sign, name=t_name, min=t_min, max=t_max, alert_level=level)
            for t_name, t_min, t_max, level in thresholds
        )


def unload_catalog(apps, schema_editor):
    apps.get_model("core", "VitalSign").objects.filter(name__in=[c[0] for c in CATALOG]).delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]

    operations = [migrations.RunPython(load_catalog, unload_catalog)]
