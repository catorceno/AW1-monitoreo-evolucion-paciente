from ..extensions import db

# BIGINT en PostgreSQL (como Django); INTEGER en SQLite para que los tests autoincrementen
BigId = db.BigInteger().with_variant(db.Integer(), "sqlite")
