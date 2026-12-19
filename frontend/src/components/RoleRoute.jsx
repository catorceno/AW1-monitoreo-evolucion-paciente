import { Navigate } from "react-router";
import { ROLE_HOME } from "../config.js";
import { useSession } from "../auth/SessionContext.jsx";
import Layout from "./Layout.jsx";

/** Cada rol solo entra a sus vistas (requisito 3). La API valida igual por su lado. */
export default function RoleRoute({ role, children }) {
  const { me } = useSession();
  if (me.role !== role) return <Navigate to={ROLE_HOME[me.role]} replace />;
  return <Layout>{children}</Layout>;
}
