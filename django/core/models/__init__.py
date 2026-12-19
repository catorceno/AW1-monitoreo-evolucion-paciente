"""Modelos de Vitalia (diagrama relacional versión 6).

Django es el dueño del esquema (decisión D1): estas clases generan las
migraciones. Flask trabaja sobre las mismas tablas sin migraciones propias,
por eso cada tabla y columna tiene el nombre del diagrama (db_table, db_column).
"""

from .clinical import (
    ClinicalFile,
    Consultation,
    Evolution,
    HomeHospitalization,
    Measurement,
    Patient,
    Visit,
)
from .organization import (
    Assignment,
    AssignmentSpecialty,
    Doctor,
    Hospital,
    HospitalShift,
    HospitalSpecialty,
    Shift,
    Specialty,
)
from .vitals import Threshold, VitalSign

__all__ = [
    "Assignment",
    "AssignmentSpecialty",
    "ClinicalFile",
    "Consultation",
    "Doctor",
    "Evolution",
    "HomeHospitalization",
    "Hospital",
    "HospitalShift",
    "HospitalSpecialty",
    "Measurement",
    "Patient",
    "Shift",
    "Specialty",
    "Threshold",
    "Visit",
    "VitalSign",
]
