import { useEffect, useRef, useState } from "react";
import { DJANGO_URL } from "../config.js";
import { useApi } from "../api/useApi.js";

// R21: los tres estados finales de la entrevista (E1)
const FINAL_STATES = [
  ["discharged", "Dar de alta"],
  ["hospitalized", "Hospitalización"],
  ["deceased", "Defunción"],
];

/** HU-12: modal "Dar de alta al paciente por". */
export default function DischargeModal({ hospitalization, onClose, onSaved }) {
  const api = useApi();
  const dialog = useRef(null);
  const [state, setState] = useState("");
  const [error, setError] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  async function submit(e) {
    e.preventDefault();
    if (!state) {
      setError("Elige cómo termina la internación.");
      return;
    }
    setError(null);
    setSaving(true);
    try {
      const closed = await api(`${DJANGO_URL}/api/hospitalizations/${hospitalization.id}/close`, {
        method: "POST",
        body: { state },
      });
      onSaved(closed);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <dialog ref={dialog} className="modal" onClose={onClose} aria-labelledby="discharge-title">
      <form onSubmit={submit} noValidate>
        <div className="modal__header">
          <h2 id="discharge-title" className="modal__title">
            Dar de alta al paciente por:
          </h2>
          <button type="button" className="modal__close" aria-label="Cerrar" onClick={() => dialog.current.close()}>
            ×
          </button>
        </div>
        <p className="muted">
          {hospitalization.patient.name} · CI {hospitalization.patient.id_card}
        </p>

        <fieldset className="choices">
          <legend className="sr-only">Estado final</legend>
          {FINAL_STATES.map(([value, label]) => (
            <label key={value} className={`choice${state === value ? " choice--selected" : ""}`}>
              <input type="radio" name="state" value={value} checked={state === value} onChange={() => setState(value)} />
              {label}
            </label>
          ))}
        </fieldset>

        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}

        <div className="modal__actions">
          <button type="submit" className="btn btn--primary" disabled={saving}>
            {saving ? "Guardando…" : "Guardar"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
