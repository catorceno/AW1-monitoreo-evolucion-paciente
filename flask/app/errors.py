"""Único lugar donde los errores de la aplicación se traducen a HTTP (igual que en `solucion`)."""
from flask import jsonify

from .services.exceptions import AppError


def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(error):
        return jsonify(error.to_dict()), error.status_code

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "not_found", "message": "Ruta no encontrada."}), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"error": "method_not_allowed", "message": "Método no permitido."}), 405
