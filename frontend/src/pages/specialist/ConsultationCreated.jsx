import { Link, useLocation, useParams } from "react-router";

/** Destino de "Siguiente" en HU-04. El formulario de la evolución llega con HU-05. */
export default function ConsultationCreated() {
  const { id } = useParams();
  const { state } = useLocation();
  const consultation = state?.consultation;

  return (
    <>
      <h1 className="page-title">Consulta #{id} registrada</h1>
      {consultation && (
        <p>
          Paciente: <strong>{consultation.patient.name}</strong> (CI {consultation.patient.id_card})
        </p>
      )}
      <p className="muted">El registro de los signos vitales de la consulta se agrega con HU-05.</p>
      <Link to="/especialista">Volver al inicio</Link>
    </>
  );
}
