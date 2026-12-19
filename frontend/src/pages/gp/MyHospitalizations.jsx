import { useEffect, useState } from "react";
import { Link } from "react-router";
import { DJANGO_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";
import { useSession } from "../../auth/SessionContext.jsx";
import { isOnShift } from "../../utils/format.js";
import DischargeModal from "../../components/DischargeModal.jsx";

const STATES = [
  ["", "Todos los estados"],
  ["active", "Activa"],
  ["discharged", "Alta"],
  ["hospitalized", "Hospitalización"],
  ["deceased", "Defunción"],
];
const formatDate = (iso) => (iso ? iso.split("-").reverse().join("/") : "");

/** HU-11: internaciones donde el médico registró al menos una evolución. HU-12: "Dar de alta". */
export default function MyHospitalizations() {
  const api = useApi();
  const { me } = useSession();
  const [ci, setCi] = useState("");
  const [stateFilter, setStateFilter] = useState("");
  const [page, setPage] = useState(1);
  const [state, setState] = useState({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [selected, setSelected] = useState(null);

  const onShift = isOnShift(me.shift); // R01: fuera de turno solo se ve

  useEffect(() => {
    const controller = new AbortController();
    // Espera 300 ms a que deje de escribir el CI
    const timer = setTimeout(() => {
      setState((s) => ({ ...s, status: s.data ? "refreshing" : "loading" }));
      const params = new URLSearchParams({ page: String(page) });
      if (ci) params.set("ci", ci);
      if (stateFilter) params.set("state", stateFilter);
      api(`${DJANGO_URL}/api/my-hospitalizations?${params}`, { signal: controller.signal })
        .then((data) => setState({ status: "ok", data }))
        .catch((err) => {
          if (err.name !== "AbortError") setState({ status: "error", message: err.message });
        });
    }, 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [ci, stateFilter, page, attempt, api]);

  // CA1 de HU-12: la fila muestra el cierre sin recargar la página
  function markClosed(closed) {
    setSelected(null);
    setState((s) => ({
      ...s,
      data: { ...s.data, results: s.data.results.map((r) => (r.id === closed.id ? closed : r)) },
    }));
  }

  const data = state.data;

  return (
    <>
      <h1 className="page-title">Internaciones en casa asignadas</h1>
      <div className="toolbar">
        <input
          className="search__input toolbar__search"
          inputMode="numeric"
          placeholder="Filtrar por paciente (CI)"
          value={ci}
          onChange={(e) => {
            setCi(e.target.value.replace(/\D/g, ""));
            setPage(1);
          }}
        />
        <select
          className="field__input toolbar__select"
          aria-label="Filtrar por estado"
          value={stateFilter}
          onChange={(e) => {
            setStateFilter(e.target.value);
            setPage(1);
          }}
        >
          {STATES.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
        {!onShift && (
          <span className="muted" role="status">
            Fuera de tu turno ({me.shift.start_time} a {me.shift.end_time}): no puedes cerrar internaciones.
          </span>
        )}
      </div>

      {state.status === "loading" && <p className="muted">Cargando…</p>}
      {state.status === "error" && (
        <p className="error" role="alert">
          {state.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>
        </p>
      )}

      {data && (
        <div className="card table-card">
          <table className="table">
            <thead>
              <tr>
                <th>CI</th>
                <th>Paciente y dirección</th>
                <th>Fecha inicio</th>
                <th>Fecha fin</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={6} className="muted table__empty">
                    {ci || stateFilter ? "Ninguna internación con ese filtro." : "Todavía no registraste evoluciones de visitas."}
                  </td>
                </tr>
              )}
              {data.results.map((h) => (
                <tr key={h.id}>
                  <td>{h.patient.id_card}</td>
                  <td>
                    {/* CA2 de HU-11: la internación lleva al expediente clínico */}
                    <Link to={`/expediente/${h.patient.id}`}>
                      <strong>{h.patient.name}</strong>
                    </Link>
                    <span className="table__sub">{h.address}</span>
                  </td>
                  <td>{formatDate(h.start_date)}</td>
                  <td>{formatDate(h.end_date)}</td>
                  <td>
                    {h.state_label}
                    {h.discharging_gp && <span className="table__sub">por {h.discharging_gp.name}</span>}
                  </td>
                  <td>
                    {/* R11: una internación cerrada ya no se cierra otra vez */}
                    <button
                      className="btn btn--small btn--primary"
                      disabled={h.state !== "active" || !onShift}
                      onClick={() => setSelected(h)}
                    >
                      Dar de alta
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {data.pages > 1 && (
            <div className="pagination">
              <button className="link" disabled={data.page <= 1} onClick={() => setPage(data.page - 1)}>
                ‹ Anterior
              </button>
              <span>
                Página {data.page} de {data.pages} ({data.total} internaciones)
              </span>
              <button className="link" disabled={data.page >= data.pages} onClick={() => setPage(data.page + 1)}>
                Siguiente ›
              </button>
            </div>
          )}
        </div>
      )}

      {selected && <DischargeModal hospitalization={selected} onClose={() => setSelected(null)} onSaved={markClosed} />}
    </>
  );
}
