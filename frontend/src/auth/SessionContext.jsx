import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { useAuth0 } from "@auth0/auth0-react";
import { DJANGO_URL } from "../config.js";

const SessionContext = createContext(null);

/**
 * Sesión de Vitalia: Auth0 dice quién es el usuario y Django (/api/me)
 * devuelve su rol, hospital y turno desde la tabla assignments.
 */
export function SessionProvider({ children }) {
  const { isAuthenticated, isLoading, getAccessTokenSilently } = useAuth0();
  const [state, setState] = useState({ status: "idle" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const token = await getAccessTokenSilently();
      const res = await fetch(`${DJANGO_URL}/api/me`, { headers: { Authorization: `Bearer ${token}` } });
      const data = await res.json();
      if (!res.ok) {
        setState({ status: "error", code: data.error, message: data.message });
        return;
      }
      setState({ status: "ready", me: data });
    } catch {
      setState({ status: "error", code: "network", message: "No se pudo conectar con el servidor." });
    }
  }, [getAccessTokenSilently]);

  useEffect(() => {
    if (isLoading) return;
    if (isAuthenticated) load();
    else setState({ status: "idle" });
  }, [isAuthenticated, isLoading, load]);

  return <SessionContext.Provider value={{ ...state, reload: load }}>{children}</SessionContext.Provider>;
}

export function useSession() {
  return useContext(SessionContext);
}
