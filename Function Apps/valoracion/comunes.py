"""Ayudantes que comparten tesis.py, valoracion.py y excel_modelo.py dentro de la app de valoración:
lectura de la configuración propia de la app (config/), conversión tolerante de entradas del agente y la
evaluación de una fórmula del agente contra las cifras. Nada de aquí lo produce un LLM.
"""
import json
import os
import re

from kpi_engine import ErrorFormula, _a_numero, _evaluar, como_objeto, compilar, constantes_inusuales, expandir

CARPETA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config")
PARAMETRO = re.compile(r"\[\s*([A-Za-z_][A-Za-z0-9_]*)\s*\]")


def leer_config(nombre):
    """Un JSON de la configuración propia de la app (config/tesis.json, config/valoracion.json)."""
    with open(os.path.join(CARPETA, nombre), encoding="utf-8") as f:
        return json.load(f)


def num(v):
    return _a_numero(v)


def frac(v):
    """Porcentaje a fracción: 0.19 queda igual; 19 pasa a 0.19 (el prompt pide fracciones, pero se tolera)."""
    n = num(v)
    if n is None:
        return None
    return n / 100 if abs(n) > 1 else n


def lista(v):
    v = como_objeto(v)
    return v if isinstance(v, list) else []


def dic(v):
    v = como_objeto(v)
    return v if isinstance(v, dict) else {}


def parametros(valor):
    """[{"nombre": "x", "valor": 1}] o {"x": 1} -> {"x": 1.0}. Nombres en minúsculas."""
    valor = como_objeto(valor)
    pares = valor.items() if isinstance(valor, dict) else [
        (p.get("nombre"), p.get("valor")) for p in (valor or []) if isinstance(p, dict)]
    salida = {}
    for nombre, v in pares:
        n = num(v)
        if nombre and n is not None:
            salida[str(nombre).strip().lower()] = n
    return salida


def evaluar_expresion(formula, parametros, cifras, macros, ancla_expr, anio):
    """Valor de una fórmula del agente en un año. Devuelve (valor, fórmula usada, conceptos, constantes raras).
    Lanza ErrorFormula con un mensaje que el agente pueda corregir."""
    if not isinstance(formula, str) or not formula.strip():
        raise ErrorFormula("la fórmula está vacía")
    f = formula.replace("×", "*").replace("÷", "/").replace("−", "-").replace("–", "-")
    f = PARAMETRO.sub(lambda m: "{p__" + m.group(1).lower() + "}", f)
    primera_falta = None
    for candidata in expandir(f, macros, ancla_expr):
        arbol, variables = compilar(candidata)
        valores, falta = {}, []
        # Como en kpi_engine: si la fórmula mezcla balance (tasa de cierre) con resultados o flujo (tasa promedio),
        # cada saldo se lleva a la tasa promedio de su año antes de evaluar.
        secciones = {cifras.secciones.get(c) for c, _, _ in variables.values()
                     if not c.startswith("p__") and c in cifras.series}
        ajustar = "balance" in secciones and bool(secciones & {"resultados", "flujo"})
        for nombre, (clave, rezago, opcional) in variables.items():
            if clave.startswith("p__"):
                p = clave[3:]
                if p not in parametros:
                    falta.append(f"el parámetro [{p}] no está declarado en parametros")
                else:
                    valores[nombre] = parametros[p]
                continue
            serie = cifras.series.get(clave)
            if serie is None:
                if opcional:
                    valores[nombre] = 0.0
                else:
                    falta.append(f"el concepto {{{clave}}} no existe en las cifras (ver conceptos_disponibles)")
                continue
            v = serie.get(anio - rezago)
            if v is None:
                falta.append(f"{{{clave}}} no tiene valor en {anio - rezago}")
                continue
            if ajustar and cifras.secciones.get(clave) == "balance":
                t = cifras.tasas.get(anio - rezago) or {}
                if t.get("balance") and t.get("resultados"):
                    v = v * t["balance"] / t["resultados"]
            valores[nombre] = v
        if not falta:
            try:
                valor = _evaluar(arbol, valores)
            except ZeroDivisionError:
                raise ErrorFormula("división por cero")
            conceptos = sorted({c for c, _, _ in variables.values() if not c.startswith("p__")})
            return valor, candidata, conceptos, constantes_inusuales(arbol)
        primera_falta = primera_falta or falta
    raise ErrorFormula("; ".join(primera_falta or ["no se pudo evaluar"]))
