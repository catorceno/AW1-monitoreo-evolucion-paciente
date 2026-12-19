import { Navigate, Route, Routes } from "react-router";
import { useAuth0 } from "@auth0/auth0-react";
import { ROLE_HOME } from "./config.js";
import { useSession } from "./auth/SessionContext.jsx";
import RoleRoute from "./components/RoleRoute.jsx";
import Login from "./pages/Login.jsx";
import RoleHome from "./pages/RoleHome.jsx";
import SessionError from "./pages/SessionError.jsx";
import Status from "./pages/Status.jsx";
import NewConsultation from "./pages/specialist/NewConsultation.jsx";
import NewEvolution from "./pages/specialist/NewEvolution.jsx";
import ConsultationDetail from "./pages/specialist/ConsultationDetail.jsx";
import ActiveHospitalizations from "./pages/director/ActiveHospitalizations.jsx";
import PendingVisits from "./pages/gp/PendingVisits.jsx";
import NewVisitEvolution from "./pages/gp/NewVisitEvolution.jsx";
import MyHospitalizations from "./pages/gp/MyHospitalizations.jsx";
import MyConsultations from "./pages/specialist/MyConsultations.jsx";
import ClinicalFile from "./pages/shared/ClinicalFile.jsx";

const MEDICAL_ROLES = ["specialist", "director", "general_practitioner"];

function Loading() {
  return <p style={{ fontFamily: "system-ui, sans-serif", padding: "4rem", textAlign: "center" }}>Cargando…</p>;
}

export default function App() {
  const { isLoading, isAuthenticated } = useAuth0();
  const session = useSession();

  // La página de estado es pública
  if (window.location.pathname === "/estado") return <Status />;

  if (isLoading) return <Loading />;
  if (!isAuthenticated) return <Login />;
  if (session.status === "error") return <SessionError />;
  if (session.status !== "ready") return <Loading />;

  return (
    <Routes>
      <Route path="/" element={<Navigate to={ROLE_HOME[session.me.role]} replace />} />
      <Route path="/especialista" element={<RoleRoute role="specialist"><RoleHome /></RoleRoute>} />
      <Route path="/especialista/consultas" element={<RoleRoute role="specialist"><MyConsultations /></RoleRoute>} />
      <Route path="/especialista/consultas/nueva" element={<RoleRoute role="specialist"><NewConsultation /></RoleRoute>} />
      <Route
        path="/especialista/consultas/:id"
        element={<RoleRoute role="specialist"><ConsultationDetail /></RoleRoute>}
      />
      <Route
        path="/especialista/consultas/:id/evolucion"
        element={<RoleRoute role="specialist"><NewEvolution /></RoleRoute>}
      />
      <Route path="/director" element={<RoleRoute role="director"><RoleHome /></RoleRoute>} />
      <Route
        path="/director/internaciones"
        element={<RoleRoute role="director"><ActiveHospitalizations /></RoleRoute>}
      />
      <Route path="/medico-general" element={<RoleRoute role="general_practitioner"><RoleHome /></RoleRoute>} />
      <Route
        path="/medico-general/visitas"
        element={<RoleRoute role="general_practitioner"><PendingVisits /></RoleRoute>}
      />
      <Route
        path="/medico-general/internaciones"
        element={<RoleRoute role="general_practitioner"><MyHospitalizations /></RoleRoute>}
      />
      <Route
        path="/medico-general/visitas/:id/evolucion"
        element={<RoleRoute role="general_practitioner"><NewVisitEvolution /></RoleRoute>}
      />
      <Route path="/expediente" element={<RoleRoute role={MEDICAL_ROLES}><ClinicalFile /></RoleRoute>} />
      <Route path="/expediente/:patientId" element={<RoleRoute role={MEDICAL_ROLES}><ClinicalFile /></RoleRoute>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
