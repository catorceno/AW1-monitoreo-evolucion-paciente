import { useEffect, useState } from "react";
import { DJANGO_URL } from "../../config.js";
import { useApi } from "../../api/useApi.js";
import { useSession } from "../../auth/SessionContext.jsx";
import { isOnShift } from "../../utils/format.js";
import VisitModal from "../../components/VisitModal.jsx";

const formatDate = (iso) => (iso ? iso.split("-").reverse().join("/") : "");
const formatTime = (iso) => new Date(iso).toLocaleTimeString("es-BO", { hour: "2-digit", minute: "2-digit", hour12: false });

/** HU-07: internaciones activas del centro, paginadas en el servidor. HU-08: "Designar visita". */
export default function ActiveHospitalizations() {
  const api = useApi();
  const { me } = useSession();
  const [ci, setCi] = useState("");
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
      api(`${DJANGO_URL}/api/hospitalizations?${params}`, { signal: controller.signal })
        .then((data) => setState({ status: "ok", data }))
        .catch((err) => {
          if (err.name !== "AbortError") setState({ status: "error", message: err.message });
        });
    }, 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [ci, page, attempt, api]);

  // CA1 de HU-08: la fila deja de estar pendiente sin recargar la página
  function markVisited(visit) {
    setSelected(null);
    setState((s) => ({
      ...s,
      data: {
        ...s.data,
        results: s.data.results.map((r) => (r.id === visit.hospitalization_id ? { ...r, today_visit: visit } : r)),
      },
    }));
  }

  const data = state.data;

  return (
    <>
      <h1 className="page-title">Internaciones en casa activas</h1>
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
        {!onShift && (
          <span className="muted" role="status">
            Fuera de tu turno ({me.shift.start_time} a {me.shift.end_time}): no puedes designar visitas.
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
                <th>Visita de hoy</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {data.results.length === 0 && (
                <tr>
                  <td colSpan={6} className="muted table__empty">
                    {ci ? "Ningún paciente con ese CI." : "No hay internaciones activas en tu centro."}
                  </td>
                </tr>
              )}
              {data.results.map((h) => (
                <tr key={h.id}>
                  <td>{h.patient.id_card}</td>
                  <td>
                    <strong>{h.patient.name}</strong>
                    <span className="table__sub">{h.address}</span>
                  </td>
                  <td>{formatDate(h.start_date)}</td>
                  <td>{formatDate(h.end_date)}</td>
                  <td>
                    {h.today_visit ? (
                      <>
                        Visitado
                        <span className="table__sub">
                          {h.today_visit.gp.name}, {formatTime(h.today_visit.scheduled_at)}
                        </span>
                      </>
                    ) : (
                      <span className="badge badge--pending">No visitado hoy</span>
                    )}
                  </td>
                  <td>
                    {/* CA2 y CA3 de HU-07: el botón se deshabilita si ya tiene visita hoy */}
                    <button
                      className="btn btn--small btn--primary"
                      disabled={Boolean(h.today_visit) || !onShift}
                      onClick={() => setSelected(h)}
                    >
                      Designar visita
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

      {selected && <VisitModal hospitalization={selected} onClose={() => setSelected(null)} onSaved={markVisited} />}
    </>
  );
}
