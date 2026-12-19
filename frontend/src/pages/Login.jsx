import { useAuth0 } from "@auth0/auth0-react";

export default function Login() {
  const { loginWithRedirect, error } = useAuth0();
  return (
    <main style={{ fontFamily: "system-ui, sans-serif", padding: "4rem", textAlign: "center" }}>
      <h1>Vitalia</h1>
      <p>Monitoreo de pacientes en internación domiciliaria.</p>
      {/* Si Auth0 devuelve un error (?error=...), se muestra en vez de quedar en silencio */}
      {error && <p style={{ color: "#b00020" }}>No se pudo iniciar sesión: {error.message}</p>}
      {/* Auth0 muestra las tres opciones: Google, GitHub y usuario y contraseña */}
      <button onClick={() => loginWithRedirect()}>Iniciar sesión</button>
    </main>
  );
}
