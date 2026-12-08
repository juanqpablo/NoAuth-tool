# -*- coding: utf-8 -*-
"""Definicion de los casos de prueba (una sola vez, sin duplicar por solicitud).

Cada caso es un dict:
  id            identificador interno
  label         texto que se muestra
  control       (bool) es la solicitud original de control
  requiere_auth (bool) necesita que la solicitud original use Authorization
  requiere_token    necesita un token Bearer en la original para mutarlo
  requiere_expirado necesita el token vencido provisto por el usuario
  requiere_wellformed necesita la credencial bien formada generada
  build(ctx)    -> valor del header Authorization, o OMIT_AUTH para quitarlo

ctx = {"token": <token original>, "expired": <token vencido>, "wellformed": <cred>}
"""

# Sentinela: el builder lo devuelve para ELIMINAR por completo el header Authorization.
OMIT_AUTH = object()


def case_definitions():
    return [
        {
            "id": "control",
            "label": "Solicitud original (control, con token valido)",
            "control": True,
        },
        {
            "id": "token_aaaa",
            "label": "Token reemplazado por letras 'a' (mismo largo)",
            "requiere_token": True,
            "build": lambda ctx: "Bearer " + ("a" * len(ctx["token"])),
        },
        {
            "id": "bearer_null",
            "label": "Authorization: Bearer null (valor null literal)",
            "requiere_auth": True,
            "build": lambda ctx: "Bearer null",
        },
        {
            "id": "bearer_vacio",
            "label": "Authorization: Bearer sin ningun valor",
            "requiere_auth": True,
            "build": lambda ctx: "Bearer",
        },
        {
            "id": "sin_authorization",
            "label": "Solicitud sin encabezado Authorization",
            "requiere_auth": True,
            "build": lambda ctx: OMIT_AUTH,
        },
        {
            "id": "token_expirado",
            "label": "Token realmente vencido",
            "requiere_auth": True,
            "requiere_expirado": True,
            "build": lambda ctx: "Bearer " + ctx["expired"],
        },
        {
            "id": "token_valido_desconocido",
            "label": "Token con formato valido, desconocido/revocado",
            "requiere_auth": True,
            "requiere_wellformed": True,
            "build": lambda ctx: "Bearer " + ctx["wellformed"],
        },
    ]
