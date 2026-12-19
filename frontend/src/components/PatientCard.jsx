import { useEffect, useState } from "react";
import { DJANGO_URL } from "../config.js";
import { useApi } from "../api/useApi.js";
import { formatAge, SEX_LABEL } from "../utils/format.js";

/** Ficha del paciente (CA1 de HU-04). Sin `onClear` no se puede cambiar (HU-05). */
export default function PatientCard({ patientId, onClear }) {
  const api = useApi();
  const [state, setState] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading" });
    api(`${DJANGO_URL}/api/patients/${patientId}`, { signal: controller.signal })
      .then((patient) => setState({ status: "ok", patient }))
      .catch((err) => {
        if (err.name !== "AbortError") setState({ status: "error", message: err.message });
      });
    return () => controller.abort();
  }, [patientId, attempt, api]);

  if (state.status === "loading") return <div className="card muted">Cargando ficha…</div>;
  if (state.status === "error")
    return (
      <div className="card error">
        {state.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>
      </div>
    );

  const p = state.patient;
  return (
    <div className="card">
      <h3 className="card__title">{p.name}</h3>
      <p className="card__subtitle">CI: {p.id_card}</p>
      <dl className="card__data">
        <dt>Edad:</dt>
        <dd>{formatAge(p.age)}</dd>
        <dt>Sexo:</dt>
        <dd>{SEX_LABEL[p.sex]}</dd>
        <dt>Ocupación:</dt>
        <dd>{p.occupation}</dd>
        <dt>Contacto:</dt>
        <dd>{p.contact}</dd>
        <dt>Dirección:</dt>
        <dd>{p.address || "—"}</dd>
      </dl>
      {onClear && (
        <button className="link" onClick={onClear}>
          Cambiar paciente
        </button>
      )}
    </div>
  );
}
