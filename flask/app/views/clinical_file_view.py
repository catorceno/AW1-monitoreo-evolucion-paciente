"""Expediente clínico → JSON (HU-02)."""
from .evolution_view import evolution_to_dict


def clinical_file_to_dict(patient, clinical_file, evolutions):
    return {
        "id": clinical_file.id,
        "patient": {"id": patient.id, "name": patient.name, "id_card": patient.id_card},
        "admission": clinical_file.admission,
        "clinical_history": clinical_file.clinical_history,
        "evolutions": [_entry(evolution, source) for evolution, source in evolutions],
    }


def _entry(evolution, source):
    entry = evolution_to_dict(evolution)
    entry["source"] = "consultation" if evolution.id_consultation else "visit"
    entry["hospital"] = source.get("hospital_name")
    entry["doctor"] = source.get("doctor_name")
    if evolution.id_consultation:
        entry["reason"] = source.get("reason")
        entry["diagnosis"] = source.get("diagnosis")
    return entry
