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

// R07: las 4 valoraciones de la entrevista (E1)
const ASSESSMENTS = [
  ["stationary", "Estacionaria"],
  ["expectant", "Expectante"],
  ["favorable", "Favorable"],
  ["unfavorable", "Desfavorable"],
];
const ASSESSMENT_LABEL = Object.fromEntries(ASSESSMENTS);
const BACK = "/medico-general/visitas";

const timeOf = (iso) => new Date(iso).toLocaleTimeString("es-BO", { hour: "2-digit", minute: "2-digit", hour12: false });

function Saved({ evolution }) {
  return (
    <>
      <h1 className="page-title">Evolución de la visita registrada</h1>
      <div className="card">
        <p>
          <strong>Valoración:</strong> {ASSESSMENT_LABEL[evolution.assessment]}
        </p>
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
        <Link className="btn btn--primary" to={BACK}>
          Volver a mis visitas
        </Link>
      </div>
    </>
  );
}

/** HU-10: signos vitales, valoración y observaciones de la visita. */
export default function NewVisitEvolution() {
  const { id } = useParams();
  const api = useApi();
  const navigate = useNavigate();
  const { me } = useSession();
  const [load, setLoad] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [values, setValues] = useState(EMPTY);
  const [assessment, setAssessment] = useState("");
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
    Promise.all([api(`${FLASK_URL}/api/visits/${id}`, { signal }), api(`${FLASK_URL}/api/vital-signs`, { signal })])
      .then(([visit, signs]) => setLoad({ status: "ok", visit, signs }))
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
    if (!assessment) found.assessment = "Elige una valoración."; // CA5: antes de enviar
    if (!observations.trim()) found.observations = "Ingresa las observaciones.";
    setErrors(found);
    setServerError(null);
    if (Object.keys(found).length) return;

    setSaving(true);
    try {
      const evolution = await api(`${FLASK_URL}/api/visits/${id}/evolution`, {
        method: "POST",
        body: { measurements: values, assessment, observations },
      });
      setSaved(evolution);
    } catch (err) {
      // El error queda junto al campo y lo escrito se mantiene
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
        <Link to={BACK}>Volver a mis visitas</Link>
      </p>
    );

  const { visit, signs } = load;
  if (visit.has_evolution)
    return (
      <>
        <h1 className="page-title">Visita #{visit.id}</h1>
        <p>Esta visita ya tiene su evolución registrada (una por visita).</p>
        <Link to={BACK}>Volver a mis visitas</Link>
      </>
    );

  // R18 y R11 en pantalla: el backend vuelve a comprobarlo al guardar
  const blocked = !visit.started
    ? `La visita está programada para las ${timeOf(visit.scheduled_at)}: podrás registrar desde esa hora.`
    : visit.hospitalization_state !== "active"
      ? "La internación ya está cerrada."
      : !onShift
        ? `Estás fuera de tu turno (${me.shift.start_time} a ${me.shift.end_time}): no puedes registrar.`
        : null;

  return (
    <form onSubmit={submit} noValidate>
      <h1 className="page-title">
        <button type="button" className="back" aria-label="Volver" onClick={() => navigate(BACK)}>
          ‹
        </button>
        Nueva evolución
      </h1>

      <div className="consultation__grid">
        <section aria-label="Paciente">
          <PatientCard patientId={visit.patient_id} />
          <p className="muted visit-address">
            <strong>Domicilio de la internación:</strong> {visit.address}
          </p>
        </section>

        <section aria-label="Signos vitales" className="consultation__fields">
          <VitalSignsFields signs={signs} values={values} errors={errors} onChange={change} />
          <label className="field">
            <span className="field__label">Valoración</span>
            <select
              className={`field__input${errors.assessment ? " field__input--error" : ""}`}
              value={assessment}
              onChange={(e) => {
                setAssessment(e.target.value);
                setErrors((er) => ({ ...er, assessment: undefined }));
              }}
            >
              <option value="">Valoración</option>
              {ASSESSMENTS.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
            {errors.assessment && <span className="field-error">{errors.assessment}</span>}
          </label>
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
      {blocked && (
        <p className="muted" role="status">
          {blocked}
        </p>
      )}

      <div className="actions">
        <button type="button" className="btn btn--secondary" onClick={() => navigate(BACK)}>
          Cancelar
        </button>
        <button type="submit" className="btn btn--primary" disabled={Boolean(blocked) || saving}>
          {saving ? "Guardando…" : "Guardar"}
        </button>
      </div>
    </form>
  );
}
