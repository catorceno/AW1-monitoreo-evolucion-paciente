from ..models import VitalSign, db

# Orden de la pantalla (diseño "Nueva evolución")
ORDER = ["temperature", "oxygen_saturation", "heart_rate", "respiratory_rate", "bp_systolic", "bp_diastolic"]


def all_signs():
    signs = db.session.execute(db.select(VitalSign)).scalars().all()
    return sorted(signs, key=lambda s: ORDER.index(s.name) if s.name in ORDER else len(ORDER))
