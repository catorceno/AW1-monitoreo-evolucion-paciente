from django.db import models
from django.db.models import Q
from django.db.models.functions import Now

from . import _lookups  # noqa: F401  (registra __length)
from .organization import Assignment, Hospital
from .vitals import VitalSign


class Patient(models.Model):
    class Sex(models.TextChoices):
        MALE = "male", "Masculino"
        FEMALE = "female", "Femenino"

    id = models.BigAutoField(primary_key=True, db_column="id_patient")
    name = models.CharField(max_length=150)
    id_card = models.CharField(max_length=8, unique=True)
    birthdate = models.DateField()
    sex = models.CharField(max_length=6, choices=Sex.choices)
    address = models.CharField(max_length=255, null=True, blank=True)
    occupation = models.CharField(max_length=100)
    contact = models.CharField(max_length=15)

    class Meta:
        db_table = "patients"
        constraints = [
            models.CheckConstraint(condition=Q(id_card__length__range=(7, 8)), name="patients_id_card_len_chk"),
            models.CheckConstraint(condition=Q(sex__in=["male", "female"]), name="patients_sex_chk"),
            models.CheckConstraint(condition=Q(contact__length__range=(8, 15)), name="patients_contact_len_chk"),
        ]

    def __str__(self):
        return self.name


class ClinicalFile(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="id_clinical_file")
    patient = models.OneToOneField(Patient, on_delete=models.PROTECT, db_column="id_patient", related_name="clinical_file")
    admission = models.TextField()
    clinical_history = models.TextField()
    created_at = models.DateTimeField(db_default=Now())

    class Meta:
        db_table = "clinical_files"


class Consultation(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="id_consultation")
    patient = models.ForeignKey(Patient, on_delete=models.PROTECT, db_column="id_patient", related_name="consultations")
    # Rol specialist: lo valida el servicio (R03); un CHECK no puede leer otra tabla
    specialist = models.ForeignKey(
        Assignment, on_delete=models.PROTECT, db_column="id_specialist", related_name="consultations"
    )
    reason = models.TextField()
    diagnosis = models.TextField()
    treatment = models.TextField()
    recorded_at = models.DateTimeField(db_default=Now())

    class Meta:
        db_table = "consultations"


class HomeHospitalization(models.Model):
    class State(models.TextChoices):
        ACTIVE = "active", "Activa"
        DISCHARGED = "discharged", "Alta"
        HOSPITALIZED = "hospitalized", "Hospitalización"
        DECEASED = "deceased", "Defunción"

    id = models.BigAutoField(primary_key=True, db_column="id_home_hospitalization")
    consultation = models.OneToOneField(
        Consultation, on_delete=models.PROTECT, db_column="id_consultation", related_name="home_hospitalization"
    )
    discharging_gp = models.ForeignKey(
        Assignment, on_delete=models.PROTECT, db_column="id_discharging_gp", null=True, blank=True, related_name="+"
    )
    # Nivel 1 o 1_integral: lo valida el servicio (R09)
    designated_hospital = models.ForeignKey(
        Hospital, on_delete=models.PROTECT, db_column="id_designated_hospital", related_name="home_hospitalizations"
    )
    address = models.CharField(max_length=255)  # domicilio de internación, histórico a propósito
    start_date = models.DateField(db_default=Now())
    end_date = models.DateField(null=True, blank=True)
    state = models.CharField(max_length=12, choices=State.choices, default=State.ACTIVE, db_default="active")

    class Meta:
        db_table = "home_hospitalizations"
        constraints = [
            models.CheckConstraint(
                condition=Q(state__in=["active", "discharged", "hospitalized", "deceased"]),
                name="home_hospitalizations_state_chk",
            ),
            # Activa: sin fecha de fin ni quién la cerró. Cerrada: ambos obligatorios (R21)
            models.CheckConstraint(
                condition=(
                    Q(state="active", end_date__isnull=True, discharging_gp__isnull=True)
                    | (~Q(state="active") & Q(end_date__isnull=False, discharging_gp__isnull=False))
                ),
                name="home_hospitalizations_closing_chk",
            ),
        ]


class Visit(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="id_visit")
    home_hospitalization = models.ForeignKey(
        HomeHospitalization, on_delete=models.PROTECT, db_column="id_home_hospitalization", related_name="visits"
    )
    designating_director = models.ForeignKey(
        Assignment, on_delete=models.PROTECT, db_column="id_designating_director", related_name="+"
    )
    designated_gp = models.ForeignKey(
        Assignment, on_delete=models.PROTECT, db_column="id_designated_gp", related_name="visits"
    )
    # Fecha en que empezó el turno de la visita; la llena el servicio, no el usuario
    visit_date = models.DateField()
    scheduled_at = models.DateTimeField()

    class Meta:
        db_table = "visits"
        constraints = [
            # R14: una visita por día por internación
            models.UniqueConstraint(fields=["home_hospitalization", "visit_date"], name="visits_one_per_day_uq"),
            # R15: una visita por turno por médico general
            models.UniqueConstraint(fields=["designated_gp", "visit_date"], name="visits_one_per_gp_shift_uq"),
        ]


class Evolution(models.Model):
    class Assessment(models.TextChoices):
        STATIONARY = "stationary", "Estacionaria"
        EXPECTANT = "expectant", "Expectante"
        FAVORABLE = "favorable", "Favorable"
        UNFAVORABLE = "unfavorable", "Desfavorable"

    id = models.BigAutoField(primary_key=True, db_column="id_evolution")
    clinical_file = models.ForeignKey(
        ClinicalFile, on_delete=models.PROTECT, db_column="id_clinical_file", related_name="evolutions"
    )
    consultation = models.OneToOneField(
        Consultation, on_delete=models.PROTECT, db_column="id_consultation", null=True, blank=True, related_name="evolution"
    )
    visit = models.OneToOneField(
        Visit, on_delete=models.PROTECT, db_column="id_visit", null=True, blank=True, related_name="evolution"
    )
    assessment = models.CharField(max_length=11, choices=Assessment.choices, null=True, blank=True)
    observations = models.TextField()
    recorded_at = models.DateTimeField(db_default=Now())

    class Meta:
        db_table = "evolutions"
        constraints = [
            models.CheckConstraint(
                condition=Q(assessment__isnull=True) | Q(assessment__in=["stationary", "expectant", "favorable", "unfavorable"]),
                name="evolutions_assessment_chk",
            ),
            # R16: fuente única (consulta XOR visita)
            models.CheckConstraint(
                condition=(
                    Q(consultation__isnull=False, visit__isnull=True) | Q(consultation__isnull=True, visit__isnull=False)
                ),
                name="evolutions_single_source_chk",
            ),
            # R07: la valoración solo va en la evolución de una visita
            models.CheckConstraint(
                condition=(
                    Q(consultation__isnull=False, assessment__isnull=True)
                    | Q(visit__isnull=False, assessment__isnull=False)
                ),
                name="evolutions_assessment_source_chk",
            ),
        ]


class Measurement(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="id_measurement")
    evolution = models.ForeignKey(Evolution, on_delete=models.CASCADE, db_column="id_evolution", related_name="measurements")
    vital_sign = models.ForeignKey(VitalSign, on_delete=models.PROTECT, db_column="id_vital_sign")
    value = models.DecimalField(max_digits=6, decimal_places=2)

    class Meta:
        db_table = "measurements"
        constraints = [
            # R19: cada signo vital una sola vez por evolución
            models.UniqueConstraint(fields=["evolution", "vital_sign"], name="measurements_one_per_sign_uq"),
        ]
