/**
 * Interpretación de un signo vital en pantalla (CA5 de HU-05 y HU-10).
 * Usa los rangos y umbrales de GET /api/vital-signs; quien decide de verdad es Flask (R19).
 */

export const ALERT_LABEL = { 0: "normal", 1: "leve", 2: "moderada", 3: "grave" };

/** "36,8" → 36.8; "" → null; "abc" → NaN */
export function parseValue(text) {
  const clean = String(text ?? "").trim().replace(",", ".");
  if (clean === "") return null;
  return /^-?\d+(\.\d+)?$/.test(clean) ? Number(clean) : NaN;
}

/**
 * Estado de un valor escrito:
 * { kind: "empty" } | { kind: "invalid", message } | { kind: "ok", level, name }
 */
export function classify(sign, text) {
  const value = parseValue(text);
  if (value === null) return { kind: "empty" };
  const decimals = sign.decimals ?? 0;
  if (Number.isNaN(value)) return { kind: "invalid", message: "Ingresa un número." };
  const fraction = (String(text).trim().replace(",", ".").split(".")[1] || "").replace(/0+$/, "");
  if (fraction.length > decimals)
    return { kind: "invalid", message: decimals ? "Máximo 1 decimal." : "Debe ser un número entero." };
  if (value < sign.valid.min || value > sign.valid.max)
    return { kind: "invalid", message: `Fuera del rango válido (${sign.valid.min} a ${sign.valid.max} ${sign.unit}).` };
  if (value >= sign.normal.min && value <= sign.normal.max) return { kind: "ok", level: 0, name: "Normal" };
  const threshold = sign.thresholds.find((t) => value >= t.min && value <= t.max);
  return threshold ? { kind: "ok", level: threshold.alert_level, name: threshold.name } : { kind: "ok", level: 0, name: "" };
}

/** Errores que bloquean el envío: vacíos, fuera de rango y presión sistólica ≤ diastólica. */
export function validateVitals(signs, values) {
  const errors = {};
  for (const sign of signs) {
    const state = classify(sign, values[sign.name]);
    if (state.kind === "empty") errors[sign.name] = `Ingresa ${sign.label.toLowerCase()}.`;
    if (state.kind === "invalid") errors[sign.name] = state.message;
  }
  const sys = parseValue(values.bp_systolic);
  const dia = parseValue(values.bp_diastolic);
  if (!errors.bp_systolic && !errors.bp_diastolic && sys !== null && dia !== null && sys <= dia) {
    errors.bp_systolic = errors.bp_diastolic = "La sistólica debe ser mayor que la diastólica.";
  }
  return errors;
}
