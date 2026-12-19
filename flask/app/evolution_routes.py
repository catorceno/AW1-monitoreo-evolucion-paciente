"""Rutas de HU-05. Solo traducen HTTP ↔ servicio; las reglas viven en services/."""
from flask import Blueprint, g, jsonify, request

from .auth.decorators import requires_auth
from .services import consultation_service, evolution_service, vital_sign_service
from .services.exceptions import ValidationError
from .views.evolution_view import consultation_to_dict, evolution_to_dict, vital_sign_to_dict

bp = Blueprint("evolutions", __name__)


def _json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError("invalid_json", "El cuerpo debe ser un objeto JSON.")
    return data


@bp.get("/vital-signs")
@requires_auth()
def list_vital_signs():
    """Rangos válidos, normales y umbrales: React los usa para colorear mientras se escribe (CA5)."""
    return jsonify([vital_sign_to_dict(s) for s in vital_sign_service.catalog()])


@bp.get("/consultations/<int:consultation_id>")
@requires_auth(roles=["specialist"])
def get_consultation(consultation_id):
    consultation = consultation_service.get_own(g.assignment, consultation_id)
    return jsonify(consultation_to_dict(consultation, consultation_service.has_evolution(consultation)))


@bp.post("/consultations/<int:consultation_id>/evolution")
@requires_auth(roles=["specialist"])
def create_consultation_evolution(consultation_id):
    evolution = evolution_service.create_for_consultation(g.assignment, consultation_id, _json_body())
    return jsonify(evolution_to_dict(evolution)), 201
