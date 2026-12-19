import { useEffect, useState } from "react";
import { DJANGO_URL } from "../config.js";
import { useApi } from "../api/useApi.js";

const MIN_DIGITS = 3;

/** Buscador por CI con sus estados: escribiendo, cargando, vacío, error con reintento. */
export default function PatientSearch({ onSelect }) {
  const api = useApi();
  const [ci, setCi] = useState("");
  const [state, setState] = useState({ status: "idle" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    if (ci.length < MIN_DIGITS) {
      setState({ status: "idle" });
      return;
    }
    const controller = new AbortController();
    // Espera 300 ms a que deje de escribir antes de buscar
    const timer = setTimeout(() => {
      setState({ status: "loading" });
      api(`${DJANGO_URL}/api/patients?ci=${ci}`, { signal: controller.signal })
        .then((patients) => setState({ status: patients.length ? "ok" : "empty", patients }))
        .catch((err) => {
          if (err.name !== "AbortError") setState({ status: "error", message: err.message });
        });
    }, 300);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [ci, attempt, api]);

  function choose(patient) {
    setCi("");
    onSelect(patient);
  }

  return (
    <div className="search">
      <input
        className="search__input"
        type="search"
        inputMode="numeric"
        placeholder="Buscar paciente por CI"
        aria-label="Buscar paciente por CI"
        value={ci}
        onChange={(e) => setCi(e.target.value.replace(/\D/g, "").slice(0, 8))}
      />
      {state.status !== "idle" && (
        <div className="search__results" role="listbox">
          {state.status === "loading" && <p className="muted">Buscando…</p>}
          {state.status === "empty" && <p className="muted">Ningún paciente tiene un CI que empiece con {ci}.</p>}
          {state.status === "error" && (
            <p className="error">
              {state.message} <button onClick={() => setAttempt((n) => n + 1)}>Reintentar</button>
            </p>
          )}
          {state.status === "ok" &&
            state.patients.map((p) => (
              <button key={p.id} className="search__item" role="option" onClick={() => choose(p)}>
                {p.name}
                <span>CI: {p.id_card}</span>
              </button>
            ))}
        </div>
      )}
    </div>
  );
}
