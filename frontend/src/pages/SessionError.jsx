import { useAuth0 } from "@auth0/auth0-react";
import { useSession } from "../auth/SessionContext.jsx";

export default function SessionError() {
  const { logout } = useAuth0();
  const { code, message, reload } = useSession();
  const noAccess = code === "no_active_assignment" || code === "email_missing";

  return (
    <main style={{ fontFamily: "system-ui, sans-serif", padding: "4rem", textAlign: "center" }}>
      <h1>{noAccess ? "No tienes acceso a Vitalia" : "Algo falló"}</h1>
      <p>{message}</p>
      {!noAccess && <button onClick={reload}>Reintentar</button>}{" "}
      <button onClick={() => logout({ logoutParams: { returnTo: window.location.origin } })}>Cerrar sesión</button>
    </main>
  );
}
