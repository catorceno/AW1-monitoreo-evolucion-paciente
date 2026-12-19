import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { Auth0Provider } from "@auth0/auth0-react";
import { BrowserRouter } from "react-router";
import App from "./App.jsx";
import "./styles.css";
import { AUTH0 } from "./config.js";
import { SessionProvider } from "./auth/SessionContext.jsx";

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <Auth0Provider
      domain={AUTH0.domain}
      clientId={AUTH0.clientId}
      authorizationParams={{ redirect_uri: window.location.origin, audience: AUTH0.audience }}
      useRefreshTokens
      cacheLocation="localstorage"
    >
      <BrowserRouter>
        <SessionProvider>
          <App />
        </SessionProvider>
      </BrowserRouter>
    </Auth0Provider>
  </StrictMode>
);
