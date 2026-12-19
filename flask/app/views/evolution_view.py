"""Modelo → JSON. Los Decimal se envían como número para que React los compare."""
from ..services import vital_sign_service


def _num(value):
    return float(value)


def vital_sign_to_dict(sign):
    return {
        "name": sign.name,
        "label": vital_sign_service.LABELS.get(sign.name, sign.name),
        "unit": sign.unit,
        "decimals": vital_sign_service.DECIMALS.get(sign.name, 0),
        "valid": {"min": _num(sign.valid_min), "max": _num(sign.valid_max)},
        "normal": {"min": _num(sign.normal_min), "max": _num(sign.normal_max)},
        "thresholds": [
            {"name": t.name, "min": _num(t.min), "max": _num(t.max), "alert_level": t.alert_level}
            for t in sign.thresholds
        ],
    }


def consultation_to_dict(consultation, has_evolution):
    return {
        "id": consultation.id,
        "patient_id": consultation.id_patient,
        "reason": consultation.reason,
        "diagnosis": consultation.diagnosis,
        "treatment": consultation.treatment,
        "recorded_at": consultation.recorded_at.isoformat() if consultation.recorded_at else None,
        "has_evolution": has_evolution,
    }


def evolution_to_dict(evolution):
    measurements = sorted(evolution.measurements, key=lambda m: m.id)
    return {
        "id": evolution.id,
        "clinical_file_id": evolution.id_clinical_file,
        "consultation_id": evolution.id_consultation,
        "visit_id": evolution.id_visit,
        "assessment": evolution.assessment,
        "observations": evolution.observations,
        "recorded_at": evolution.recorded_at.isoformat() if evolution.recorded_at else None,
        "measurements": [
            {
                "vital_sign": m.vital_sign.name,
                "label": vital_sign_service.LABELS.get(m.vital_sign.name, m.vital_sign.name),
                "unit": m.vital_sign.unit,
                "value": _num(m.value),
                "alert": vital_sign_service.classify(m.vital_sign, m.value),
            }
            for m in measurements
        ],
    }


def visit_to_dict(visit, started, has_evolution):
    hospitalization = visit.home_hospitalization
    return {
        "id": visit.id,
        "patient_id": hospitalization.consultation.id_patient,
        "hospitalization_id": hospitalization.id,
        "hospitalization_state": hospitalization.state,
        "address": hospitalization.address,
        "scheduled_at": visit.scheduled_at.isoformat(),
        "started": started,
        "has_evolution": has_evolution,
    }
