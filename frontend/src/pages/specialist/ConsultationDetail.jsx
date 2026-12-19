import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { DJANGO_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";
import { useSession } from "../../auth/SessionContext.jsx";
import { isOnShift } from "../../utils/format.js";
import PatientCard from "../../components/PatientCard.jsx";
import HospitalizationModal from "../../components/HospitalizationModal.jsx";

const formatDate = (iso) => (iso ? iso.split("-").reverse().join("/") : "-");

function HospitalizationCard({ hospitalization: h }) {
  if (!h) return <div className="card card--empty">Sin internación en casa registrada aún</div>;
  return (
    <div className="card">
      <h3 className="card__title">{h.hospital.name}</h3>
      <dl className="card__data">
        <dt>Estado:</dt>
        <dd>{h.state_label}</dd>
        <dt>Fecha ingreso:</dt>
        <dd>{formatDate(h.start_date)}</dd>
        <dt>Fecha fin:</dt>
        <dd>{formatDate(h.end_date)}</dd>
        <dt>Dirección:</dt>
        <dd>{h.address}</dd>
      </dl>
    </div>
  );
}

function EvolutionBox({ consultationId, evolution }) {
  if (!evolution)
    return (
      <div className="box">
        <h3 className="box__title">Evolución</h3>
        <p className="muted">
          Aún no tiene evolución. <Link to={`/especialista/consultas/${consultationId}/evolucion`}>Registrarla</Link>
        </p>
      </div>
    );
  return (
    <div className="box">
      <h3 className="box__title">Evolución</h3>
      <ul className="saved">
        {evolution.measurements.map((m) => (
          <li key={m.vital_sign}>
            <strong>{m.label}:</strong> {m.value} {m.unit}
          </li>
        ))}
      </ul>
      <p>{evolution.observations}</p>
    </div>
  );
}

/** Detalles de la consulta (HU-03 CA3) con el botón "+ Internación en casa" (HU-06). */
export default function ConsultationDetail() {
  const { id } = useParams();
  const api = useApi();
  const navigate = useNavigate();
  const { me } = useSession();
  const [state, setState] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [modalOpen, setModalOpen] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    setState({ status: "loading" });
    api(`${DJANGO_URL}/api/consultations/${id}`, { signal: controller.signal })
      .then((consultation) => setState({ status: "ok", consultation }))
      .catch((err) => {
        if (err.name !== "AbortError") setState({ status: "error", message: err.message });
      });
    return () => controller.abort();
  }, [id, attempt, api]);

  if (state.status === "loading") return <p className="muted">Cargando…</p>;
  if (state.status === "error")
    return (
      <p className="error" role="alert">
        {state.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>
      </p>
    );

  const c = state.consultation;
  // CA2: sin botón si ya hay internación; además hace falta la evolución y estar en turno (R01)
  const canHospitalize = c.evolution && !c.hospitalization;
  const onShift = isOnShift(me.shift);

  return (
    <>
      <div className="page-header">
        <h1 className="page-title">
          <button type="button" className="back" aria-label="Volver" onClick={() => navigate("/especialista")}>
            ‹
          </button>
          Detalles de la consulta
        </h1>
        {canHospitalize && (
          <button className="btn btn--primary" disabled={!onShift} onClick={() => setModalOpen(true)}>
            + Internación en casa
          </button>
        )}
      </div>
      {canHospitalize && !onShift && (
        <p className="muted" role="status">
          Estás fuera de tu turno ({me.shift.start_time} a {me.shift.end_time}): no puedes internar.
        </p>
      )}

      <div className="consultation__grid">
        <section className="consultation__side">
          <PatientCard patientId={c.patient.id} />
          <HospitalizationCard hospitalization={c.hospitalization} />
        </section>
        <section className="consultation__fields">
          <div className="box">
            <h3 className="box__title">Motivo de consulta</h3>
            <p>{c.reason}</p>
          </div>
          <div className="box">
            <h3 className="box__title">Diagnóstico</h3>
            <p>{c.diagnosis}</p>
          </div>
          <div className="box">
            <h3 className="box__title">Tratamiento</h3>
            <p>{c.treatment}</p>
          </div>
          <EvolutionBox consultationId={c.id} evolution={c.evolution} />
        </section>
      </div>

      {modalOpen && (
        <HospitalizationModal
          consultationId={c.id}
          onClose={() => setModalOpen(false)}
          onSaved={(hospitalization) => {
            setModalOpen(false);
            setState({ status: "ok", consultation: { ...c, hospitalization } });
          }}
        />
      )}
    </>
  );
}
