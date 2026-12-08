# -*- coding: utf-8 -*-
"""Cliente HTTP: sesion con proxy aplicado SOLO a NoAuth y envio de solicitudes."""

import requests

from .cases import OMIT_AUTH

# El proxy (p.ej. Burp) usa su propia CA; el usuario pidio no pasar un PEM, asi
# que se omite la verificacion TLS y se silencia la advertencia asociada.
try:
    from urllib3.exceptions import InsecureRequestWarning
    requests.packages.urllib3.disable_warnings(InsecureRequestWarning)  # type: ignore
except Exception:
    pass


def make_session(proxy=None, verify=False):
    """Crea una sesion requests con el proxy indicado (solo para NoAuth)."""
    session = requests.Session()
    if proxy:
        session.proxies.update({"http": proxy, "https": proxy})
    session.verify = verify
    session.trust_env = False  # ignorar proxies del entorno; usar solo --proxy
    return session


def execute(session, spec, auth_value, timeout=30.0, verify=False):
    """Ejecuta la solicitud con el Authorization indicado.

    auth_value puede ser: un string (se pone como header), OMIT_AUTH (se quita el
    header) o None (se deja tal cual sin Authorization). Devuelve (status|None, detalle).
    """
    headers = dict(spec.headers)
    if auth_value is OMIT_AUTH:
        pass  # no agregar Authorization
    elif auth_value is not None:
        headers["Authorization"] = auth_value

    try:
        resp = session.request(
            method=spec.method,
            url=spec.url,
            headers=headers,
            allow_redirects=False,  # no seguir al login: ver el estado real
            timeout=timeout,
            verify=verify,
            **spec.body_kwargs
        )
        return resp.status_code, ""
    except requests.exceptions.RequestException as e:
        return None, str(e)[:160]
