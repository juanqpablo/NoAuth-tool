# -*- coding: utf-8 -*-
"""Orquestacion: carga archivos, prepara casos por endpoint y ejecuta/reporta."""

import sys
import json
import time

from . import report
from .cases import case_definitions
from .client import make_session, execute
from .postman import parse_collection
from .tokens import make_wellformed_unknown
from .verdicts import V_PASO, V_FALLO, V_NO_EJEC, V_SIN_HTTP, V_REVISAR, verdict_for


def _load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _load_expired(args):
    if args.expired_token:
        return args.expired_token.strip()
    if args.expired_token_file:
        with open(args.expired_token_file, "r", encoding="utf-8") as f:
            return f.read().strip()
    return None


def run(args):
    """Ejecuta NoAuth con los argumentos ya parseados. Devuelve el codigo de salida."""
    # Token vencido (opcional)
    try:
        expired = _load_expired(args)
    except OSError as e:
        sys.stderr.write("ERROR leyendo --expired-token-file: %s\n" % e)
        return 2

    # Archivos de coleccion y ambiente
    try:
        collection = _load_json(args.collection)
        environment = _load_json(args.environment)
    except (OSError, json.JSONDecodeError) as e:
        sys.stderr.write("ERROR cargando archivos JSON: %s\n" % e)
        return 2

    specs = parse_collection(collection, environment)
    if args.only:
        specs = [s for s in specs if args.only.lower() in s.name.lower()]
    if not specs:
        sys.stderr.write("No se encontraron solicitudes en la coleccion.\n")
        return 1

    session = make_session(proxy=args.proxy, verify=args.verify)
    token_type = args.token_type

    report.print_banner(args.proxy, token_type, args.verify, len(specs), bool(expired), args.delay)

    cases = case_definitions()
    summary = {V_PASO: 0, V_FALLO: 0, V_NO_EJEC: 0, V_SIN_HTTP: 0, V_REVISAR: 0}
    findings = []
    no_encontrados = []  # endpoints cuyo control respondio 404 (ruta inexistente)

    interrupted = False
    try:
        for idx, spec in enumerate(specs, start=1):
            has_auth = spec.auth_header is not None
            has_token = bool(spec.bearer_token)

            wellformed = None
            wf_type = token_type
            if has_auth and (has_token or token_type != "auto"):
                try:
                    wellformed, wf_type = make_wellformed_unknown(
                        token_type, spec.bearer_token, oauth2_as_jwt=args.oauth2_as_jwt)
                except Exception:
                    wellformed = None

            ctx = {
                "token": spec.bearer_token or "",
                "expired": expired or "",
                "wellformed": wellformed or "",
            }

            control_status = None
            rendered = []
            variant_verdicts = []

            for case in cases:
                cid = case["id"]
                label = case["label"]
                is_control = case.get("control", False)

                no_ejec_reason = None
                auth_value = None
                if is_control:
                    auth_value = spec.auth_header
                elif case.get("requiere_auth") and not has_auth:
                    no_ejec_reason = "la solicitud original no envia Authorization Bearer"
                elif case.get("requiere_token") and not has_token:
                    no_ejec_reason = "la solicitud original no tiene token Bearer que mutar"
                elif case.get("requiere_expirado") and not expired:
                    no_ejec_reason = "no se proporciono token vencido (--expired-token[-file])"
                elif case.get("requiere_wellformed") and not wellformed:
                    no_ejec_reason = "no se pudo generar la credencial bien formada"
                else:
                    try:
                        auth_value = case["build"](ctx)
                    except Exception as e:
                        no_ejec_reason = "error preparando el caso: %s" % e

                if no_ejec_reason is not None:
                    summary[V_NO_EJEC] += 1
                    variant_verdicts.append(V_NO_EJEC)
                    rendered.append(report.case_line(label, None, V_NO_EJEC, note=no_ejec_reason))
                    continue

                status, detail = execute(session, spec, auth_value, timeout=args.timeout, verify=args.verify)
                if args.delay > 0:
                    time.sleep(args.delay)

                if is_control:
                    control_status = status
                    if status is None:
                        summary[V_SIN_HTTP] += 1
                    rendered.append(report.control_line(label, status))
                    continue

                verdict, note = verdict_for(status, is_control, control_status)
                summary[verdict] += 1
                variant_verdicts.append(verdict)
                if verdict == V_FALLO:
                    findings.append((spec.method, spec.path_display, label, status))

                if status is None and detail:
                    note = detail
                extra_tag = ("[fmt %s]" % wf_type) if (cid == "token_valido_desconocido" and wf_type) else ""
                rendered.append(report.case_line(label, status, verdict, note=note, extra_tag=extra_tag))

            if control_status == 404:
                no_encontrados.append((spec.method, spec.path_display))

            report.print_endpoint(idx, spec, rendered, variant_verdicts)
    except KeyboardInterrupt:
        interrupted = True
        print()
        print("  Interrumpido con Ctrl+C. Mostrando resumen de lo ejecutado hasta aqui.")

    report.print_summary(summary, findings, no_encontrados)
    if interrupted:
        return 130
    return 1 if summary[V_FALLO] else 0
