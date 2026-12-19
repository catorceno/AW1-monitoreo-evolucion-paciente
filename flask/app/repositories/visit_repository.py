from ..models import Visit, db


def get(visit_id):
    return db.session.get(Visit, visit_id)
