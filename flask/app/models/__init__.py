"""Modelos de Flask: mapean las tablas que crea Django (D1). Flask no tiene migraciones.

Solo se declaran las columnas que Flask usa; el resto de cada tabla existe igual en PostgreSQL.
"""
from ..extensions import db
from .clinical import ClinicalFile, Consultation, Evolution, Measurement, Patient
from .vitals import Threshold, VitalSign

__all__ = ["db", "Patient", "ClinicalFile", "Consultation", "Evolution", "Measurement", "VitalSign", "Threshold"]
