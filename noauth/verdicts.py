# -*- coding: utf-8 -*-
"""Veredictos y la logica que decide cada uno segun el estado HTTP."""

V_PASO = "PASO"                     # la credencial invalida/ausente fue rechazada
V_FALLO = "FALLO"                   # la credencial invalida/ausente fue aceptada
V_NO_EJEC = "NO EJECUTADO"          # el caso no pudo prepararse
V_SIN_HTTP = "SIN RESPUESTA HTTP"   # no hubo respuesta HTTP (conexion/timeout)
V_REVISAR = "REVISAR"               # respuesta ambigua (p.ej. 404) que NO se cuenta como validada


def verdict_for(status, is_control, control_status):
    """Devuelve (veredicto, nota) para un estado HTTP dado.

    Un 404 (u otro estado ambiguo) NUNCA se cuenta automaticamente como
    autorizacion validada: se marca REVISAR.
    """
    if status is None:
        return V_SIN_HTTP, ""

    if is_control:
        if 200 <= status < 400:
            return V_PASO, "baseline autorizado"
        if status in (401, 403):
            return V_REVISAR, "baseline NO autorizado: revise el token valido"
        if status == 404:
            return V_REVISAR, "baseline 404: ruta inexistente"
        return V_REVISAR, "baseline inesperado"

    # Variantes con credencial invalida/ausente: deben ser rechazadas.
    if status in (401, 403):
        return V_PASO, "rechazo de autorizacion"
    if status in (400, 422):
        return V_PASO, "rechazada (posible token mal formado)"
    if 200 <= status < 300:
        return V_FALLO, "credencial invalida/ausente ACEPTADA"
    if status == 404:
        return V_REVISAR, "404: ruta inexistente o auth oculta; no se valida automaticamente"
    if 300 <= status < 400:
        return V_REVISAR, "redireccion; inspeccione Location/login en Burp"
    if status == 429:
        return V_REVISAR, "rate limit; reintente"
    if 500 <= status < 600:
        return V_REVISAR, "error del servidor"
    return V_REVISAR, "estado inesperado"
