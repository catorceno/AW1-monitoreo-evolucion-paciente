from ..extensions import db
from .types import BigId


class VitalSign(db.Model):
    __tablename__ = "vital_signs"

    id = db.Column("id_vital_sign", BigId, primary_key=True)
    name = db.Column(db.String(20), nullable=False, unique=True)
    unit = db.Column(db.String(5), nullable=False)
    valid_min = db.Column(db.Numeric(6, 2), nullable=False)
    valid_max = db.Column(db.Numeric(6, 2), nullable=False)
    normal_min = db.Column(db.Numeric(6, 2), nullable=False)
    normal_max = db.Column(db.Numeric(6, 2), nullable=False)

    thresholds = db.relationship("Threshold", order_by="Threshold.min", lazy="selectin")


class Threshold(db.Model):
    __tablename__ = "thresholds"

    id = db.Column("id_threshold", BigId, primary_key=True)
    id_vital_sign = db.Column(BigId, db.ForeignKey("vital_signs.id_vital_sign"), nullable=False)
    name = db.Column(db.String(50), nullable=False)
    min = db.Column(db.Numeric(6, 2), nullable=False)
    max = db.Column(db.Numeric(6, 2), nullable=False)
    alert_level = db.Column(db.SmallInteger, nullable=False)
