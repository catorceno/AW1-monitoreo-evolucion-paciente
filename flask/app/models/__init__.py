"""Modelos de Flask: mapean las tablas que crea Django (D1). Flask no tiene migraciones.

Solo se declaran las columnas que Flask usa; el resto de cada tabla existe igual en PostgreSQL.
"""
from ..extensions import db
from .clinical import ClinicalFile, Consultation, Evolution, HomeHospitalization, Measurement, Patient, Visit
from .vitals import Threshold, VitalSign

__all__ = ["db", "Patient", "ClinicalFile", "Consultation", "HomeHospitalization", "Visit", "Evolution", "Measurement", "VitalSign", "Threshold"]
