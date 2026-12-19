"""Errores de negocio. Cada uno lleva su código HTTP y un código estable (docs/REGLAS.md).

Son los mismos que en Django, para que React los lea igual venga de donde venga.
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
    status_code = 400


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class BusinessRuleError(AppError):
    status_code = 422
