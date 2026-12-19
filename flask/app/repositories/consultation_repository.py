from ..models import ClinicalFile, Consultation, db


def get(consultation_id):
    return db.session.get(Consultation, consultation_id)


def clinical_file_of(patient_id):
    return db.session.execute(db.select(ClinicalFile).filter_by(id_patient=patient_id)).scalar_one_or_none()
