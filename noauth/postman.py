# -*- coding: utf-8 -*-
"""Lectura de la coleccion Postman: variables, URL, headers, cuerpo y recorrido.

Construye una lista de ReqSpec (una por solicitud) resolviendo las variables del
ambiente y conservando metodo, dominio, puerto, ruta, parametros, cuerpo,
encabezados y la credencial Bearer efectiva que usaria Postman.
"""

import re
import json
from urllib.parse import urlencode, urlsplit, urlunsplit

VAR_RE = re.compile(r"\{\{\s*([^{}]+?)\s*\}\}")
SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.\-]*://")


def _collapse_schemes(u):
    """Colapsa esquemas duplicados al inicio: https://https://x -> https://x.

    Protege contra cualquier combinacion que termine anteponiendo el esquema dos
    veces (p.ej. cuando una variable ya trae 'https://' y el tool lo vuelve a
    agregar), sin importar por que rama se construyo la URL.
    """
    if not u:
        return u
    while True:
        m = SCHEME_RE.match(u)
        if not m:
            break
        rest = u[m.end():]
        if SCHEME_RE.match(rest):   # hay OTRO esquema justo despues
            u = rest
            continue
        break
    return u


def resolve(text, variables, _depth=0):
    """Reemplaza {{var}} de forma recursiva usando el diccionario de variables."""
    if text is None:
        return text
    if not isinstance(text, str):
        text = str(text)
    if _depth > 10 or "{{" not in text:
        return text

    def _sub(m):
        key = m.group(1)
        if key in variables:
            return str(variables[key])
        return m.group(0)  # dejar sin resolver si no existe

    new = VAR_RE.sub(_sub, text)
    if new == text:
        return new
    return resolve(new, variables, _depth + 1)


def load_variables(environment, collection):
    """Diccionario de variables: primero las de la coleccion, luego el ambiente
    (el ambiente tiene prioridad)."""
    variables = {}

    def ingest(values):
        for item in values or []:
            if not isinstance(item, dict):
                continue
            if item.get("disabled") is True:
                continue
            if item.get("enabled") is False:
                continue
            key = item.get("key")
            if key is None:
                continue
            variables[key] = item.get("value", "")

    ingest(collection.get("variable"))
    env_values = environment.get("values")
    if env_values is None and isinstance(environment.get("environment"), dict):
        env_values = environment["environment"].get("values")
    ingest(env_values)
    return variables


class ReqSpec:
    """Una solicitud lista para ejecutarse."""

    def __init__(self, name, method, url, headers, body_kwargs, body_note,
                 auth_header, bearer_token):
        self.name = name
        self.method = method
        self.url = url
        self.headers = headers              # dict de headers efectivos (sin Authorization)
        self.body_kwargs = body_kwargs      # kwargs para requests (data/json/files)
        self.body_note = body_note
        self.auth_header = auth_header       # valor efectivo de Authorization (o None)
        self.bearer_token = bearer_token     # token dentro de "Bearer <token>" (o None)

    @property
    def path_display(self):
        parts = urlsplit(self.url)
        p = parts.path or "/"
        if parts.query:
            p += "?" + parts.query
        return p

    @property
    def host_display(self):
        return urlsplit(self.url).netloc


def build_url(url, variables):
    if isinstance(url, str):
        resolved = resolve(url, variables)
        if resolved and "://" not in resolved and not resolved.startswith("//"):
            resolved = "https://" + resolved
        return _collapse_schemes(resolved)
    if not isinstance(url, dict):
        return ""

    raw = url.get("raw")
    host = url.get("host")
    path = url.get("path")

    # Si hay componentes estructurados, reconstruir respetando query deshabilitada.
    if host or path:
        protocol = resolve(url.get("protocol") or "", variables)
        if isinstance(host, list):
            host_str = ".".join(resolve(h, variables) for h in host if h is not None)
        else:
            host_str = resolve(host or "", variables)

        # Una variable de entorno puede traer el esquema y/o la ruta base
        # (p.ej. {{base_url}} = "https://api.foo.com"). Separarlo para no
        # duplicar el esquema (evita URLs tipo https://https://api.foo.com).
        host_extra_path = ""
        if "://" in host_str:
            sp = urlsplit(host_str)
            protocol = protocol or sp.scheme
            host_str = sp.netloc or sp.path
            host_extra_path = sp.path if sp.netloc else ""
        elif host_str.startswith("//"):
            host_str = host_str[2:]

        port = resolve(str(url.get("port") or ""), variables)
        # No duplicar el puerto si el host ya lo incluye.
        if port and ":" not in host_str.split("@")[-1]:
            netloc = host_str + ":" + port
        else:
            netloc = host_str

        if isinstance(path, list):
            path_str = "/" + "/".join(resolve(p, variables) for p in path if p is not None)
        else:
            path_str = resolve(path or "", variables)
            if path_str and not path_str.startswith("/"):
                path_str = "/" + path_str
        # Prefijar la ruta base que venia dentro del host (si la hubo).
        if host_extra_path:
            base = host_extra_path.rstrip("/")
            if path_str and path_str != "/":
                path_str = base + path_str
            else:
                path_str = base or "/"
        if not path_str:
            path_str = "/"

        query_pairs = []
        for q in url.get("query") or []:
            if not isinstance(q, dict):
                continue
            if q.get("disabled") is True:
                continue
            k = resolve(q.get("key") or "", variables)
            vv = resolve(q.get("value") or "", variables)
            query_pairs.append((k, vv))
        qs = urlencode(query_pairs)

        scheme = protocol or "https"
        return _collapse_schemes(urlunsplit((scheme, netloc, path_str, qs, "")))

    if raw:
        resolved = resolve(raw, variables)
        resolved = _collapse_schemes(resolved)
        parts = urlsplit(resolved)
        if not parts.scheme:
            resolved = "https://" + resolved
        return _collapse_schemes(resolved)
    return ""


def build_headers(request, variables):
    """Devuelve (headers_sin_auth, valor_authorization_explicito_o_None)."""
    headers = {}
    auth_header = None
    for h in request.get("header") or []:
        if not isinstance(h, dict):
            continue
        if h.get("disabled") is True:
            continue
        key = resolve(h.get("key") or "", variables)
        val = resolve(h.get("value") or "", variables)
        if not key:
            continue
        if key.lower() == "authorization":
            auth_header = val
            continue
        if key.lower() in ("host", "content-length"):
            continue  # requests los calcula
        headers[key] = val
    return headers, auth_header


def resolve_auth_block(auth_block, variables):
    """Si el bloque 'auth' de Postman es tipo bearer, devuelve el token."""
    if not isinstance(auth_block, dict):
        return None
    if auth_block.get("type") != "bearer":
        return None
    bearer = auth_block.get("bearer")
    if isinstance(bearer, list):
        for it in bearer:
            if isinstance(it, dict) and it.get("key") == "token":
                return resolve(it.get("value") or "", variables)
        if bearer and isinstance(bearer[0], dict):
            return resolve(bearer[0].get("value") or "", variables)
    elif isinstance(bearer, dict):
        return resolve(bearer.get("token") or bearer.get("value") or "", variables)
    return None


def effective_auth(request, inherited_auth, explicit_auth_header, variables):
    """Authorization efectivo y token Bearer.

    Prioridad: header Authorization explicito > auth de la solicitud >
    auth heredado (carpeta/coleccion).
    """
    if explicit_auth_header is not None:
        token = None
        m = re.match(r"\s*Bearer\s+(.+)\s*$", explicit_auth_header, re.IGNORECASE)
        if m:
            token = m.group(1).strip()
        return explicit_auth_header, token

    token = None
    req_auth = request.get("auth")
    if req_auth is not None:
        token = resolve_auth_block(req_auth, variables)
        if req_auth.get("type") not in (None, "bearer"):
            return None, None  # auth no-bearer explicito: no sintetizar Authorization
    if token is None:
        token = resolve_auth_block(inherited_auth, variables)

    if token:
        return "Bearer " + token, token
    return None, None


def build_body(request, variables):
    """Devuelve (kwargs_para_requests, nota)."""
    body = request.get("body")
    if not isinstance(body, dict) or body.get("disabled") is True:
        return {}, ""

    mode = body.get("mode")

    if mode == "raw":
        raw = resolve(body.get("raw") or "", variables)
        return {"data": raw.encode("utf-8")}, ""

    if mode == "urlencoded":
        data = {}
        for it in body.get("urlencoded") or []:
            if isinstance(it, dict) and it.get("disabled") is not True:
                data[resolve(it.get("key") or "", variables)] = resolve(it.get("value") or "", variables)
        return {"data": data}, ""

    if mode == "formdata":
        data = {}
        skipped_files = 0
        for it in body.get("formdata") or []:
            if not isinstance(it, dict) or it.get("disabled") is True:
                continue
            if it.get("type") == "file":
                skipped_files += 1
                continue
            data[resolve(it.get("key") or "", variables)] = resolve(it.get("value") or "", variables)
        note = "(%d campo(s) de archivo omitido(s))" % skipped_files if skipped_files else ""
        return {"data": data}, note

    if mode == "graphql":
        gql = body.get("graphql") or {}
        payload = {"query": resolve(gql.get("query") or "", variables)}
        gvars = gql.get("variables")
        if gvars:
            try:
                payload["variables"] = json.loads(resolve(gvars, variables))
            except Exception:
                payload["variables"] = resolve(gvars, variables)
        return {"data": json.dumps(payload).encode("utf-8")}, ""

    if mode == "file":
        return {}, "(cuerpo tipo 'file' no soportado; se envia sin cuerpo)"

    return {}, ""


def walk_items(items, variables, inherited_auth, out, prefix=""):
    """Recorre recursivamente la coleccion (carpetas anidadas incluidas)."""
    for item in items or []:
        if not isinstance(item, dict):
            continue
        name = item.get("name", "")
        full_name = (prefix + " / " + name).strip(" /") if prefix else name

        if "item" in item:  # carpeta
            folder_auth = item.get("auth") if item.get("auth") is not None else inherited_auth
            walk_items(item["item"], variables, folder_auth, out, full_name)
            continue

        request = item.get("request")
        if request is None:
            continue
        if isinstance(request, str):
            request = {"method": "GET", "url": request}

        method = (request.get("method") or "GET").upper()
        url = build_url(request.get("url"), variables)
        if not url:
            continue

        headers, explicit_auth = build_headers(request, variables)
        auth_header, bearer_token = effective_auth(request, inherited_auth, explicit_auth, variables)
        body_kwargs, body_note = build_body(request, variables)

        out.append(ReqSpec(
            name=full_name or method + " " + url,
            method=method,
            url=url,
            headers=headers,
            body_kwargs=body_kwargs,
            body_note=body_note,
            auth_header=auth_header,
            bearer_token=bearer_token,
        ))


def parse_collection(collection, environment):
    """Carga variables y devuelve la lista de ReqSpec de la coleccion."""
    variables = load_variables(environment, collection)
    specs = []
    walk_items(collection.get("item"), variables, collection.get("auth"), specs)
    return specs
