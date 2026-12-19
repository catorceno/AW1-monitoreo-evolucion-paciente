from django.db import models
from django.db.models import F, Q


class VitalSign(models.Model):
    """Los 5 signos vitales (la presión arterial se guarda como 2 filas)."""

    class Name(models.TextChoices):
        TEMPERATURE = "temperature", "Temperatura"
        HEART_RATE = "heart_rate", "Frecuencia cardíaca"
        RESPIRATORY_RATE = "respiratory_rate", "Frecuencia respiratoria"
        OXYGEN_SATURATION = "oxygen_saturation", "Saturación de oxígeno"
        BP_SYSTOLIC = "bp_systolic", "Presión sistólica"
        BP_DIASTOLIC = "bp_diastolic", "Presión diastólica"

    class Unit(models.TextChoices):
        CELSIUS = "°C", "°C"
        LPM = "lpm", "lpm"
        RPM = "rpm", "rpm"
        PERCENT = "%", "%"
        MMHG = "mmHg", "mmHg"

    id = models.BigAutoField(primary_key=True, db_column="id_vital_sign")
    name = models.CharField(max_length=20, choices=Name.choices, unique=True)
    unit = models.CharField(max_length=5, choices=Unit.choices)
    valid_min = models.DecimalField(max_digits=6, decimal_places=2)
    valid_max = models.DecimalField(max_digits=6, decimal_places=2)
    normal_min = models.DecimalField(max_digits=6, decimal_places=2)
    normal_max = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        db_table = "vital_signs"
        constraints = [
            models.CheckConstraint(condition=Q(name__in=["temperature", "heart_rate", "respiratory_rate", "oxygen_saturation", "bp_systolic", "bp_diastolic"]), name="vital_signs_name_chk"),
            models.CheckConstraint(condition=Q(unit__in=["°C", "lpm", "rpm", "%", "mmHg"]), name="vital_signs_unit_chk"),
            models.CheckConstraint(condition=Q(valid_max__gt=F("valid_min")), name="vital_signs_valid_range_chk"),
            models.CheckConstraint(
                condition=Q(normal_min__gte=F("valid_min"), normal_min__lte=F("valid_max")),
                name="vital_signs_normal_min_chk",
            ),
            models.CheckConstraint(
                condition=Q(normal_max__gte=F("valid_min"), normal_max__lte=F("valid_max"), normal_max__gt=F("normal_min")),
                name="vital_signs_normal_max_chk",
            ),
        ]

    def __str__(self):
        return self.name


class Threshold(models.Model):
    """Umbral de alerta: fuera del rango normal pero dentro del válido."""

    id = models.BigAutoField(primary_key=True, db_column="id_threshold")
    vital_sign = models.ForeignKey(VitalSign, on_delete=models.CASCADE, db_column="id_vital_sign", related_name="thresholds")
    name = models.CharField(max_length=50)
    min = models.DecimalField(max_digits=6, decimal_places=2)
    max = models.DecimalField(max_digits=6, decimal_places=2)
    alert_level = models.PositiveSmallIntegerField()

    class Meta:
        db_table = "thresholds"
        constraints = [
            models.CheckConstraint(condition=Q(max__gt=F("min")), name="thresholds_range_chk"),
        ]
