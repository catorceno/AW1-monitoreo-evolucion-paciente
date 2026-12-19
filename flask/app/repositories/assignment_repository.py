from sqlalchemy import text

from ..extensions import db

# Flask no tiene migraciones: lee las tablas que crea Django (D1)
_ACTIVE_BY_EMAIL = text(
    """
    SELECT a.id_assignment, a.role,
           d.id_doctor, d.name AS doctor_name, d.email,
           h.id_hospital, h.name AS hospital_name, h.level,
           s.name AS shift_name, s.start_time, s.end_time
    FROM assignments a
    JOIN doctors d ON d.id_doctor = a.id_doctor
    JOIN hospitals h ON h.id_hospital = a.id_hospital
    JOIN shifts s ON s.id_shift = a.id_shift
    WHERE lower(d.email) = lower(:email) AND a.fired_date IS NULL
    """
)


def get_active_by_email(email):
    """Asignación activa del médico con ese correo, como dict, o None."""
    row = db.session.execute(_ACTIVE_BY_EMAIL, {"email": email}).mappings().first()
    return dict(row) if row else None
