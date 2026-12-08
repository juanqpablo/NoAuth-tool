# NoAuth

Validador de autorizacion **Bearer** para APIs propias, enfocado en la categoria
**Broken Access Control (OWASP Top 10)**. A partir de una coleccion de Postman y
su archivo de ambiente, recorre todas las solicitudes (incluidas carpetas
anidadas), resuelve las variables y por cada endpoint ejecuta la solicitud
original como **control** mas un conjunto de variantes con credenciales
invalidas/ausentes. Todo el trafico se envia por un proxy (p.ej. **Burp Suite**)
para dejar evidencia en el HTTP history y continuar las pruebas manuales.

> Uso responsable: emplea NoAuth unicamente contra APIs propias o con
> autorizacion explicita para probarlas.

## Instalacion

```
pip install -r requirements.txt
```

O como paquete (deja disponible el comando `noauth`):

```
pip install .
```

## Uso

```
python -m noauth COLECCION.json AMBIENTE.json --proxy http://127.0.0.1:8080
```

o, si lo instalaste como paquete:

```
noauth COLECCION.json AMBIENTE.json --proxy http://127.0.0.1:8080
```

Para probar otra API: cambia los archivos de coleccion/ambiente y vuelve a
ejecutar el mismo comando.

### Argumentos

| Argumento | Descripcion |
|---|---|
| `collection` | Archivo de coleccion de Postman (JSON). |
| `environment` | Archivo de ambiente de Postman (JSON). |
| `--proxy URL` | Proxy para TODO el trafico de NoAuth (opcional; sin PEM, la verificacion TLS se omite para confiar en el proxy). |
| `--token-type` / `-token-type` | `oauth2`, `jwt`, `uuid`, `opaque` o `auto` (default). Define el formato de la credencial "bien formada desconocida". |
| `--oauth2-as-jwt` | Con `--token-type oauth2`, generar SIEMPRE un JWT en vez de adaptarse al token real. |
| `--expired-token` / `--expired-token-file` | Token realmente vencido (texto o archivo). Si falta, ese caso sale `NO EJECUTADO`. |
| `--timeout` | Timeout por solicitud en segundos (default 120). |
| `--delay SEGUNDOS` | Pausa entre cada solicitud (default 0). Úsalo para ir más lento y no saturar el servidor o evitar rate-limiting/WAF, p.ej. `--delay 1.5`. |
| `--verify` | Verificar certificados TLS (por defecto no). |
| `--no-color` | Desactivar colores. |
| `--only TEXTO` | Filtrar solicitudes cuyo nombre contenga `TEXTO`. |

### Casos por endpoint

1. **Control** — la solicitud original con el token valido (baseline).
2. Token reemplazado por letras `a` del mismo largo (mal formado).
3. `Authorization: Bearer null` (valor `null` literal).
4. `Authorization: Bearer` sin ningun valor.
5. Solicitud sin encabezado `Authorization`.
6. Token realmente vencido.
7. Token con formato valido, desconocido/revocado (para distinguirlo de un valor mal formado).

### Veredictos

| Veredicto | Significado |
|---|---|
| `VALIDADO` | La credencial invalida/ausente fue rechazada (401/403, o 400/422). |
| `NO VALIDADO` | Fue **aceptada** (2xx): posible autorizacion rota. |
| `REVISAR` | Respuesta ambigua (404, 3xx, 5xx, 429): **no** se cuenta como validada. Un 404 por ruta inexistente nunca se asume como autorizacion correcta. |
| `NO EJECUTADO` | El caso no pudo prepararse (p.ej. falta el token vencido). |
| `SIN RESPUESTA HTTP` | No hubo respuesta (conexion/timeout). |

Codigo de salida: `1` si hubo algun `NO VALIDADO`, `0` en caso contrario, `130` si se
interrumpio con `Ctrl+C`.

El resumen final lista los **endpoints con autorizacion rota** (los que aceptaron alguna
credencial invalida/ausente) y luego el detalle por caso. Puedes cortar la ejecucion en
cualquier momento con `Ctrl+C`: se detiene limpio y muestra el resumen de lo ejecutado
hasta ese punto.

## Estructura

```
noauth/
  __init__.py      version del paquete
  __main__.py      permite  python -m noauth
  cli.py           parseo de argumentos y punto de entrada
  colors.py        colores ANSI
  verdicts.py      constantes de veredicto y logica verdict_for()
  postman.py       lectura de coleccion/ambiente (variables, URL, headers, cuerpo)
  tokens.py        deteccion de tipo de token y credencial bien formada
  cases.py         definicion de los casos de prueba
  client.py        sesion con proxy y envio de solicitudes
  report.py        banner, insignias y salida por terminal
  runner.py        orquestacion por endpoint
```

## Seguridad y privacidad

- **No subas datos reales**: el `.gitignore` excluye `*.postman_collection.json`,
  `*.postman_environment.json`, `*_environment.json`, `*token*.txt` y `secrets*`.
  Manten tus colecciones, ambientes y tokens reales fuera del repositorio.
- NoAuth **no imprime** los tokens en la terminal.
- La verificacion TLS se desactiva solo para confiar en el proxy; usa `--verify`
  si no usas proxy y quieres validar certificados.
