import { useEffect, useRef, useState } from "react";
import { DJANGO_URL } from "../config.js";
import { useApi } from "../api/useApi.js";
import { isOnShift } from "../utils/format.js";

/** HU-08: modal "Designar una visita". Solo ofrece médicos de turno a la hora elegida y libres hoy (CA2). */
export default function VisitModal({ hospitalization, onClose, onSaved }) {
  const api = useApi();
  const dialog = useRef(null);
  const [gps, setGps] = useState({ status: "loading" });
  const [form, setForm] = useState({ gp_id: "", scheduled_time: "" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    api(`${DJANGO_URL}/api/general-practitioners`, { signal: controller.signal })
      .then((list) => setGps({ status: "ok", list }))
      .catch((err) => {
        if (err.name !== "AbortError") setGps({ status: "error", message: err.message });
      });
    return () => controller.abort();
  }, [api]);

  // Con la hora elegida, cada médico queda disponible solo si está de turno y aún no tiene visita hoy
  function availability(gp) {
    if (gp.busy_today) return "ya tiene visita hoy";
    if (form.scheduled_time && !isOnShift(gp.shift, new Date(`2000-01-01T${form.scheduled_time}`)))
      return "fuera de su turno";
    return null;
  }

  async function submit(e) {
    e.preventDefault();
    const found = {};
    if (!form.scheduled_time) found.scheduled_time = "Ingresa la hora programada.";
    if (!form.gp_id) found.gp_id = "Selecciona el médico.";
    setErrors(found);
    setServerError(null);
    if (Object.keys(found).length) return;

    setSaving(true);
    try {
      const visit = await api(`${DJANGO_URL}/api/hospitalizations/${hospitalization.id}/visits`, {
        method: "POST",
        body: { gp_id: Number(form.gp_id), scheduled_time: form.scheduled_time },
      });
      onSaved(visit);
    } catch (err) {
      setErrors(err.fields || {});
      setServerError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <dialog ref={dialog} className="modal" onClose={onClose} aria-labelledby="visit-title">
      <form onSubmit={submit} noValidate>
        <div className="modal__header">
          <h2 id="visit-title" className="modal__title">
            Designar una visita
          </h2>
          <button type="button" className="modal__close" aria-label="Cerrar" onClick={() => dialog.current.close()}>
            ×
          </button>
        </div>
        <p className="muted">
          {hospitalization.patient.name} · {hospitalization.address}
        </p>

        <label className="field">
          <span className="field__label">Hora programada</span>
          <input
            type="time"
            className={`field__input${errors.scheduled_time ? " field__input--error" : ""}`}
            value={form.scheduled_time}
            onChange={(e) => setForm({ ...form, scheduled_time: e.target.value })}
          />
          {errors.scheduled_time && <span className="field-error">{errors.scheduled_time}</span>}
        </label>

        <label className="field">
          <span className="field__label">Médico general</span>
          <select
            className={`field__input${errors.gp_id ? " field__input--error" : ""}`}
            value={form.gp_id}
            disabled={gps.status !== "ok"}
            onChange={(e) => setForm({ ...form, gp_id: e.target.value })}
          >
            <option value="">{gps.status === "loading" ? "Cargando médicos…" : "Selecciona el médico"}</option>
            {gps.status === "ok" &&
              gps.list.map((gp) => {
                const unavailable = availability(gp);
                return (
                  <option key={gp.id} value={gp.id} disabled={Boolean(unavailable)}>
                    {gp.name} · {gp.shift.label} ({gp.shift.start_time} a {gp.shift.end_time})
                    {unavailable ? ` · ${unavailable}` : ""}
                  </option>
                );
              })}
          </select>
          {gps.status === "error" && <span className="field-error">{gps.message}</span>}
          {errors.gp_id && <span className="field-error">{errors.gp_id}</span>}
        </label>

        {serverError && <p className="error" role="alert">{serverError}</p>}

        <div className="modal__actions">
          <button type="submit" className="btn btn--primary" disabled={saving}>
            {saving ? "Guardando…" : "Guardar"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
