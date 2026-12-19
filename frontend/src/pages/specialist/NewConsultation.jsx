import { useState } from "react";
import { useNavigate } from "react-router";
import { DJANGO_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";
import { useSession } from "../../auth/SessionContext.jsx";
import { isOnShift } from "../../utils/format.js";
import PatientSearch from "../../components/PatientSearch.jsx";
import PatientCard from "../../components/PatientCard.jsx";

const FIELDS = [
  { name: "reason", label: "Motivo de consulta", placeholder: "Ingrese el motivo de consulta" },
  { name: "diagnosis", label: "Diagnóstico", placeholder: "Ingrese su diagnóstico" },
  { name: "treatment", label: "Tratamiento", placeholder: "Ingrese el tratamiento" },
];

/** HU-04: el especialista busca al paciente por CI y registra la consulta. */
export default function NewConsultation() {
  const api = useApi();
  const navigate = useNavigate();
  const { me } = useSession();
  const [patient, setPatient] = useState(null);
  const [form, setForm] = useState({ reason: "", diagnosis: "", treatment: "" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState(null);
  const [saving, setSaving] = useState(false);

  const onShift = isOnShift(me.shift); // R01: fuera de turno solo se ve

  function validate() {
    const found = {};
    if (!patient) found.patient_id = "Selecciona un paciente.";
    for (const f of FIELDS) if (!form[f.name].trim()) found[f.name] = `Ingresa ${f.label.toLowerCase()}.`;
    return found;
  }

  async function submit(e) {
    e.preventDefault();
    // CA4: avisa qué falta antes de enviar
    const found = validate();
    setErrors(found);
    setServerError(null);
    if (Object.keys(found).length) return;

    setSaving(true);
    try {
      const consultation = await api(`${DJANGO_URL}/api/consultations`, {
        method: "POST",
        body: { patient_id: patient.id, ...form },
      });
      navigate(`/especialista/consultas/${consultation.id}/evolucion`, { state: { consultation } });
    } catch (err) {
      // CA4: si el servidor rechaza, lo escrito se mantiene en el formulario
      setErrors(err.fields || {});
      setServerError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="consultation" onSubmit={submit} noValidate>
      <h1 className="page-title">
        <button type="button" className="back" aria-label="Volver" onClick={() => navigate("/especialista")}>
          ‹
        </button>
        Nueva consulta
      </h1>

      <div className="consultation__grid">
        <section aria-label="Paciente">
          {patient ? (
            <PatientCard patientId={patient.id} onClear={() => setPatient(null)} />
          ) : (
            <PatientSearch onSelect={setPatient} />
          )}
          {errors.patient_id && <p className="field-error">{errors.patient_id}</p>}
        </section>

        <section aria-label="Datos de la consulta" className="consultation__fields">
          {FIELDS.map((f) => (
            <label key={f.name} className="field">
              <span className="field__label">{f.label}</span>
              <textarea
                className={`field__input${errors[f.name] ? " field__input--error" : ""}`}
                placeholder={f.placeholder}
                rows={4}
                maxLength={2000}
                value={form[f.name]}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}
              />
              {errors[f.name] && <span className="field-error">{errors[f.name]}</span>}
            </label>
          ))}
        </section>
      </div>

      {serverError && <p className="error" role="alert">{serverError}</p>}
      {!onShift && (
        <p className="muted" role="status">
          Estás fuera de tu turno ({me.shift.start_time} a {me.shift.end_time}): puedes buscar pacientes, pero no
          registrar.
        </p>
      )}

      <div className="actions">
        <button type="button" className="btn btn--secondary" onClick={() => navigate("/especialista")}>
          Cancelar
        </button>
        <button type="submit" className="btn btn--primary" disabled={!onShift || saving}>
          {saving ? "Guardando…" : "Siguiente"}
        </button>
      </div>
    </form>
  );
}
