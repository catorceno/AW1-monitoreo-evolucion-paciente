from flask import Flask
from flask_cors import CORS

from .config import Config
from .extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    # React vive en otro dominio: solo ese origen puede llamar a la API
    CORS(app, origins=app.config["CORS_ALLOWED_ORIGINS"])

    from .routes import bp

    app.register_blueprint(bp, url_prefix="/api")
    return app
