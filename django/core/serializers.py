"""Convierte modelos en diccionarios para JSON (equivale a la carpeta views/ de Flask).

En Django la palabra "vista" ya se usa para el controlador que atiende la
petición, por eso aquí se llaman serializadores.
"""

from .services import patient_service


def patient_summary(patient):
    """Fila del buscador."""
    return {"id": patient.id, "name": patient.name, "id_card": patient.id_card}


def patient_detail(patient):
    """Ficha del paciente en la pantalla de nueva consulta."""
    return {
        **patient_summary(patient),
        "age": patient_service.age_on(patient.birthdate),
        "sex": patient.sex,
        "occupation": patient.occupation,
        "contact": patient.contact,
        "address": patient.address,
    }


def consultation(consultation):
    return {
        "id": consultation.id,
        "patient": patient_summary(consultation.patient),
        "specialist_id": consultation.specialist_id,
        "reason": consultation.reason,
        "diagnosis": consultation.diagnosis,
        "treatment": consultation.treatment,
        "recorded_at": consultation.recorded_at.isoformat(timespec="seconds"),
    }


def hospital(hospital):
    return {"id": hospital.id, "name": hospital.name, "level": hospital.level, "level_label": hospital.get_level_display()}


def hospitalization(h):
    return {
        "id": h.id,
        "consultation_id": h.consultation_id,
        "hospital": hospital(h.designated_hospital),
        "address": h.address,
        "state": h.state,
        "state_label": h.get_state_display(),
        "start_date": h.start_date.isoformat(),
        "end_date": h.end_date.isoformat() if h.end_date else None,
    }


def evolution_summary(evolution):
    """La evolución de la consulta (la registra Flask en HU-05; aquí solo se lee)."""
    return {
        "id": evolution.id,
        "observations": evolution.observations,
        "recorded_at": evolution.recorded_at.isoformat(timespec="seconds"),
        "measurements": _measurements(evolution),
    }


def _measurements(evolution):
    order = ["temperature", "oxygen_saturation", "heart_rate", "respiratory_rate", "bp_systolic", "bp_diastolic"]
    items = sorted(evolution.measurements.all(), key=lambda m: order.index(m.vital_sign.name))
    return [
        {"vital_sign": m.vital_sign.name, "label": m.vital_sign.get_name_display(), "unit": m.vital_sign.unit,
         "value": float(m.value)}
        for m in items
    ]


def consultation_detail(c):
    """Pantalla "Detalles de la consulta": consulta, evolución e internación (si las hay)."""
    # Relación inversa uno a uno: si no existe, acceder lanza una excepción; hasattr la convierte en False
    evolution = c.evolution if hasattr(c, "evolution") else None
    home = c.home_hospitalization if hasattr(c, "home_hospitalization") else None
    return {
        **consultation(c),
        "evolution": evolution_summary(evolution) if evolution else None,
        "hospitalization": hospitalization(home) if home else None,
    }


def shift(s):
    return {
        "name": s.name,
        "label": s.get_name_display(),
        "start_time": s.start_time.strftime("%H:%M"),
        "end_time": s.end_time.strftime("%H:%M"),
    }


def visit(v):
    return {
        "id": v.id,
        "hospitalization_id": v.home_hospitalization_id,
        "gp": {"id": v.designated_gp_id, "name": v.designated_gp.doctor.name},
        "visit_date": v.visit_date.isoformat(),
        "scheduled_at": v.scheduled_at.isoformat(timespec="minutes"),
    }


def hospitalization_row(h, today_visit):
    """Fila de "Internaciones en casa activas" (HU-07): si hoy ya tiene visita, el botón se deshabilita."""
    patient = h.consultation.patient
    return {
        **hospitalization(h),
        "patient": patient_summary(patient),
        "today_visit": visit(today_visit) if today_visit else None,
    }


def gp_option(gp, busy_today):
    return {"id": gp.id, "name": gp.doctor.name, "shift": shift(gp.shift), "busy_today": busy_today}


def pending_visit(v, started):
    """Tarjeta de "Mis visitas pendientes" (HU-09)."""
    h = v.home_hospitalization
    return {
        "id": v.id,
        "visit_date": v.visit_date.isoformat(),
        "scheduled_at": v.scheduled_at.isoformat(timespec="minutes"),
        "started": started,
        "address": h.address,
        "hospitalization_id": h.id,
        "patient": patient_summary(h.consultation.patient),
    }


def gp_hospitalization_row(h):
    """Fila de "Internaciones en casa asignadas" (HU-11)."""
    return {
        **hospitalization(h),
        "patient": patient_summary(h.consultation.patient),
        "discharging_gp": {"id": h.discharging_gp_id, "name": h.discharging_gp.doctor.name} if h.discharging_gp_id else None,
    }


def my_consultation_row(c):
    """Fila de "Mis consultas" (HU-03)."""
    hospitalization = getattr(c, "home_hospitalization", None)
    return {
        "id": c.id,
        "patient": patient_summary(c.patient),
        "reason": c.reason,
        "diagnosis": c.diagnosis,
        "treatment": c.treatment,
        "recorded_at": c.recorded_at.isoformat(timespec="seconds"),
        "has_evolution": hasattr(c, "evolution"),
        "hospitalization": (
            {"id": hospitalization.id, "state": hospitalization.state, "state_label": hospitalization.get_state_display()}
            if hospitalization
            else None
        ),
    }
