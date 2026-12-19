export const DJANGO_URL = import.meta.env.VITE_DJANGO_URL;
export const FLASK_URL = import.meta.env.VITE_FLASK_URL;

export const AUTH0 = {
  domain: import.meta.env.VITE_AUTH0_DOMAIN,
  clientId: import.meta.env.VITE_AUTH0_CLIENT_ID,
  audience: import.meta.env.VITE_AUTH0_AUDIENCE,
};

// Ruta de inicio de cada rol
export const ROLE_HOME = {
  specialist: "/especialista",
  director: "/director",
  general_practitioner: "/medico-general",
};

export const ROLE_LABEL = {
  specialist: "Especialista",
  director: "Director",
  general_practitioner: "Médico general",
};
