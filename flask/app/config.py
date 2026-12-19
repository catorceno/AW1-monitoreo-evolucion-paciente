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
