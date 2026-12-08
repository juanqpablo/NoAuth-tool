# -*- coding: utf-8 -*-
"""Interfaz de linea de comandos de NoAuth."""

import sys
import argparse

from . import __version__
from .colors import disable_colors
from .runner import run


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        prog="noauth",
        description="Valida la autorizacion Bearer de tus APIs a partir de una "
                    "coleccion de Postman, su ambiente y un proxy (p.ej. Burp).",
    )
    p.add_argument("collection", help="Archivo de coleccion de Postman (JSON)")
    p.add_argument("environment", help="Archivo de ambiente de Postman (JSON)")
    p.add_argument("--proxy", default=None,
                   help="Proxy para TODO el trafico de NoAuth, p.ej. http://127.0.0.1:8080 "
                        "(opcional; si se omite, el trafico va directo)")
    p.add_argument("--token-type", "-token-type", dest="token_type",
                   choices=["oauth2", "jwt", "uuid", "opaque", "auto"], default="auto",
                   help="Tipo de token para la credencial bien formada desconocida (default: auto)")
    p.add_argument("--oauth2-as-jwt", action="store_true",
                   help="Con --token-type oauth2, generar SIEMPRE un JWT (en vez de adaptarse al token real)")
    p.add_argument("--expired-token", dest="expired_token", default=None,
                   help="Token realmente vencido (texto)")
    p.add_argument("--expired-token-file", dest="expired_token_file", default=None,
                   help="Archivo con el token realmente vencido")
    p.add_argument("--timeout", type=float, default=120.0,
                   help="Timeout por solicitud en segundos (default 120)")
    p.add_argument("--delay", type=float, default=0.0,
                   help="Pausa en segundos ENTRE cada solicitud (default 0; p.ej. 1.5 "
                        "para ir mas lento y no saturar el servidor / evitar rate-limit)")
    p.add_argument("--verify", action="store_true",
                   help="Verificar certificados TLS (por defecto NO, para confiar en el proxy sin PEM)")
    p.add_argument("--no-color", action="store_true", help="Desactivar colores")
    p.add_argument("--only", default=None,
                   help="Filtrar solicitudes cuyo nombre contenga este texto (subcadena)")
    p.add_argument("--version", action="version", version="NoAuth " + __version__)
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    if args.no_color or not sys.stdout.isatty():
        disable_colors()
    try:
        sys.exit(run(args))
    except KeyboardInterrupt:
        sys.stderr.write("\nInterrumpido por el usuario (Ctrl+C).\n")
        sys.exit(130)


if __name__ == "__main__":
    main()
