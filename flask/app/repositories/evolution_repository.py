from sqlalchemy.exc import IntegrityError

from ..models import Evolution, Measurement, db


def exists_for_consultation(consultation_id):
    query = db.select(Evolution.id).filter_by(id_consultation=consultation_id)
    return db.session.execute(query).first() is not None


def create(*, clinical_file_id, observations, values, consultation_id=None, visit_id=None, assessment=None):
    """Evolución y sus 6 mediciones en una sola transacción: se guardan todas o ninguna.

    `values` es {VitalSign: Decimal}. Devuelve la evolución o None si la base rechazó
    un duplicado (otro registro ganó la carrera: UNIQUE de id_consultation / id_visit).
    """
    evolution = Evolution(
        id_clinical_file=clinical_file_id,
        id_consultation=consultation_id,
        id_visit=visit_id,
        assessment=assessment,
        observations=observations,
        measurements=[Measurement(id_vital_sign=sign.id, value=value) for sign, value in values.items()],
    )
    db.session.add(evolution)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return None
    return evolution


def exists_for_visit(visit_id):
    query = db.select(Evolution.id).filter_by(id_visit=visit_id)
    return db.session.execute(query).first() is not None
