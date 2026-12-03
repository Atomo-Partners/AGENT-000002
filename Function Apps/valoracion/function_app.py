"""App de valoración de AGENT-000002 · Fase 2: tesis, valoración y modelo en Excel.

POST /api/preparar-tesis        Base de la tesis en la ancla del plan, referentes y continuidad (antes del agente de tesis).
POST /api/evaluar-tesis         Evalúa las fórmulas del agente de tesis, valida, decide el reintento y clasifica.
POST /api/calcular-valoracion   Entre el paso A y el paso B de valoración: corredor, puente a patrimonio, flujo,
                                retorno, múltiplo máximo de entrada, football field, sensibilidad.
POST /api/exportar-excel        El modelo de valoración en Excel, con fórmulas vivas, en base64.

El motor (kpi_engine.py), configuracion.py y config_base/ son una copia de los de la app analisis.
La configuración propia está en config/ (tesis.json, valoracion.json). Ver README.md.
"""
import json
import logging

import azure.functions as func

import configuracion
from excel_modelo import exportar_excel as _exportar_excel
from tesis import evaluar_tesis as _evaluar_tesis, preparar_tesis as _preparar_tesis
from valoracion import calcular_valoracion as _calcular_valoracion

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
        resultado = funcion(payload, configuracion.cargar())
    except ValueError as e:
        return _respuesta({"error": str(e)}, 422)
    except Exception:
        logging.exception("Error inesperado en %s", nombre)
        return _respuesta({"error": f"Error inesperado en {nombre}; revisa los logs de la Function"}, 500)
    return _respuesta(resultado, 200)


@app.route(route="preparar-tesis", methods=["POST"])
def preparar_tesis(req: func.HttpRequest) -> func.HttpResponse:
    return _ejecutar(req, ["cifras", "kpis"], _preparar_tesis, "preparar-tesis")


@app.route(route="evaluar-tesis", methods=["POST"])
def evaluar_tesis(req: func.HttpRequest) -> func.HttpResponse:
    return _ejecutar(req, ["tesis", "base_tesis", "cifras"], _evaluar_tesis, "evaluar-tesis")


@app.route(route="calcular-valoracion", methods=["POST"])
def calcular_valoracion(req: func.HttpRequest) -> func.HttpResponse:
    return _ejecutar(req, ["seleccion", "tesis", "base_tesis", "cifras"], _calcular_valoracion, "calcular-valoracion")


@app.route(route="exportar-excel", methods=["POST"])
def exportar_excel(req: func.HttpRequest) -> func.HttpResponse:
    return _ejecutar(req, ["cifras", "base_tesis", "evaluacion_tesis", "valoracion"], _exportar_excel, "exportar-excel")
