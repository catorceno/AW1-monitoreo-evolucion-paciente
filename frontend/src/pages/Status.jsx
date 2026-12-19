import { useEffect, useState } from "react";
import { DJANGO_URL, FLASK_URL } from "../config.js";

const SERVICES = [
  { name: "Django", url: `${DJANGO_URL}/api/health` },
  { name: "Flask", url: `${FLASK_URL}/api/health` },
];

function HealthRow({ name, url }) {
  const [state, setState] = useState({ status: "loading" });

  useEffect(() => {
    const controller = new AbortController();
    fetch(url, { signal: controller.signal })
      .then((res) => res.json().then((data) => ({ ok: res.ok, data })))
      .then(({ ok, data }) => setState({ status: ok ? "ok" : "error", data }))
      .catch((err) => {
        if (err.name !== "AbortError") setState({ status: "error" });
      });
    return () => controller.abort();
  }, [url]);

  const label = { loading: "cargando…", ok: "funciona", error: "no responde" }[state.status];
  return (
    <li>
      <strong>{name}:</strong> {label}
      {state.data && ` (base de datos: ${state.data.database})`}
    </li>
  );
}

export default function Status() {
  return (
    <main style={{ fontFamily: "system-ui, sans-serif", padding: "2rem" }}>
      <h1>Estado de los servicios</h1>
      <ul>
        {SERVICES.map((s) => (
          <HealthRow key={s.name} {...s} />
        ))}
      </ul>
    </main>
  );
}
