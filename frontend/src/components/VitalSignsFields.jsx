import { ALERT_LABEL, classify } from "../utils/vitals.js";

/** Un campo: se pinta según el umbral mientras se escribe, sin bloquear (CA5). */
function VitalInput({ sign, value, error, onChange, placeholder }) {
  const state = classify(sign, value);
  const level = state.kind === "ok" ? `vital--level-${state.level}` : state.kind === "invalid" ? "vital--invalid" : "";
  const hint = error || (state.kind === "invalid" ? state.message : state.kind === "ok" ? state.name : "");

  return (
    <div className={`vital ${level}`}>
      <div className="vital__row">
        <input
          className="field__input vital__input"
          inputMode={sign.decimals ? "decimal" : "numeric"}
          placeholder={placeholder}
          aria-label={sign.label}
          aria-invalid={Boolean(error) || state.kind === "invalid"}
          value={value}
          onChange={(e) => onChange(sign.name, e.target.value)}
        />
        <span className="vital__unit">{sign.unit}</span>
      </div>
      {hint && (
        <span className={`vital__hint${error ? " field-error" : ""}`}>
          {hint}
          {!error && state.kind === "ok" && state.level > 0 && ` (alerta ${ALERT_LABEL[state.level]})`}
        </span>
      )}
    </div>
  );
}

/**
 * Los 6 valores de una evolución, como en el diseño "Nueva evolución".
 * Lo reutiliza HU-10 (evolución de la visita).
 */
export default function VitalSignsFields({ signs, values, errors, onChange }) {
  const byName = Object.fromEntries(signs.map((s) => [s.name, s]));
  const single = ["temperature", "oxygen_saturation", "heart_rate", "respiratory_rate"].filter((n) => byName[n]);

  return (
    <div className="vitals">
      {single.map((name) => (
        <label key={name} className="field">
          <span className="field__label">{byName[name].label}</span>
          <VitalInput sign={byName[name]} value={values[name]} error={errors[name]} onChange={onChange} />
        </label>
      ))}
      {byName.bp_systolic && byName.bp_diastolic && (
        <fieldset className="field vitals__bp">
          <legend className="field__label">Presión arterial (SYS / DIA)</legend>
          <div className="vitals__bp-inputs">
            <VitalInput
              sign={byName.bp_systolic}
              value={values.bp_systolic}
              error={errors.bp_systolic}
              onChange={onChange}
              placeholder="SYS"
            />
            <span className="vitals__slash">/</span>
            <VitalInput
              sign={byName.bp_diastolic}
              value={values.bp_diastolic}
              error={errors.bp_diastolic}
              onChange={onChange}
              placeholder="DIA"
            />
          </div>
        </fieldset>
      )}
    </div>
  );
}
