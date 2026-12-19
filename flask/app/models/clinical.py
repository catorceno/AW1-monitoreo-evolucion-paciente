from ..extensions import db
from .types import BigId


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column("id_patient", BigId, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    id_card = db.Column(db.String(8), nullable=False, unique=True)
    birthdate = db.Column(db.Date, nullable=False)


class ClinicalFile(db.Model):
    __tablename__ = "clinical_files"

    id = db.Column("id_clinical_file", BigId, primary_key=True)
    id_patient = db.Column(BigId, db.ForeignKey("patients.id_patient"), nullable=False, unique=True)
    admission = db.Column(db.Text, nullable=False, default="")  # HU-02
    clinical_history = db.Column(db.Text, nullable=False, default="")


class Consultation(db.Model):
    __tablename__ = "consultations"

    id = db.Column("id_consultation", BigId, primary_key=True)
    id_patient = db.Column(BigId, db.ForeignKey("patients.id_patient"), nullable=False)
    # Apunta a assignments; Flask no mapea esa tabla (la lee con SQL en assignment_repository)
    id_specialist = db.Column(BigId, nullable=False)
    reason = db.Column(db.Text, nullable=False)
    diagnosis = db.Column(db.Text, nullable=False)
    treatment = db.Column(db.Text, nullable=False)
    recorded_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    patient = db.relationship("Patient")


class HomeHospitalization(db.Model):
    __tablename__ = "home_hospitalizations"

    id = db.Column("id_home_hospitalization", BigId, primary_key=True)
    id_consultation = db.Column(BigId, db.ForeignKey("consultations.id_consultation"), nullable=False, unique=True)
    address = db.Column(db.String(255), nullable=False)
    state = db.Column(db.String(12), nullable=False, default="active")

    consultation = db.relationship("Consultation")


class Visit(db.Model):
    __tablename__ = "visits"

    id = db.Column("id_visit", BigId, primary_key=True)
    id_home_hospitalization = db.Column(
        BigId, db.ForeignKey("home_hospitalizations.id_home_hospitalization"), nullable=False
    )
    # Apunta a assignments, igual que id_specialist de la consulta
    id_designated_gp = db.Column(BigId, nullable=False)
    visit_date = db.Column(db.Date, nullable=False)
    scheduled_at = db.Column(db.DateTime(timezone=True), nullable=False)

    home_hospitalization = db.relationship("HomeHospitalization")


class Evolution(db.Model):
    __tablename__ = "evolutions"

    id = db.Column("id_evolution", BigId, primary_key=True)
    id_clinical_file = db.Column(BigId, db.ForeignKey("clinical_files.id_clinical_file"), nullable=False)
    id_consultation = db.Column(BigId, db.ForeignKey("consultations.id_consultation"), unique=True)
    id_visit = db.Column(BigId, db.ForeignKey("visits.id_visit"), unique=True)  # HU-10
    assessment = db.Column(db.String(11))
    observations = db.Column(db.Text, nullable=False)
    recorded_at = db.Column(db.DateTime(timezone=True), nullable=False, server_default=db.func.now())

    measurements = db.relationship("Measurement", lazy="selectin", cascade="all, delete-orphan")


class Measurement(db.Model):
    __tablename__ = "measurements"
    __table_args__ = (db.UniqueConstraint("id_evolution", "id_vital_sign", name="measurements_one_per_sign_uq"),)

    id = db.Column("id_measurement", BigId, primary_key=True)
    id_evolution = db.Column(BigId, db.ForeignKey("evolutions.id_evolution"), nullable=False)
    id_vital_sign = db.Column(BigId, db.ForeignKey("vital_signs.id_vital_sign"), nullable=False)
    value = db.Column(db.Numeric(6, 2), nullable=False)

    vital_sign = db.relationship("VitalSign", lazy="joined")
