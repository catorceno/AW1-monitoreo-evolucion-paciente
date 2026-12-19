import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router";
import { FLASK_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";
import PatientCard from "../../components/PatientCard.jsx";
import PatientSearch from "../../components/PatientSearch.jsx";

const ASSESSMENT_LABEL = {
  stationary: "Estacionaria",
  expectant: "Expectante",
  favorable: "Favorable",
  unfavorable: "Desfavorable",
};
const formatDateTime = (iso) =>
  new Date(iso).toLocaleString("es-BO", { day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false });

function EvolutionItem({ evolution: e }) {
  const kind = e.source === "consultation" ? "Consulta" : "Visita domiciliaria";
  return (
    <li className="box timeline__item">
      <p className="timeline__meta">
        <strong>{formatDateTime(e.recorded_at)}</strong> · {kind}
        {e.hospital && ` · ${e.hospital}`}
        {e.doctor && <span className="muted"> · {e.doctor}</span>}
      </p>
      {e.diagnosis && (
        <p>
          <strong>Diagnóstico:</strong> {e.diagnosis}
        </p>
      )}
      {e.assessment && (
        <p>
          <strong>Valoración:</strong> {ASSESSMENT_LABEL[e.assessment] ?? e.assessment}
        </p>
      )}
      <ul className="readings">
        {e.measurements.map((m) => (
          <li key={m.vital_sign} className={`reading reading--level-${m.alert.level}`}>
            <span className="reading__label">{m.label}</span>
            <span className="reading__value">
              {m.value} {m.unit}
            </span>
            {m.alert.level > 0 && <span className="reading__alert">{m.alert.name}</span>}
          </li>
        ))}
      </ul>
      <p>{e.observations}</p>
    </li>
  );
}

/** Admisión, historia clínica y evoluciones (Flask). La ficha con la edad viene de Django. */
function ClinicalFileView({ patientId }) {
  const api = useApi();
  const [state, setState] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading" });
    api(`${FLASK_URL}/api/patients/${patientId}/clinical-file`, { signal: controller.signal })
      .then((file) => setState({ status: "ok", file }))
      .catch((err) => {
        if (err.name !== "AbortError") setState({ status: "error", message: err.message });
      });
    return () => controller.abort();
  }, [patientId, attempt, api]);

  if (state.status === "loading") return <p className="muted">Cargando expediente…</p>;
  if (state.status === "error")
    return (
      <p className="error" role="alert">
        {state.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>
      </p>
    );

  const { file } = state;
  return (
    <>
      <div className="box">
        <h2 className="box__title">Admisión</h2>
        <p>{file.admission || "—"}</p>
      </div>
      <div className="box">
        <h2 className="box__title">Historia clínica</h2>
        <p>{file.clinical_history || "—"}</p>
      </div>
      <h2>Evoluciones ({file.evolutions.length})</h2>
      {file.evolutions.length === 0 ? (
        <p className="card muted">El paciente todavía no tiene evoluciones registradas.</p>
      ) : (
        <ol className="timeline">
          {file.evolutions.map((e) => (
            <EvolutionItem key={e.id} evolution={e} />
          ))}
        </ol>
      )}
    </>
  );
}

/** HU-02: cualquier médico busca un paciente por CI y ve su expediente, aun fuera de turno (CA4). */
export default function ClinicalFile() {
  const { patientId } = useParams();
  const navigate = useNavigate();

  return (
    <>
      <h1 className="page-title">Expediente clínico</h1>
      <PatientSearch onSelect={(p) => navigate(`/expediente/${p.id}`)} />
      {patientId ? (
        <div className="file-layout">
          {/* key: al cambiar de paciente no queda nada del anterior */}
          <PatientCard key={`card-${patientId}`} patientId={patientId} />
          <div className="file-layout__main">
            <ClinicalFileView key={`file-${patientId}`} patientId={patientId} />
          </div>
        </div>
      ) : (
        <p className="muted">Escribe al menos 3 dígitos del CI para buscar al paciente.</p>
      )}
    </>
  );
}
