"""Signos vitales: catálogo, validación (R19) e interpretación por umbrales."""
from decimal import Decimal, InvalidOperation

from ..repositories import vital_sign_repository
from .exceptions import BusinessRuleError, ValidationError

# Entrevista: la temperatura se mide con 1 decimal; el resto, en enteros
DECIMALS = {"temperature": 1}

LABELS = {
    "temperature": "Temperatura",
    "oxygen_saturation": "Saturación de oxígeno",
    "heart_rate": "Frecuencia cardíaca",
    "respiratory_rate": "Frecuencia respiratoria",
    "bp_systolic": "Presión sistólica",
    "bp_diastolic": "Presión diastólica",
}


def catalog():
    return vital_sign_repository.all_signs()


def fmt(value):
    """Decimal("37.50") → "37.5"; Decimal("40.00") → "40"."""
    text = format(Decimal(value).normalize(), "f")
    return text


def classify(sign, value):
    """Interpretación de un valor válido: nivel 0 si es normal, o el umbral en el que cae."""
    if sign.normal_min <= value <= sign.normal_max:
        return {"level": 0, "name": "Normal"}
    for threshold in sign.thresholds:
        if threshold.min <= value <= threshold.max:
            return {"level": threshold.alert_level, "name": threshold.name}
    return {"level": 0, "name": "Sin umbral"}


def _parse(raw, decimals):
    """Número con a lo sumo `decimals` decimales, o None si no lo es."""
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        return None
    try:
        value = Decimal(str(raw).strip().replace(",", "."))
    except InvalidOperation:
        return None
    if not value.is_finite() or value != value.quantize(Decimal(1).scaleb(-decimals)):
        return None
    return value


def validate_measurements(raw, extra_errors=None):
    """R19: los 6 valores, cada uno una vez, numéricos y dentro de su rango válido.

    Devuelve {VitalSign: Decimal}. `extra_errors` son errores de formato de otros campos
    (las observaciones) para devolverlos todos juntos en un solo 400.
    """
    invalid = dict(extra_errors or {})
    if not isinstance(raw, dict):
        invalid["measurements"] = "Envía los signos vitales como un objeto {nombre: valor}."
        raise ValidationError("validation_error", "Revisa los datos del formulario.", invalid)

    signs = catalog()
    known = {s.name for s in signs}
    for name in raw:
        if name not in known:
            invalid[name] = "Signo vital desconocido."

    missing, out_of_range, values = {}, {}, {}
    for sign in signs:
        raw_value = raw.get(sign.name)
        if raw_value is None or (isinstance(raw_value, str) and not raw_value.strip()):
            missing[sign.name] = f"Ingresa {LABELS.get(sign.name, sign.name).lower()}."
            continue
        decimals = DECIMALS.get(sign.name, 0)
        value = _parse(raw_value, decimals)
        if value is None:
            invalid[sign.name] = "Debe ser un número con 1 decimal como máximo." if decimals else "Debe ser un número entero."
            continue
        if not sign.valid_min <= value <= sign.valid_max:
            out_of_range[sign.name] = f"Fuera del rango válido ({fmt(sign.valid_min)} a {fmt(sign.valid_max)} {sign.unit})."
            continue
        values[sign] = value

    if invalid:
        raise ValidationError("validation_error", "Revisa los datos del formulario.", invalid)
    if missing:
        raise BusinessRuleError(
            "missing_vital_sign", "Faltan signos vitales: se registran los 6 valores.", {**missing, **out_of_range}
        )
    if out_of_range:
        raise BusinessRuleError("vital_sign_out_of_range", "Hay valores fuera de su rango válido.", out_of_range)

    by_name = {sign.name: value for sign, value in values.items()}
    if "bp_systolic" in by_name and "bp_diastolic" in by_name and by_name["bp_systolic"] <= by_name["bp_diastolic"]:
        message = "La presión sistólica debe ser mayor que la diastólica."
        raise BusinessRuleError("invalid_blood_pressure", message, {"bp_systolic": message, "bp_diastolic": message})
    return values
