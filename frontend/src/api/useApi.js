import { useCallback } from "react";
import { useAuth0 } from "@auth0/auth0-react";

/** Error de la API con el código estable del backend (ver docs/REGLAS.md). */
export class ApiError extends Error {
  constructor(status, body) {
    super(body?.message || "No se pudo conectar con el servidor.");
    this.status = status;
    this.code = body?.error || "network";
    this.fields = body?.fields || {};
  }
}

/**
 * `const api = useApi(); await api(`${DJANGO_URL}/api/patients?ci=867`, { signal })`
 * Agrega el token de Auth0, envía JSON y lanza ApiError si la respuesta no es 2xx.
 */
export function useApi() {
  const { getAccessTokenSilently } = useAuth0();

  return useCallback(
    async (url, { method = "GET", body, signal } = {}) => {
      const token = await getAccessTokenSilently();
      let res;
      try {
        res = await fetch(url, {
          method,
          signal,
          headers: {
            Authorization: `Bearer ${token}`,
            ...(body !== undefined && { "Content-Type": "application/json" }),
          },
          body: body !== undefined ? JSON.stringify(body) : undefined,
        });
      } catch (err) {
        if (err.name === "AbortError") throw err;
        throw new ApiError(0, null);
      }
      const data = await res.json().catch(() => null);
      if (!res.ok) throw new ApiError(res.status, data);
      return data;
    },
    [getAccessTokenSilently]
  );
}
