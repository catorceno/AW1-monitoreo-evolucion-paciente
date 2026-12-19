import { useEffect, useState } from "react";
import { useAuth0 } from "@auth0/auth0-react";
import { Link } from "react-router";
import { FLASK_URL, ROLE_LABEL } from "../config.js";
import { useSession } from "../auth/SessionContext.jsx";

/**
 * Pantalla de inicio provisional de cada rol. Además comprueba que Flask
 * acepta el mismo token y reconoce al mismo usuario (requisito 1).
 */
export default function RoleHome() {
  const { me } = useSession();
  const { getAccessTokenSilently } = useAuth0();
  const [flask, setFlask] = useState("comprobando…");

  useEffect(() => {
    const controller = new AbortController();
    getAccessTokenSilently()
      .then((token) => fetch(`${FLASK_URL}/api/me`, { headers: { Authorization: `Bearer ${token}` }, signal: controller.signal }))
      .then((res) => res.json().then((data) => ({ ok: res.ok, data })))
      .then(({ ok, data }) => setFlask(ok ? `reconoce a ${data.doctor.name} como ${ROLE_LABEL[data.role]}` : data.message))
      .catch((err) => {
        if (err.name !== "AbortError") setFlask("no responde");
      });
    return () => controller.abort();
  }, [getAccessTokenSilently]);

  return (
    <>
      <h1>Inicio · {ROLE_LABEL[me.role]}</h1>
      <p>
        Turno: {me.shift.start_time} a {me.shift.end_time}
      </p>
      <p>Flask (mismo token): {flask}</p>
      {me.role === "director" && (
        <p>
          <Link className="btn btn--primary" to="/director/internaciones">
            Internaciones en casa
          </Link>
        </p>
      )}
      {me.role === "general_practitioner" && (
        <p>
          <Link className="btn btn--primary" to="/medico-general/visitas">
            Mis visitas
          </Link>{" "}
          <Link className="btn btn--secondary" to="/medico-general/internaciones">
            Mis internaciones
          </Link>
        </p>
      )}
      {me.role === "specialist" && (
        <p>
          <Link className="btn btn--primary" to="/especialista/consultas">
            Mis consultas
          </Link>{" "}
          <Link className="btn btn--secondary" to="/especialista/consultas/nueva">
            Nueva consulta
          </Link>
        </p>
      )}
      <p>
        <Link className="btn btn--secondary" to="/expediente">
          Expedientes clínicos
        </Link>
      </p>
    </>
  );
}
