"""App de memo de AGENT-000002 · Fase 2: auditar y dibujar el memo.

POST /api/auditar      Revisa cada cifra del memo contra los JSON de origen. No corrige: reporta.
POST /api/renderizar   Convierte memo_largo y memo_corto en HTML con el formato del deck de Atomo.

No usa config_base/ ni el motor de fórmulas. Ver README.md.
"""
import json
import logging

import azure.functions as func

from memo import auditar_memo as _auditar_memo
from render_memo import renderizar_memo as _renderizar_memo

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


def _respuesta(cuerpo, codigo):
    # allow_nan=False: un NaN o infinito rompería el Parse JSON del Logic App; mejor un 500 claro.
    return func.HttpResponse(json.dumps(cuerpo, ensure_ascii=False, allow_nan=False), status_code=codigo,
                             mimetype="application/json", charset="utf-8")


def _leer(req):
    entrada = req.get_json()
    if isinstance(entrada, str):  # Logic Apps a veces manda el JSON como texto
        entrada = json.loads(entrada)
    return entrada


def _ejecutar(req, requeridos, funcion, nombre):
    try:
        payload = _leer(req)
    except ValueError:
        return _respuesta({"error": "El body no es un JSON válido"}, 400)
    if not isinstance(payload, dict) or any(c not in payload for c in requeridos):
        return _respuesta({"error": f"El body debe traer al menos {requeridos}"}, 400)
    try:
        resultado = funcion(payload, None)
    except ValueError as e:
        return _respuesta({"error": str(e)}, 422)
    except Exception:
        logging.exception("Error inesperado en %s", nombre)
        return _respuesta({"error": f"Error inesperado en {nombre}; revisa los logs de la Function"}, 500)
    return _respuesta(resultado, 200)


@app.route(route="auditar", methods=["POST"])
def auditar(req: func.HttpRequest) -> func.HttpResponse:
    return _ejecutar(req, ["memo_largo", "fuentes"], _auditar_memo, "auditar")


@app.route(route="renderizar", methods=["POST"])
def renderizar(req: func.HttpRequest) -> func.HttpResponse:
    return _ejecutar(req, ["memo_largo"], _renderizar_memo, "renderizar")
