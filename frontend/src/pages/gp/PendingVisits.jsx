import { useEffect, useState } from "react";
import { Link } from "react-router";
import { DJANGO_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";

const timeOf = (iso) => new Date(iso).toLocaleTimeString("es-BO", { hour: "2-digit", minute: "2-digit", hour12: false });
const dateOf = (iso) => iso.split("-").reverse().join("/");

/** HU-09: visitas designadas al médico general que aún no tienen evolución, por hora. */
export default function PendingVisits() {
  const api = useApi();
  const [ci, setCi] = useState("");
  const [state, setState] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    // Espera 300 ms a que deje de escribir el CI
    const timer = setTimeout(() => {
      setState((s) => ({ ...s, status: s.visits ? "refreshing" : "loading" }));
      const params = ci ? `?${new URLSearchParams({ ci })}` : "";
      api(`${DJANGO_URL}/api/visits/pending${params}`, { signal: controller.signal })
        .then((visits) => setState({ status: "ok", visits }))
        .catch((err) => {
          if (err.name !== "AbortError") setState({ status: "error", message: err.message });
        });
    }, 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [ci, attempt, api]);

  const visits = state.visits;
  const today = new Date().toLocaleDateString("en-CA"); // AAAA-MM-DD en la hora local

  return (
    <>
      <h1 className="page-title">Mis visitas pendientes</h1>
      <div className="toolbar">
        <input
          className="search__input toolbar__search"
          inputMode="numeric"
          placeholder="Filtrar por paciente (CI)"
          value={ci}
          onChange={(e) => setCi(e.target.value.replace(/\D/g, ""))}
        />
      </div>

      {state.status === "loading" && <p className="muted">Cargando…</p>}
      {state.status === "error" && (
        <p className="error" role="alert">
          {state.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>
        </p>
      )}
      {visits && visits.length === 0 && (
        <div className="card card--empty">{ci ? "Ninguna visita pendiente para ese CI." : "No tienes visitas pendientes."}</div>
      )}

      <ul className="visit-list" aria-busy={state.status === "refreshing"}>
        {visits?.map((v) => (
          <li key={v.id} className="card visit-card">
            <div className="visit-card__body">
              <p className="visit-card__time">
                {timeOf(v.scheduled_at)}
                {v.visit_date !== today && <span className="visit-card__date"> · {dateOf(v.visit_date)}</span>}
              </p>
              <p className="visit-card__address">{v.address}</p>
              <p className="muted visit-card__patient">
                {v.patient.name}
                <br />
                CI: {v.patient.id_card}
              </p>
              {!v.started && <span className="badge badge--pending">Aún no es la hora</span>}
            </div>
            <Link
              className="visit-card__go"
              to={`/medico-general/visitas/${v.id}/evolucion`}
              aria-label={`Registrar la evolución de ${v.patient.name}`}
            >
              →
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
