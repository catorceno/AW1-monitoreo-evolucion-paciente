"""Ruta de HU-02. Solo traduce HTTP ↔ servicio; las reglas viven en services/."""
from flask import Blueprint, g, jsonify

from .auth.decorators import requires_auth
from .services import clinical_file_service
from .views.clinical_file_view import clinical_file_to_dict

bp = Blueprint("clinical_files", __name__)


@bp.get("/patients/<int:patient_id>/clinical-file")
@requires_auth(roles=list(clinical_file_service.ROLES))
def get_clinical_file(patient_id):
    """Admisión, historia clínica y todas las evoluciones, de cualquier hospital (CA1, CA2)."""
    patient, clinical_file, evolutions = clinical_file_service.get(g.assignment, patient_id)
    return jsonify(clinical_file_to_dict(patient, clinical_file, evolutions))
