import { useEffect, useState } from "react";
import { Link } from "react-router";
import { DJANGO_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";

const ORDERS = [
  ["recent", "Más recientes primero"],
  ["oldest", "Más antiguas primero"],
];
const formatDate = (iso) => new Date(iso).toLocaleDateString("es-BO", { day: "numeric", month: "long", year: "numeric" });

/** HU-03: las consultas del especialista, paginadas, filtradas y ordenadas en el servidor. */
export default function MyConsultations() {
  const api = useApi();
  const [ci, setCi] = useState("");
  const [order, setOrder] = useState("recent");
  const [page, setPage] = useState(1);
  const [state, setState] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    // CA2: cada cambio de filtro cancela la petición anterior, así solo llega la del último
    const controller = new AbortController();
    const timer = setTimeout(() => {
      setState((s) => ({ ...s, status: s.data ? "refreshing" : "loading" }));
      const params = new URLSearchParams({ page: String(page), order });
      if (ci) params.set("ci", ci);
      api(`${DJANGO_URL}/api/my-consultations?${params}`, { signal: controller.signal })
        .then((data) => setState({ status: "ok", data }))
        .catch((err) => {
          if (err.name !== "AbortError") setState({ status: "error", message: err.message });
        });
    }, 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [ci, order, page, attempt, api]);

  const data = state.data;

  return (
    <>
      <div className="page-head">
        <h1 className="page-title">Mis consultas</h1>
        <Link className="btn btn--primary" to="/especialista/consultas/nueva">
          Nueva consulta
        </Link>
      </div>
      <div className="toolbar">
        <input
          className="search__input toolbar__search"
          type="search"
          inputMode="numeric"
          placeholder="Filtrar por paciente (CI)"
          aria-label="Filtrar por paciente (CI)"
          value={ci}
          onChange={(e) => {
            setCi(e.target.value.replace(/\D/g, "").slice(0, 8));
            setPage(1);
          }}
        />
        <select
          className="field__input toolbar__select"
          aria-label="Ordenar"
          value={order}
          onChange={(e) => {
            setOrder(e.target.value);
            setPage(1);
          }}
        >
          {ORDERS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
        {state.status === "refreshing" && <span className="muted" role="status">Actualizando…</span>}
      </div>

      {state.status === "loading" && <p className="muted">Cargando…</p>}
      {state.status === "error" && (
        <p className="error" role="alert">
          {state.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>
        </p>
      )}
      {data && data.results.length === 0 && (
        <p className="card muted">
          {ci ? `Ninguna consulta de un paciente con CI que empiece con ${ci}.` : "Todavía no registraste consultas."}
        </p>
      )}

      {data && (
        <ul className="visit-list" aria-busy={state.status === "refreshing"}>
          {data.results.map((c) => (
            <li key={c.id} className="card consultation-card">
              <div className="consultation-card__head">
                <div>
                  <h2 className="card__title">{c.patient.name}</h2>
                  <p className="card__subtitle">CI: {c.patient.id_card}</p>
                </div>
                <span className="muted">{formatDate(c.recorded_at)}</span>
              </div>
              <dl className="card__data">
                <dt>Motivo:</dt>
                <dd>{c.reason}</dd>
                <dt>Diagnóstico:</dt>
                <dd>{c.diagnosis}</dd>
                <dt>Tratamiento:</dt>
                <dd>{c.treatment}</dd>
              </dl>
              <div className="consultation-card__foot">
                <span>
                  {!c.has_evolution && <span className="badge badge--pending">Sin evolución</span>}{" "}
                  {c.hospitalization && <span className="badge badge--info">Internación: {c.hospitalization.state_label}</span>}
                </span>
                <Link className="btn btn--small btn--secondary" to={`/especialista/consultas/${c.id}`}>
                  Ver más →
                </Link>
              </div>
            </li>
          ))}
        </ul>
      )}

      {data && data.pages > 1 && (
        <div className="pagination">
          <button className="link" disabled={data.page <= 1} onClick={() => setPage(data.page - 1)}>
            ‹ Anterior
          </button>
          <span>
            Página {data.page} de {data.pages} ({data.total} consultas)
          </span>
          <button className="link" disabled={data.page >= data.pages} onClick={() => setPage(data.page + 1)}>
            Siguiente ›
          </button>
        </div>
      )}
    </>
  );
}
