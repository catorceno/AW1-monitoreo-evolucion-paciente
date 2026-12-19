import { useAuth0 } from "@auth0/auth0-react";
import { ROLE_LABEL } from "../config.js";
import { useSession } from "../auth/SessionContext.jsx";

export default function Layout({ children }) {
  const { logout } = useAuth0();
  const { me } = useSession();

  return (
    <div style={{ fontFamily: "system-ui, sans-serif" }}>
      <header
        style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "1rem 2rem", borderBottom: "1px solid #ddd" }}
      >
        <div>
          <strong>Vitalia</strong> · {me.hospital.name}
        </div>
        <div style={{ display: "flex", gap: "1rem", alignItems: "center" }}>
          <span>
            {me.doctor.name} ({ROLE_LABEL[me.role]})
          </span>
          <button onClick={() => logout({ logoutParams: { returnTo: window.location.origin } })}>Cerrar sesión</button>
        </div>
      </header>
      <main style={{ padding: "2rem" }}>{children}</main>
    </div>
  );
}
