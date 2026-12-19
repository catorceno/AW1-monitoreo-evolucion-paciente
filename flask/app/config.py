import os


def _database_url():
    return (
        f"postgresql+psycopg://{os.environ.get('POSTGRES_USER')}:{os.environ.get('POSTGRES_PASSWORD')}"
        f"@{os.environ.get('POSTGRES_HOST', 'db')}:{os.environ.get('POSTGRES_PORT', 5432)}"
        f"/{os.environ.get('POSTGRES_DB')}"
    )


class Config:
    SECRET_KEY = os.environ.get("FLASK_SECRET_KEY", "solo-para-desarrollo")
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL") or _database_url()
    CORS_ALLOWED_ORIGINS = [
        o.strip() for o in os.environ.get("CORS_ALLOWED_ORIGINS", "http://localhost:3000").split(",") if o.strip()
    ]
    # Auth0: el mismo token sirve para Django y Flask (D2)
    AUTH0_DOMAIN = os.environ.get("AUTH0_DOMAIN", "")
    AUTH0_AUDIENCE = os.environ.get("AUTH0_AUDIENCE", "")
    AUTH0_EMAIL_CLAIM = os.environ.get("AUTH0_EMAIL_CLAIM", "https://vitalia-api/email")
    # Los turnos (R01) se comparan con la hora de Bolivia, igual que en Django
    TIME_ZONE = os.environ.get("TIME_ZONE", "America/La_Paz")
