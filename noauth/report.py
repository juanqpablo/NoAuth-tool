# -*- coding: utf-8 -*-
"""Presentacion por terminal: banner, insignias, lineas por caso y resumen."""

from . import __version__
from .colors import C
from .verdicts import V_PASO, V_FALLO, V_NO_EJEC, V_SIN_HTTP, V_REVISAR

BANNER = r"""
     _   _          _          _    _     _
    | \ | |  ___    /_\   _  _ | |_ | |_  | |_
    |  \| | / _ \  / _ \ | || ||  _||   \ |  _|
    |_|\__| \___/ /_/ \_\ \_,_| \__||_||_| \__|
"""

# Insignia por veredicto: (texto, atributo de color en C). Ancho fijo para alinear.
BADGE_FOR = {
    V_PASO:     ("[ VALIDADO ]",      "GREEN"),
    V_FALLO:    ("[ NO VALIDADO ]",   "RED"),
    V_REVISAR:  ("[ REVISAR ]",       "YELLOW"),
    V_NO_EJEC:  ("[ NO EJECUTADO ]",  "GREY"),
    V_SIN_HTTP: ("[ SIN RESPUESTA ]", "MAGENTA"),
}
BADGE_W = 17
LABEL_W = 48


def badge(verdict):
    text, attr = BADGE_FOR.get(verdict, (verdict, ""))
    color = getattr(C, attr, "")
    return color + C.BOLD + text.ljust(BADGE_W) + C.RESET


def fmt_code(status):
    if status is None:
        return C.MAGENTA + "---" + C.RESET
    color = C.GREEN if 200 <= status < 400 else (C.YELLOW if status < 500 else C.RED)
    return color + str(status) + C.RESET


def _leader(label):
    lab = label if len(label) <= LABEL_W - 2 else label[:LABEL_W - 3] + "~"
    return (lab + " ").ljust(LABEL_W, ".")


def case_line(label, status, verdict, note="", extra_tag=""):
    scell = "HTTP " + fmt_code(status)
    note_txt = ("  " + C.GREY + note + C.RESET) if note else ""
    tag = ("  " + C.CYAN + extra_tag + C.RESET) if extra_tag else ""
    # La nota va justo tras la insignia (columna fija); el tag [fmt ...] al final.
    return "        " + C.DIM + _leader(label) + C.RESET + " " + scell + "  " + badge(verdict) + note_txt + tag


def control_line(label, status):
    scell = "HTTP " + fmt_code(status)
    if status is None:
        b = badge(V_SIN_HTTP)
        note = "  " + C.GREY + "sin respuesta del servidor" + C.RESET
    elif 200 <= status < 400:
        b = C.CYAN + C.BOLD + "[ CONTROL ]".ljust(BADGE_W) + C.RESET
        note = ""
    else:
        b = C.YELLOW + C.BOLD + "[ CONTROL? ]".ljust(BADGE_W) + C.RESET
        note = "  " + C.GREY + "baseline NO autorizado: revise el token valido" + C.RESET
    return "        " + C.DIM + _leader(label) + C.RESET + " " + scell + "  " + b + note


def endpoint_badge(variant_verdicts):
    if V_FALLO in variant_verdicts:
        return C.RED + C.BOLD + "AUTORIZACION ROTA" + C.RESET
    if any(v in (V_REVISAR, V_SIN_HTTP) for v in variant_verdicts):
        return C.YELLOW + C.BOLD + "REVISAR" + C.RESET
    if V_PASO in variant_verdicts:
        return C.GREEN + C.BOLD + "OK (rechaza credenciales invalidas)" + C.RESET
    return C.GREY + "SIN PRUEBAS (la solicitud no usa Authorization)" + C.RESET


def print_banner(proxy, token_type, verify, n_requests, has_expired, delay=0.0):
    print(C.BOLD + C.CYAN + BANNER + C.RESET)
    print(C.CYAN + "    Validador de autorizacion Bearer  |  Broken Access Control (OWASP)" + C.RESET)
    print()
    print(C.BOLD + C.CYAN + "  " + "-" * 72 + C.RESET)
    print("  Version       : " + C.BOLD + "NoAuth " + __version__ + C.RESET)
    print("  Proxy         : " + C.CYAN + (proxy or "(directo, sin proxy)") + C.RESET)
    print("  Tipo de token : " + token_type)
    print("  Verificar TLS : " + ("si" if verify else "no (se confia en el proxy)"))
    if delay and delay > 0:
        print("  Pausa req     : %.2fs entre solicitudes" % delay)
    print("  Solicitudes   : %d" % n_requests)
    print("  Token vencido : " + ("provisto" if has_expired else "NO provisto -> ese caso saldra NO EJECUTADO"))
    print(C.BOLD + C.CYAN + "  " + "-" * 72 + C.RESET)


def print_endpoint(idx, spec, rendered_lines, variant_verdicts):
    print()
    method_badge = C.CYAN + C.BOLD + ("%-6s" % spec.method) + C.RESET
    print("  " + C.BOLD + "[%02d]" % idx + C.RESET + " " + method_badge + " "
          + C.BOLD + spec.path_display + C.RESET)
    print("       " + C.GREY + "host: %s   (%s)" % (spec.host_display, spec.name) + C.RESET)
    if spec.body_note:
        print("       " + C.GREY + "cuerpo: %s" % spec.body_note + C.RESET)
    for line in rendered_lines:
        print(line)
    print("        " + C.DIM + "-> Resultado del endpoint: " + C.RESET + endpoint_badge(variant_verdicts))


def print_summary(summary, findings, no_encontrados=None):
    print()
    print(C.BOLD + C.CYAN + "  " + "=" * 72 + C.RESET)
    print(C.BOLD + "  RESUMEN" + C.RESET)
    print(C.BOLD + C.CYAN + "  " + "-" * 72 + C.RESET)
    for v in (V_PASO, V_FALLO, V_REVISAR, V_NO_EJEC, V_SIN_HTTP):
        print("    %s x %d" % (badge(v), summary.get(v, 0)))

    if findings:
        # Lista de endpoints UNICOS con autorizacion rota (al menos un caso NO VALIDADO).
        roto = []
        for method, path, label, status in findings:
            clave = (method, path)
            if clave not in roto:
                roto.append(clave)
        print()
        print("  " + C.RED + C.BOLD + "Endpoints con AUTORIZACION ROTA (%d):" % len(roto) + C.RESET)
        for method, path in roto:
            print("    " + C.RED + C.BOLD + "- [%s] %s" % (method, path) + C.RESET)

        print()
        print("  " + C.RED + C.BOLD + "Detalle por caso (NO VALIDADO) - revisar en Burp:" + C.RESET)
        for method, path, label, status in findings:
            print("    " + C.RED + "- [%s] %s" % (method, path) + C.RESET
                  + C.GREY + "  ::  %s  ->  HTTP %s" % (label, status) + C.RESET)

    if no_encontrados:
        # endpoints unicos cuyo control respondio 404 (ruta inexistente)
        vistos = []
        for method, path in no_encontrados:
            if (method, path) not in vistos:
                vistos.append((method, path))
        print()
        print("  " + C.YELLOW + C.BOLD + "Endpoints con ruta inexistente (404) (%d):" % len(vistos) + C.RESET)
        for method, path in vistos:
            print("    " + C.YELLOW + "- [%s] %s" % (method, path) + C.RESET)

    print(C.BOLD + C.CYAN + "  " + "=" * 72 + C.RESET)
    print("  " + C.GREY + "Trafico enviado por el proxy; revise Burp -> HTTP history para "
          "evidencia y continuar pruebas manuales." + C.RESET)
