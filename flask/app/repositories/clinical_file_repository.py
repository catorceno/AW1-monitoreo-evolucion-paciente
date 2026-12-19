"""HU-02: el expediente clínico con todas sus evoluciones, de cualquier hospital."""
from sqlalchemy import text

from ..models import ClinicalFile, Evolution, Patient, db

# De dónde sale cada evolución: la consulta (especialista) o la visita (médico general).
# Flask no mapea médicos, asignaciones ni hospitales: los lee con SQL (D1).
_SOURCES = text(
    """
    SELECT e.id_evolution,
           c.reason, c.diagnosis,
           COALESCE(hc.name, hv.name) AS hospital_name,
           COALESCE(dc.name, dv.name) AS doctor_name
    FROM evolutions e
    LEFT JOIN consultations c ON c.id_consultation = e.id_consultation
    LEFT JOIN assignments ac ON ac.id_assignment = c.id_specialist
    LEFT JOIN visits v ON v.id_visit = e.id_visit
    LEFT JOIN assignments av ON av.id_assignment = v.id_designated_gp
    LEFT JOIN hospitals hc ON hc.id_hospital = ac.id_hospital
    LEFT JOIN hospitals hv ON hv.id_hospital = av.id_hospital
    LEFT JOIN doctors dc ON dc.id_doctor = ac.id_doctor
    LEFT JOIN doctors dv ON dv.id_doctor = av.id_doctor
    WHERE e.id_clinical_file = :clinical_file_id
    """
)


def get_patient(patient_id):
    return db.session.get(Patient, patient_id)


def get_by_patient(patient_id):
    return db.session.execute(db.select(ClinicalFile).filter_by(id_patient=patient_id)).scalar_one_or_none()


def evolutions_of(clinical_file_id):
    """Más reciente primero (CA1). Las mediciones vienen con selectin: 2 consultas en total."""
    query = (
        db.select(Evolution)
        .filter_by(id_clinical_file=clinical_file_id)
        .order_by(Evolution.recorded_at.desc(), Evolution.id.desc())
    )
    return list(db.session.execute(query).scalars())


def sources_of(clinical_file_id):
    """{id_evolution: fila con motivo, diagnóstico, hospital y médico}."""
    rows = db.session.execute(_SOURCES, {"clinical_file_id": clinical_file_id}).mappings()
    return {row["id_evolution"]: dict(row) for row in rows}
