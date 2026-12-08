# -*- coding: utf-8 -*-
"""Deteccion de tipo de token y generacion de una credencial con formato valido
pero desconocida/revocada (para distinguir ese rechazo del de un valor mal formado).
"""

import re
import json
import time
import base64
import secrets
import uuid as uuidlib

UUID_RE = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)
JWT_RE = re.compile(r"^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]*$")


def detect_token_type(token):
    if not token:
        return "opaque"
    if JWT_RE.match(token) and token.count(".") == 2:
        return "jwt"
    if UUID_RE.match(token):
        return "uuid"
    return "opaque"


def _b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def make_jwt(exp_offset=3600):
    """JWT bien formado con firma aleatoria invalida. exp_offset>0 = vigente."""
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    payload = {
        "sub": "noauth-" + secrets.token_hex(4),
        "iat": now,
        "exp": now + exp_offset,
        "iss": "noauth-test",
    }
    h = _b64url(json.dumps(header, separators=(",", ":")).encode())
    p = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = _b64url(secrets.token_bytes(32))
    return h + "." + p + "." + sig


def make_wellformed_unknown(token_type, sample_token, oauth2_as_jwt=False):
    """Credencial con FORMATO VALIDO pero desconocida/revocada.

    - jwt    : siempre un JWT vigente con firma invalida.
    - uuid   : un UUID v4.
    - opaque : cadena aleatoria del mismo largo que el token original.
    - oauth2 : si oauth2_as_jwt=True genera JWT siempre; si no, se adapta al
               token real (JWT si lo es, de lo contrario opaca).
    - auto   : detecta el tipo mirando el token real.

    Devuelve (credencial, tipo_usado).
    """
    if token_type == "auto":
        token_type = detect_token_type(sample_token)

    if token_type == "jwt":
        return make_jwt(), "jwt"

    if token_type == "oauth2":
        if oauth2_as_jwt or detect_token_type(sample_token) == "jwt" or sample_token is None:
            return make_jwt(), "jwt"
        # cae a opaca abajo

    if token_type == "uuid":
        return str(uuidlib.uuid4()), "uuid"

    # opaque (u oauth2 no-jwt): cadena aleatoria de largo similar al original.
    length = len(sample_token) if sample_token else 40
    length = max(16, min(length, 256))
    raw = secrets.token_urlsafe(length)[:length]
    return raw, "opaque"
