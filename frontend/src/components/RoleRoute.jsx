import { Navigate } from "react-router";
import { ROLE_HOME } from "../config.js";
import { useSession } from "../auth/SessionContext.jsx";
import Layout from "./Layout.jsx";

/**
 * Cada rol solo entra a sus vistas (requisito 3). La API valida igual por su lado.
 * `role` es un rol o una lista: el expediente clínico (HU-02) es de los tres.
 */
export default function RoleRoute({ role, children }) {
  const { me } = useSession();
  const allowed = Array.isArray(role) ? role : [role];
  if (!allowed.includes(me.role)) return <Navigate to={ROLE_HOME[me.role]} replace />;
  return <Layout>{children}</Layout>;
}
