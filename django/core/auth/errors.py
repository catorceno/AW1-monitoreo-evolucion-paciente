class AuthError(Exception):
    """Falla de autenticación (401) o de autorización (403).

    `error` lleva un `code` estable para el frontend y una `description`
    legible, así todos los endpoints reportan las fallas igual.
    """

    def __init__(self, code, description, status_code):
        super().__init__(description)
        self.error = {"error": code, "message": description}
        self.status_code = status_code
