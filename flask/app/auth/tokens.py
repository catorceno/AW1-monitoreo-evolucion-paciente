import jwt
from flask import current_app, request

from .errors import AuthError

# Auth0 firma con su clave privada (RS256); la API verifica con la pública.
ALGORITHMS = ["RS256"]


def jwks_client(domain):
    """Cliente de las claves públicas de Auth0, en caché (igual que en el práctico 9)."""
    return jwt.PyJWKClient(f"https://{domain}/.well-known/jwks.json", cache_keys=True, timeout=5)


def get_token_from_header():
    """Lee `Authorization: Bearer <token>`."""
    parts = request.headers.get("Authorization", "").split()
    if not parts:
        raise AuthError("authorization_header_missing", "Falta el encabezado Authorization.", 401)
    if parts[0].lower() != "bearer" or len(parts) != 2:
        raise AuthError("invalid_header", "El encabezado debe ser 'Bearer <token>'.", 401)
    return parts[1]


def verify_decode_jwt(token):
    """Devuelve el payload de un token válido de Auth0 o lanza AuthError."""
    domain = current_app.config["AUTH0_DOMAIN"]
    try:
        signing_key = current_app.extensions["auth0_jwks"].get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            signing_key.key,
            algorithms=ALGORITHMS,
            audience=current_app.config["AUTH0_AUDIENCE"],
            issuer=f"https://{domain}/",
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.ExpiredSignatureError:
        raise AuthError("token_expired", "El token expiró.", 401)
    except (jwt.InvalidAudienceError, jwt.InvalidIssuerError):
        raise AuthError("invalid_claims", "Audience o issuer incorrectos.", 401)
    except jwt.PyJWKClientConnectionError:
        raise AuthError("jwks_unavailable", "No se pudieron obtener las claves de Auth0.", 503)
    except jwt.PyJWKClientError:
        raise AuthError("invalid_header", "No se encontró la clave del token.", 401)
    except jwt.InvalidTokenError:
        raise AuthError("invalid_token", "Token inválido.", 401)
