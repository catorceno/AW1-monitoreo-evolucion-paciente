from flask import Flask, jsonify
from flask_cors import CORS

from .auth.errors import AuthError
from .auth.tokens import jwks_client
from .config import Config
from .extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    # React vive en otro dominio: solo ese origen puede llamar a la API
    CORS(app, origins=app.config["CORS_ALLOWED_ORIGINS"])
    app.extensions["auth0_jwks"] = jwks_client(app.config["AUTH0_DOMAIN"])

    @app.errorhandler(AuthError)
    def handle_auth_error(e):
        return jsonify(e.error), e.status_code

    from .routes import bp

    app.register_blueprint(bp, url_prefix="/api")
    return app
