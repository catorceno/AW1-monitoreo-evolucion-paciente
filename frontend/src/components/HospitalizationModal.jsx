import { useEffect, useRef, useState } from "react";
import { DJANGO_URL } from "../config.js";
import { useApi } from "../api/useApi.js";

/** HU-06: modal "Internación del paciente en su domicilio". */
export default function HospitalizationModal({ consultationId, onClose, onSaved }) {
  const api = useApi();
  const dialog = useRef(null);
  const [hospitals, setHospitals] = useState({ status: "loading" });
  const [form, setForm] = useState({ hospital_id: "", address: "" });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    // CA4: la lista solo trae centros de 1er nivel y 1er nivel integral
    api(`${DJANGO_URL}/api/hospitals/first-level`, { signal: controller.signal })
      .then((list) => setHospitals({ status: "ok", list }))
      .catch((err) => {
        if (err.name !== "AbortError") setHospitals({ status: "error", message: err.message });
      });
    return () => controller.abort();
  }, [api]);

  async function submit(e) {
    e.preventDefault();
    const found = {};
    if (!form.hospital_id) found.hospital_id = "Selecciona el centro de salud.";
    if (!form.address.trim()) found.address = "Ingresa la dirección del paciente.";
    setErrors(found);
    setServerError(null);
    if (Object.keys(found).length) return;

    setSaving(true);
    try {
      const hospitalization = await api(`${DJANGO_URL}/api/consultations/${consultationId}/hospitalization`, {
        method: "POST",
        body: { hospital_id: Number(form.hospital_id), address: form.address },
      });
      onSaved(hospitalization);
    } catch (err) {
      setErrors(err.fields || {});
      setServerError(err.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <dialog ref={dialog} className="modal" onClose={onClose} aria-labelledby="hospitalization-title">
      <form onSubmit={submit} noValidate>
        <div className="modal__header">
          <h2 id="hospitalization-title" className="modal__title">
            Internación del paciente en su domicilio
          </h2>
          <button type="button" className="modal__close" aria-label="Cerrar" onClick={() => dialog.current.close()}>
            ×
          </button>
        </div>

        <label className="field">
          <span className="field__label">Centro de salud</span>
          <select
            className={`field__input${errors.hospital_id ? " field__input--error" : ""}`}
            value={form.hospital_id}
            disabled={hospitals.status !== "ok"}
            onChange={(e) => setForm({ ...form, hospital_id: e.target.value })}
          >
            <option value="">
              {hospitals.status === "loading" ? "Cargando centros…" : "Selecciona el Centro de Salud"}
            </option>
            {hospitals.status === "ok" &&
              hospitals.list.map((h) => (
                <option key={h.id} value={h.id}>
                  {h.name} ({h.level_label})
                </option>
              ))}
          </select>
          {hospitals.status === "error" && <span className="field-error">{hospitals.message}</span>}
          {errors.hospital_id && <span className="field-error">{errors.hospital_id}</span>}
        </label>

        <label className="field">
          <span className="field__label">Dirección</span>
          <input
            className={`field__input${errors.address ? " field__input--error" : ""}`}
            placeholder="Ingrese la dirección del paciente"
            maxLength={255}
            value={form.address}
            onChange={(e) => setForm({ ...form, address: e.target.value })}
          />
          {errors.address && <span className="field-error">{errors.address}</span>}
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
