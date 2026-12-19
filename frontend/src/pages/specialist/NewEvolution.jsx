import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { FLASK_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";
import { useSession } from "../../auth/SessionContext.jsx";
import { isOnShift } from "../../utils/format.js";
import { ALERT_LABEL, validateVitals } from "../../utils/vitals.js";
import PatientCard from "../../components/PatientCard.jsx";
import VitalSignsFields from "../../components/VitalSignsFields.jsx";

const EMPTY = {
  temperature: "",
  oxygen_saturation: "",
  heart_rate: "",
  respiratory_rate: "",
  bp_systolic: "",
  bp_diastolic: "",
};

/** Resultado guardado: los 6 valores con su interpretación (la calcula Flask). */
function Saved({ evolution }) {
  return (
    <>
      <h1 className="page-title">Evolución registrada</h1>
      <div className="card">
        <ul className="saved">
          {evolution.measurements.map((m) => (
            <li key={m.vital_sign} className={`vital--level-${m.alert.level}`}>
              <strong>{m.label}:</strong> {m.value} {m.unit}{" "}
              <span className="vital__hint">
                {m.alert.name}
                {m.alert.level > 0 && ` (alerta ${ALERT_LABEL[m.alert.level]})`}
              </span>
            </li>
          ))}
        </ul>
        <p>
          <strong>Observaciones:</strong> {evolution.observations}
        </p>
      </div>
      <div className="actions">
        <Link className="btn btn--secondary" to="/especialista">
          Volver al inicio
        </Link>
        <Link className="btn btn--primary" to={`/especialista/consultas/${evolution.consultation_id}`}>
          Ver detalle de la consulta
        </Link>
      </div>
    </>
  );
}

/** HU-05: signos vitales y observaciones de la consulta recién registrada. */
export default function NewEvolution() {
  const { id } = useParams();
  const api = useApi();
  const navigate = useNavigate();
  const { me } = useSession();
  const [load, setLoad] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [values, setValues] = useState(EMPTY);
  const [observations, setObservations] = useState("");
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState(null);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(null);

  const onShift = isOnShift(me.shift); // R01: fuera de turno solo se ve

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    setLoad({ status: "loading" });
    Promise.all([
      api(`${FLASK_URL}/api/consultations/${id}`, { signal }),
      api(`${FLASK_URL}/api/vital-signs`, { signal }),
    ])
      .then(([consultation, signs]) => setLoad({ status: "ok", consultation, signs }))
      .catch((err) => {
        if (err.name !== "AbortError") setLoad({ status: "error", message: err.message });
      });
    return () => controller.abort();
  }, [id, attempt, api]);

  function change(name, value) {
    setValues((v) => ({ ...v, [name]: value }));
    setErrors((e) => ({ ...e, [name]: undefined }));
  }

  async function submit(e) {
    e.preventDefault();
    const found = validateVitals(load.signs, values);
    if (!observations.trim()) found.observations = "Ingresa las observaciones.";
    setErrors(found);
    setServerError(null);
    if (Object.keys(found).length) return;

    setSaving(true);
    try {
      const evolution = await api(`${FLASK_URL}/api/consultations/${id}/evolution`, {
        method: "POST",
        body: { measurements: values, observations },
      });
      setSaved(evolution);
    } catch (err) {
      // CA2: el error queda junto al campo y lo escrito se mantiene
      setErrors(err.fields || {});
      setServerError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (saved) return <Saved evolution={saved} />;
  if (load.status === "loading") return <p className="muted">Cargando…</p>;
  if (load.status === "error")
    return (
      <p className="error" role="alert">
        {load.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>{" "}
        <Link to="/especialista">Volver al inicio</Link>
      </p>
    );

  const { consultation, signs } = load;
  if (consultation.has_evolution)
    return (
      <>
        <h1 className="page-title">Consulta #{consultation.id}</h1>
        <p>Esta consulta ya tiene su evolución registrada (una por consulta).</p>
        <Link to={`/especialista/consultas/${consultation.id}`}>Ver detalle de la consulta</Link>
      </>
    );

  return (
    <form onSubmit={submit} noValidate>
      <h1 className="page-title">
        <button type="button" className="back" aria-label="Volver" onClick={() => navigate("/especialista")}>
          ‹
        </button>
        Nueva evolución
      </h1>

      <div className="consultation__grid">
        <section aria-label="Paciente">
          <PatientCard patientId={consultation.patient_id} />
        </section>

        <section aria-label="Signos vitales" className="consultation__fields">
          <VitalSignsFields signs={signs} values={values} errors={errors} onChange={change} />
          <label className="field">
            <span className="field__label">Observaciones</span>
            <textarea
              className={`field__input${errors.observations ? " field__input--error" : ""}`}
              placeholder="Ingrese sus observaciones"
              rows={4}
              maxLength={2000}
              value={observations}
              onChange={(e) => setObservations(e.target.value)}
            />
            {errors.observations && <span className="field-error">{errors.observations}</span>}
          </label>
        </section>
      </div>

      {serverError && <p className="error" role="alert">{serverError}</p>}
      {!onShift && (
        <p className="muted" role="status">
          Estás fuera de tu turno ({me.shift.start_time} a {me.shift.end_time}): no puedes registrar.
        </p>
      )}

      <div className="actions">
        <button type="button" className="btn btn--secondary" onClick={() => navigate("/especialista")}>
          Cancelar
        </button>
        <button type="submit" className="btn btn--primary" disabled={!onShift || saving}>
          {saving ? "Guardando…" : "Guardar"}
        </button>
      </div>
    </form>
  );
}
