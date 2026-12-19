from flask import Flask, jsonify
from flask_cors import CORS

from .auth.errors import AuthError
from .auth.tokens import jwks_client
from .config import Config
from .errors import register_error_handlers
from .extensions import db


def create_app(test_config=None):
    """`create_app()` en producción; los tests pasan un dict con su configuración."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    # React vive en otro dominio: solo ese origen puede llamar a la API
    CORS(app, origins=app.config["CORS_ALLOWED_ORIGINS"])
    app.extensions["auth0_jwks"] = jwks_client(app.config["AUTH0_DOMAIN"])

    @app.errorhandler(AuthError)
    def handle_auth_error(e):
        return jsonify(e.error), e.status_code

    register_error_handlers(app)

    from .clinical_file_routes import bp as clinical_file_bp
    from .evolution_routes import bp as evolution_bp
    from .routes import bp

    app.register_blueprint(bp, url_prefix="/api")
    app.register_blueprint(evolution_bp, url_prefix="/api")
    app.register_blueprint(clinical_file_bp, url_prefix="/api")
    return app
