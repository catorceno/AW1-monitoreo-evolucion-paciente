"""Errores propios de la aplicación (mismo patrón que web-app-ec2-ex, rama solucion).

Los servicios los lanzan sin saber nada de HTTP. La traducción a código HTTP
y JSON se hace en un solo lugar: core/middleware.py.

Cada error lleva un `code` estable (el que figura en docs/REGLAS.md) para que
React decida qué mostrar sin leer el texto.
"""


class AppError(Exception):
    status_code = 400

    def __init__(self, code, message, fields=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.fields = fields or {}

    def to_dict(self):
        body = {"error": self.code, "message": self.message}
        if self.fields:
            body["fields"] = self.fields
        return body


class ValidationError(AppError):
    """Datos de entrada incompletos o con formato inválido."""

    status_code = 400


class ForbiddenError(AppError):
    """El médico no puede hacer esta acción ahora (turno, rol, hospital)."""

    status_code = 403


class NotFoundError(AppError):
    """El recurso pedido no existe."""

    status_code = 404


class ConflictError(AppError):
    """La operación choca con datos que ya existen."""

    status_code = 409


class BusinessRuleError(AppError):
    """Se incumple una regla de negocio del dominio clínico (ver REGLAS.md)."""

    status_code = 422
