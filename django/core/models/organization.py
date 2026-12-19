from django.db import models
from django.db.models import F, Q

from . import _lookups  # noqa: F401  (registra __length)


class Hospital(models.Model):
    class Level(models.TextChoices):
        FIRST = "1", "1er nivel"
        FIRST_INTEGRAL = "1_integral", "1er nivel integral"
        SECOND = "2", "2do nivel"
        THIRD = "3", "3er nivel"

    id = models.BigAutoField(primary_key=True, db_column="id_hospital")
    level = models.CharField(max_length=12, choices=Level.choices)
    name = models.CharField(max_length=150)
    address = models.CharField(max_length=255)

    class Meta:
        db_table = "hospitals"
        constraints = [
            models.CheckConstraint(condition=Q(level__in=["1", "1_integral", "2", "3"]), name="hospitals_level_chk"),
        ]

    def __str__(self):
        return self.name


class Specialty(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="id_specialty")
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        db_table = "specialties"

    def __str__(self):
        return self.name


class Shift(models.Model):
    class Name(models.TextChoices):
        MORNING = "morning", "Mañana"
        AFTERNOON = "afternoon", "Tarde"
        NIGHT = "night", "Noche"

    id = models.BigAutoField(primary_key=True, db_column="id_shift")
    name = models.CharField(max_length=10, choices=Name.choices, unique=True)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        db_table = "shifts"
        constraints = [
            models.CheckConstraint(condition=Q(name__in=["morning", "afternoon", "night"]), name="shifts_name_chk"),
        ]

    def __str__(self):
        return self.name


class HospitalSpecialty(models.Model):
    """Especialidades en las que el hospital ofrece internación."""

    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, db_column="id_hospital")
    specialty = models.ForeignKey(Specialty, on_delete=models.PROTECT, db_column="id_specialty")

    class Meta:
        db_table = "hospital_specialties"
        constraints = [
            models.UniqueConstraint(fields=["hospital", "specialty"], name="hospital_specialties_uq"),
        ]


class HospitalShift(models.Model):
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, db_column="id_hospital")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, db_column="id_shift")

    class Meta:
        db_table = "hospital_shifts"
        constraints = [
            models.UniqueConstraint(fields=["hospital", "shift"], name="hospital_shifts_uq"),
        ]


class Doctor(models.Model):
    id = models.BigAutoField(primary_key=True, db_column="id_doctor")
    email = models.EmailField(unique=True)  # se compara con el correo del token de Auth0
    name = models.CharField(max_length=150)
    id_card = models.CharField(max_length=8, unique=True)
    contact = models.CharField(max_length=15)

    class Meta:
        db_table = "doctors"
        constraints = [
            models.CheckConstraint(condition=Q(id_card__length__range=(7, 8)), name="doctors_id_card_len_chk"),
            models.CheckConstraint(condition=Q(contact__length__range=(8, 15)), name="doctors_contact_len_chk"),
        ]

    def __str__(self):
        return self.name


class Assignment(models.Model):
    """Médico + hospital + turno + rol. El rol vive aquí, no en el médico."""

    class Role(models.TextChoices):
        GENERAL_PRACTITIONER = "general_practitioner", "Médico general"
        DIRECTOR = "director", "Director"
        SPECIALIST = "specialist", "Especialista"

    id = models.BigAutoField(primary_key=True, db_column="id_assignment")
    doctor = models.ForeignKey(Doctor, on_delete=models.PROTECT, db_column="id_doctor", related_name="assignments")
    hospital = models.ForeignKey(Hospital, on_delete=models.PROTECT, db_column="id_hospital")
    shift = models.ForeignKey(Shift, on_delete=models.PROTECT, db_column="id_shift")
    role = models.CharField(max_length=20, choices=Role.choices)
    hire_date = models.DateField()
    fired_date = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "assignments"
        constraints = [
            models.CheckConstraint(
                condition=Q(role__in=["general_practitioner", "director", "specialist"]), name="assignments_role_chk"
            ),
            models.CheckConstraint(
                condition=Q(fired_date__isnull=True) | Q(fired_date__gte=F("hire_date")),
                name="assignments_fired_after_hire_chk",
            ),
            # Un médico tiene una sola asignación activa (un hospital, un turno)
            models.UniqueConstraint(
                fields=["doctor"], condition=Q(fired_date__isnull=True), name="assignments_one_active_per_doctor_uq"
            ),
        ]

    def __str__(self):
        return f"{self.doctor} · {self.role} · {self.hospital}"


class AssignmentSpecialty(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, db_column="id_assignment")
    specialty = models.ForeignKey(Specialty, on_delete=models.PROTECT, db_column="id_specialty")

    class Meta:
        db_table = "assignment_specialties"
        constraints = [
            models.UniqueConstraint(fields=["assignment", "specialty"], name="assignment_specialties_uq"),
        ]
