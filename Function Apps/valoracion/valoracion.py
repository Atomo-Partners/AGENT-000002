"""Valoración de AGENT-000002 · Fase 2 (ruta calcular_valoracion).

Corre entre el paso A (el agente selecciona) y el paso B (el agente lee). El agente decide la muestra, la ubicación
en el rango, las líneas del puente, las razones históricas y los pasos de la sensibilidad; esta Function calcula
todo lo demás. Nada de lo que sale de aquí lo produce un LLM.

Moneda. Las cifras llegan en miles de USD: EMIS convierte resultados y flujo a la tasa promedio del año y el
balance a la tasa de cierre. La valoración se hace en la moneda original del reporte: cada cifra se reexpresa con
la tasa que EMIS usó para su estado (cifras_compactas.tasas) y el resultado se convierte a USD solo al final, a
una tasa única. Las tasas que declara el agente se contrastan, no se usan.

Guardas (prompt de valoración): ancla_no_positiva, moneda_tesis_inconsistente, flujo_no_determinable.
El múltiplo de salida es igual al de entrada por construcción: no es configurable.
"""
import math
from functools import lru_cache

from comunes import dic as _dict, evaluar_expresion, frac as _frac, leer_config, lista as _lista, num as _num
from comunes import parametros as _parametros
from configuracion import normalizar
from kpi_engine import Cifras, ErrorFormula, como_objeto

VERSION_VALORACION = "1.1"   # 1.1 (2026-12-01): tabla_multiplos
CASOS = ("bajo", "medio", "alto")
ESCENARIOS = ("piso", "medio", "techo")
BASES = {"ventas": "ventas", "ingresos": "ventas", "revenue": "ventas", "sales": "ventas", "evventas": "ventas",
         "ebitda": "ebitda", "evebitda": "ebitda", "ebit": "ebit", "evebit": "ebit",
         "utilidadoperacional": "ebit", "utilidadoperativa": "ebit"}
RAZONES = {"capex": "capex_sobre_ventas", "capital": "capital_trabajo_sobre_ventas", "ktno": "capital_trabajo_sobre_ventas",
           "deprec": "depreciacion_sobre_ventas"}


@lru_cache(maxsize=1)
def config_valoracion():
    return leer_config("valoracion.json")


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _r(v, d=2):
    return None if v is None or not math.isfinite(v) else round(v, d)


def _percentil(valores, p):
    """Percentil con interpolación lineal (el de PERCENTILE.INC de Excel)."""
    v = sorted(valores)
    if not v:
        return None
    pos = (len(v) - 1) * p
    i = int(math.floor(pos))
    return v[i] if i + 1 >= len(v) else v[i] + (v[i + 1] - v[i]) * (pos - i)


def _multiplo(v):
    """7.5, '7,5x' o '7.5 x' -> 7.5"""
    if isinstance(v, str):
        v = v.lower().replace("x", "").strip()
    return _num(v)


def _base(texto):
    k = normalizar(texto)
    if k in BASES:
        return BASES[k]
    for clave in ("ebitda", "ebit", "ventas", "ingresos", "revenue", "sales"):  # "EV/EBITDA LTM", "múltiplo de ventas"
        if clave in k:
            return BASES[clave]
    return None


class _Registro:
    def __init__(self):
        self.pendientes, self.advertencias = [], []

    def pendiente(self, codigo, elemento, regla, detalle, que_corregir):
        self.pendientes.append({"codigo": codigo, "elemento": elemento, "regla_del_prompt": regla,
                                "detalle": detalle, "que_corregir": que_corregir})


class _Moneda:
    """Reexpresa los montos de EMIS (miles de USD) en la moneda original del reporte."""

    def __init__(self, cifras, cifras_crudas, reg):
        crudas = _dict(cifras_crudas)
        crudas = _dict(crudas.get("cifras_compactas")) or crudas
        original = str(crudas.get("moneda_original") or "").strip()
        self.cifras = cifras
        self.en_usd = not cifras.tasas or normalizar(original).startswith("usd")
        self.nombre = "USD (miles)" if self.en_usd else (original or "moneda original (miles)")
        if not cifras.tasas and not normalizar(original).startswith("usd"):
            reg.advertencias.append("EMIS no trae tasas de cambio: la valoración queda en USD, con el balance a la tasa "
                                    "de cierre y los resultados a la tasa promedio")

    def tasa(self, anio, seccion):
        if self.en_usd:
            return 1.0
        t = self.cifras.tasas.get(anio) or {}
        return t.get(seccion if seccion in ("balance", "flujo") else "resultados") or t.get("resultados")

    def local(self, usd, anio, seccion):
        t = self.tasa(anio, seccion)
        return None if usd is None or not t else usd * t

    def por_anio(self):
        return [{"anio": a, "promedio_resultados_y_flujo": (self.cifras.tasas[a] or {}).get("resultados"),
                 "cierre_balance": (self.cifras.tasas[a] or {}).get("balance")} for a in sorted(self.cifras.tasas)]


# ---------------------------------------------------------------------------
# Piezas del cálculo
# ---------------------------------------------------------------------------
def _valor(formula, cifras, cfg, ancla_expr, anio, parametros=None):
    return evaluar_expresion(formula, _parametros(parametros), cifras, cfg.formulas.get("macros"), ancla_expr, anio)[0]


def _valor_o_none(formula, cifras, cfg, ancla_expr, anio):
    try:
        return _valor(formula, cifras, cfg, ancla_expr, anio)
    except ErrorFormula:
        return None


def _comparables(sel, ancla_base, estructura, cfg_v, reg):
    """Traduce cada múltiplo incluido a la base del ancla y arma los estadísticos de las dos muestras.
    estructura: {ventas, ebitda, ebit, ancla} del target en el año base (para la traducción de respaldo)."""
    comp = _dict(sel.get("comparables"))
    traducidos, por_id, muestras = [], {}, {"bolsa": [], "transacciones": []}
    for muestra in muestras:
        for c in _lista(comp.get(muestra)):
            if not isinstance(c, dict):
                continue
            cid = str(c.get("id") or "?")
            fila = {"id": cid, "muestra": muestra, "nombre": c.get("compania") or c.get("target"),
                    "pais": c.get("pais"), "incluido": bool(c.get("incluido")),
                    "multiplo_original": _multiplo(c.get("multiplo")), "base_origen": c.get("base"),
                    "multiplo_traducido": None, "regla": None, "advertencia": ""}
            traducidos.append(fila)
            if not fila["incluido"]:
                continue
            base, m = _base(c.get("base")), fila["multiplo_original"]
            if m is None or m <= 0 or base is None:
                reg.pendiente("MULTIPLO_NO_COMPUTABLE", cid,
                              "Cada comparable incluido lleva su múltiplo como número y su base declarada (ventas, EBITDA o EBIT)",
                              f"multiplo={c.get('multiplo')!r}, base={c.get('base')!r}",
                              "Escribe el múltiplo como número positivo y la base como ventas, ebitda o ebit, o exclúyelo")
                continue
            if base == ancla_base:
                fila["multiplo_traducido"], fila["regla"] = _r(m, 4), "misma_base"
            else:
                ejes = _dict(c.get("ejes"))
                margen = {"ventas": 1.0, "ebitda": _frac(ejes.get("margen_ebitda")), "ebit": _frac(ejes.get("margen_ebit"))}
                origen, destino = margen.get(base), margen.get(ancla_base)
                if origen and destino and origen > 0 and destino > 0:
                    fila["multiplo_traducido"], fila["regla"] = _r(m * origen / destino, 4), "margen_del_comparable"
                elif estructura.get(base) and estructura.get("ancla") and estructura[base] > 0 and estructura["ancla"] > 0:
                    fila["multiplo_traducido"] = _r(m * estructura[base] / estructura["ancla"], 4)
                    fila["regla"] = "estructura_del_target"
                    fila["advertencia"] = ("El comparable no trae el margen necesario: es su múltiplo sobre "
                                           f"{base} aplicado a la estructura del target, no su múltiplo real")
                    reg.advertencias.append(f"{cid}: traducido con la estructura del target ({base} -> {ancla_base})")
                else:
                    reg.advertencias.append(f"{cid}: no se pudo traducir de {base} a {ancla_base}; queda fuera de la muestra")
                    continue
            por_id[cid] = fila["multiplo_traducido"]
            muestras[muestra].append(fila["multiplo_traducido"])
    estadisticos = {}
    for muestra, valores in muestras.items():
        estadisticos[muestra] = {
            "n": len(valores), "mediana": _r(_percentil(valores, 0.5), 4), "p25": _r(_percentil(valores, 0.25), 4),
            "p75": _r(_percentil(valores, 0.75), 4), "minimo": _r(min(valores), 4) if valores else None,
            "maximo": _r(max(valores), 4) if valores else None,
            "muestra_suficiente": len(valores) >= cfg_v["minimo_muestra"], "vacia": not valores}
    return traducidos, por_id, muestras, estadisticos


def _estadisticos_base(valores, minimo):
    return {"n": len(valores), "p25": _r(_percentil(valores, 0.25), 4), "mediana": _r(_percentil(valores, 0.5), 4),
            "p75": _r(_percentil(valores, 0.75), 4), "muestra_suficiente": len(valores) >= minimo}


def _tabla_multiplos(ev, patrimonio, ventas, ebitda, ebit, utilidad, libros, traducidos, ancla_base, anio, cfg_v):
    """Lo que pagaríamos en piso, medio y techo del corredor expresado en cada múltiplo, frente a los múltiplos
    de los comparables en su base original (sin traducir a la base del ancla). Todo en moneda de valoración del
    año base; los múltiplos no tienen unidad. Utilidad o patrimonio contable no positivos: no significativo."""
    minimo = cfg_v["minimo_muestra"]
    originales = {}
    for f in traducidos:
        base = _base(f.get("base_origen"))
        if f.get("incluido") and base and f.get("multiplo_original") and f["multiplo_original"] > 0:
            originales.setdefault(base, {}).setdefault(f["muestra"], []).append(f["multiplo_original"])

    def fila(nombre, clave, numerador, denominador, base=None):
        valido = denominador is not None and denominador > 0
        comparables = None
        if base:
            comparables = {m: _estadisticos_base(originales.get(base, {}).get(m, []), minimo)
                           for m in ("bolsa", "transacciones")}
        return {"multiplo": nombre, "clave": clave, "base": base, "es_ancla": base is not None and base == ancla_base,
                "denominador": _r(denominador), "no_significativo": not valido,
                "target": {e: (_r(numerador[e] / denominador, 4) if valido and numerador[e] > 0 else None)
                           for e in ESCENARIOS if e in numerador},
                "comparables": comparables}

    filas = [fila("EV / ventas", "ev_sobre_ventas", ev, ventas, "ventas"),
             fila("EV / EBITDA", "ev_sobre_ebitda", ev, ebitda, "ebitda"),
             fila("EV / EBIT", "ev_sobre_ebit", ev, ebit, "ebit"),
             fila("Patrimonio / utilidad neta", "patrimonio_sobre_utilidad_neta", patrimonio, utilidad),
             fila("Patrimonio / patrimonio contable", "patrimonio_sobre_libros", patrimonio, libros)]
    return {"anio": anio, "minimo_muestra": minimo, "filas": filas,
            "nota": "Target: valor de empresa o patrimonio de cada escenario del corredor sobre la cifra del año base. "
                    "Comparables: su múltiplo original en esa base, sin traducir; los de patrimonio no tienen comparables. "
                    "Una muestra con menos de minimo_muestra comparables es indicativa."}


def _corredor(sel, por_id, muestras, estadisticos, reg):
    comp = _dict(sel.get("comparables"))
    declarada = normalizar(_dict(comp.get("techo_y_piso")).get("muestra_de_referencia"))
    referencia = "transacciones" if declarada.startswith("trans") else "bolsa" if declarada.startswith("bolsa") else None
    if referencia is None:
        referencia = max(muestras, key=lambda k: len(muestras[k]))
        reg.pendiente("MUESTRA_DE_REFERENCIA", "comparables.techo_y_piso",
                      "Declara cuál muestra es la de referencia: bolsa o transacciones",
                      f"muestra_de_referencia={_dict(comp.get('techo_y_piso')).get('muestra_de_referencia')!r}",
                      "Escribe bolsa o transacciones")
    if not muestras[referencia]:
        otra = "bolsa" if referencia == "transacciones" else "transacciones"
        if not muestras[otra]:
            return None
        reg.advertencias.append(f"La muestra de referencia ({referencia}) quedó vacía: el corredor sale de {otra}")
        referencia = otra
    valores = muestras[referencia]
    medio_cfg = _dict(_dict(sel.get("corredor")).get("medio"))
    metodo, medio, detalle = normalizar(medio_cfg.get("metodo")), None, ""
    if metodo.startswith("percentil"):
        p = _frac(medio_cfg.get("percentil"))
        if p is None or not 0 <= p <= 1:
            detalle = f"percentil={medio_cfg.get('percentil')!r}"
        else:
            medio, detalle = _percentil(valores, p), f"percentil {p} de {referencia}"
    elif metodo.startswith("subgrupo"):
        ids = [str(i) for i in _lista(medio_cfg.get("subgrupo_ids"))]
        del_subgrupo = [por_id[i] for i in ids if i in por_id]
        if not ids or len(del_subgrupo) != len(ids):
            detalle = f"subgrupo_ids={ids}: {[i for i in ids if i not in por_id]} no están entre los incluidos con múltiplo"
        else:
            medio, detalle = _percentil(del_subgrupo, 0.5), f"mediana del subgrupo {ids}"
    else:
        detalle = f"metodo={medio_cfg.get('metodo')!r}"
    if medio is None:
        reg.pendiente("MEDIO_NO_COMPUTABLE", "corredor.medio",
                      "El punto medio llega como percentil (0 a 1) o como subgrupo de ids incluidos, nunca en palabras",
                      detalle, "Entrega metodo percentil con su percentil, o metodo subgrupo con ids de comparables incluidos")
        medio, detalle = _percentil(valores, 0.5), f"mediana de {referencia} (respaldo: el medio del agente no es computable)"
    piso, techo = _percentil(valores, 0.25), _percentil(valores, 0.75)
    if not piso <= medio <= techo:
        reg.advertencias.append(f"El punto medio ({_r(medio, 2)}) queda fuera del rango p25-p75 "
                                f"({_r(piso, 2)} a {_r(techo, 2)}) de la muestra de referencia")
    return {"muestra_de_referencia": referencia, "indicativo": not estadisticos[referencia]["muestra_suficiente"],
            "piso": _r(piso, 4), "medio": _r(medio, 4), "techo": _r(techo, 4), "como_se_ubico_el_medio": detalle}


def _puente(sel, cifras, cfg, ancla_expr, anio_base, moneda, reg):
    p = _dict(sel.get("puente_a_patrimonio"))
    lineas, no_determinables, total = [], [], 0.0
    for l in _lista(p.get("lineas")):
        if not isinstance(l, dict):
            continue
        concepto = str(l.get("concepto_emis") or "").strip().strip("{}")
        signo = -1.0 if str(l.get("signo") or "").strip().startswith("-") else 1.0
        anio = int(_num(l.get("anio")) or anio_base)
        fila = {"concepto_emis": concepto, "etiqueta": l.get("etiqueta"), "anio": anio,
                "signo": "-" if signo < 0 else "+", "valor": None, "efecto_en_patrimonio": None, "determinable": False}
        lineas.append(fila)
        if l.get("determinable") is False:
            no_determinables.append({"concepto_emis": concepto, "etiqueta": l.get("etiqueta"),
                                     "que_documento_falta": l.get("que_documento_falta")})
            continue
        usd = (cifras.series.get(concepto) or {}).get(anio)
        if concepto not in cifras.series:
            reg.pendiente("LINEA_DEL_PUENTE", concepto or "?",
                          "Cada línea del puente lleva un concepto del catálogo EMIS que esté en conceptos_disponibles",
                          f"{{{concepto}}} no existe en las cifras",
                          "Usa un id de conceptos_disponibles o marca la línea como no determinable")
            continue
        if usd is None:
            no_determinables.append({"concepto_emis": concepto, "etiqueta": l.get("etiqueta"),
                                     "que_documento_falta": f"EMIS no trae {concepto} en {anio}"})
            continue
        valor = moneda.local(abs(usd), anio, cifras.secciones.get(concepto) or "balance")
        if usd < 0:
            reg.advertencias.append(f"Puente: {{{concepto}}} viene negativo en EMIS ({anio}); se toma su magnitud y "
                                    "manda el signo declarado")
        fila.update(valor=_r(valor), efecto_en_patrimonio=_r(signo * valor), determinable=True)
        total += signo * valor
    kt = _dict(p.get("ajuste_capital_trabajo"))
    ajuste = None
    if kt.get("aplica") is True:
        try:
            usd = _valor(kt.get("formula_calculo"), cifras, cfg, ancla_expr, anio_base, kt.get("parametros"))
            ajuste = moneda.local(usd, anio_base, "balance")
            total += ajuste
        except ErrorFormula as e:
            reg.pendiente("FORMULA_AJUSTE_KT", "puente_a_patrimonio.ajuste_capital_trabajo",
                          "El ajuste de capital de trabajo lleva su fórmula construida desde las cuentas",
                          str(e), "Corrige la fórmula ({concepto}, [parametro], + - * /) o pon aplica en false")
    return {"lineas": lineas, "ajuste_capital_trabajo": _r(ajuste),
            "hallazgo_del_ajuste": kt.get("hallazgo_que_lo_mapea") if ajuste is not None else None,
            "suma": _r(total), "no_determinables": no_determinables,
            "revisadas_y_excluidas": _lista(p.get("revisadas_y_excluidas"))}


def _razones(sel, cifras, cfg, cfg_v, ancla_expr, anio_base, reg):
    """Razones históricas sobre ventas: promedio simple de los años que eligió el agente (sin los excluidos)."""
    declaradas = {}
    for raz in _lista(_dict(sel.get("parametros_retorno")).get("razones_historicas")):
        if isinstance(raz, dict):
            k = normalizar(raz.get("razon"))
            nombre = next((v for c, v in RAZONES.items() if c in k), None)
            if nombre:
                declaradas[nombre] = raz
    salida = {}
    for nombre in ("capex_sobre_ventas", "capital_trabajo_sobre_ventas", "depreciacion_sobre_ventas"):
        raz = declaradas.get(nombre) or {}
        formula, origen = raz.get("formula_calculo"), "agente"
        excluidos = {int(n) for n in (_num(_dict(e).get("anio") if isinstance(e, dict) else e)
                                      for e in _lista(raz.get("anios_excluidos"))) if n}
        anios = [int(n) for n in (_num(a) for a in _lista(raz.get("anios_usados"))) if n]
        anios = [a for a in anios if a in cifras.anios and a not in excluidos and a <= anio_base]
        if not anios:
            anios = [a for a in cifras.anios if a <= anio_base and a not in excluidos][-3:]
            if raz:
                reg.advertencias.append(f"{nombre}: anios_usados no trae años válidos; se usan {anios}")
        def serie_de(f):
            valores, primer_error = {}, None
            for a in anios:
                try:
                    valores[a] = _valor(f, cifras, cfg, ancla_expr, a, raz.get("parametros"))
                except ErrorFormula as e:
                    primer_error = primer_error or f"{a}: {e}"
            return valores, primer_error

        por_anio, error = serie_de(formula) if str(formula or "").strip() else ({}, "no llegó la fórmula")
        if not por_anio:
            reg.pendiente("FORMULA_RAZON", f"parametros_retorno.razones_historicas.{nombre}",
                          "Cada razón histórica lleva una fórmula explícita desde las cuentas, sobre ventas",
                          error, "Corrige la fórmula con ids de conceptos_disponibles ({concepto}, + - * /)")
            formula, origen = cfg_v["formulas_respaldo"][nombre], "respaldo_config"
            por_anio, _ = serie_de(formula)
        valor = sum(por_anio.values()) / len(por_anio) if por_anio else None
        if valor is not None and valor < 0 and nombre != "capital_trabajo_sobre_ventas":
            reg.advertencias.append(f"{nombre} salió negativa ({_r(valor, 4)}): se toma su magnitud (la salida de caja "
                                    "es positiva en el flujo)")
            valor, por_anio = abs(valor), {a: abs(v) for a, v in por_anio.items()}
        salida[nombre] = {"valor": _r(valor, 6), "formula_usada": formula if por_anio else None, "origen_formula": origen,
                          "anios_usados": sorted(por_anio), "anios_excluidos": sorted(excluidos),
                          "por_anio": [{"anio": a, "valor": _r(v, 6)} for a, v in sorted(por_anio.items())]}
    return salida


def _sendas(tesis, ancla_usd, ventas_usd, ancla_base, n, reg):
    """Índices de la tesis relativos a su año base: ancla, ventas y EBITDA sobre ancla, por senda y caso."""
    salida = {}
    for s in _lista(tesis.get("sendas")):
        if not isinstance(s, dict):
            continue
        k = normalizar(s.get("senda"))
        nombre = "senda_A" if k.startswith("a") else "senda_B" if k.startswith("b") else None
        if nombre is None:
            continue
        tray, ventas, ebitda = _dict(s.get("trayectoria")), _dict(s.get("ventas_por_anio")), _dict(s.get("ebitda_por_anio"))
        casos = {}
        for caso in CASOS:
            puntos = _lista(tray.get(caso))
            if len(puntos) < n:
                continue
            v = {p.get("anio"): _num(p.get("valor")) for p in _lista(ventas.get(caso)) if isinstance(p, dict)}
            e = {p.get("anio"): _num(p.get("valor")) for p in _lista(ebitda.get(caso)) if isinstance(p, dict)}
            filas = []
            for p in puntos[:n]:
                a, anio = _num(p.get("valor")), p.get("anio")
                filas.append({
                    "anio": anio, "indice_ancla": a / ancla_usd if a is not None else None,
                    "indice_ventas": v[anio] / ventas_usd if v.get(anio) is not None and ventas_usd else None,
                    "ebitda_sobre_ancla": 1.0 if ancla_base == "ebitda" else
                    (e[anio] / a if e.get(anio) is not None and a else None)})
            casos[caso] = filas
        if casos:
            salida[nombre] = casos
    for falta in [x for x in ("senda_A", "senda_B") if x not in salida]:
        reg.advertencias.append(f"La tesis no trae la {falta.replace('_', ' ')} con su trayectoria")
    return salida


def _flujo(filas, a0, v0, razones, tasa_imp, inflacion, multiplos):
    """Flujo de caja libre del horizonte y retorno de un caso. Libre de caja y deuda; salida al múltiplo de entrada."""
    capex_r, kt_r, dep_r = (razones[k]["valor"] for k in
                            ("capex_sobre_ventas", "capital_trabajo_sobre_ventas", "depreciacion_sobre_ventas"))
    caja, v_previa, detalle = 0.0, v0, []
    for k, f in enumerate(filas, start=1):
        if None in (f["indice_ancla"], f["indice_ventas"], f["ebitda_sobre_ancla"]):
            return None
        nominal = (1 + inflacion) ** k
        ancla, ventas = a0 * f["indice_ancla"] * nominal, v0 * f["indice_ventas"] * nominal
        ebitda = ancla * f["ebitda_sobre_ancla"]
        depreciacion = dep_r * ventas
        impuesto = max(0.0, ebitda - depreciacion) * tasa_imp
        capex, delta_kt = capex_r * ventas, (ventas - v_previa) * kt_r
        libre = ebitda - impuesto - capex - delta_kt
        caja += libre
        v_previa = ventas
        detalle.append({"anio": f["anio"], "ancla": _r(ancla), "ventas": _r(ventas), "ebitda": _r(ebitda),
                        "depreciacion": _r(depreciacion), "impuesto_sobre_ebit": _r(impuesto), "capex": _r(capex),
                        "variacion_capital_trabajo": _r(delta_kt), "flujo_libre": _r(libre), "caja_acumulada": _r(caja)})
    n = len(detalle)
    ancla_n = a0 * filas[-1]["indice_ancla"] * (1 + inflacion) ** n
    por_entrada = {}
    for escenario, m in multiplos.items():
        if not m or a0 <= 0:
            continue
        entrada, salida = m * a0, m * ancla_n + caja
        moic = salida / entrada
        por_entrada[escenario] = {"multiplo": _r(m, 4), "valor_de_entrada": _r(entrada), "valor_de_salida": _r(salida),
                                  "moic": _r(moic, 4), "tir": _r(moic ** (1 / n) - 1, 6) if moic > 0 else None}
    return {"flujos": detalle, "ancla_salida": _r(ancla_n), "caja_acumulada": _r(caja),
            "crecimiento_anual_ancla": _r((ancla_n / a0) ** (1 / n) - 1, 6) if a0 > 0 and ancla_n > 0 else None,
            "por_entrada": por_entrada, "_caja": caja, "_ancla_n": ancla_n}


def despejar_multiplo_maximo(a0, a_n, caja, retorno_minimo, n):
    """M = C / (A0 × K − A_N), con K = (1 + retorno mínimo)^N, clasificado por signos antes de devolver un número."""
    d = a0 * (1 + retorno_minimo) ** n - a_n
    if d > 0:
        estado = "finito" if caja > 0 else "inviable"
    elif d == 0:
        estado = "inviable" if caja < 0 else "sin_techo_finito"
    else:
        estado = "sin_techo_finito" if caja >= 0 else "piso_por_quema_caja"
    valor = caja / d if estado in ("finito", "piso_por_quema_caja") else None
    return {"estado": estado, "valor": _r(valor, 4), "es_piso": estado == "piso_por_quema_caja",
            "denominador_D": _r(d), "caja_acumulada_C": _r(caja)}


def _divergencia(sel, reg):
    d = _dict(sel.get("divergencia_historica"))
    if d.get("aplica") is not True:
        return {"aplica": False, "por_que_no_aplica": d.get("por_que_no_aplica") or ""}
    ids = {str(i) for i in _lista(d.get("ids"))}
    series = {}
    for c in _lista(_dict(sel.get("comparables")).get("bolsa")):
        if isinstance(c, dict) and str(c.get("id")) in ids:
            s = {int(_num(p.get("anio"))): _multiplo(p.get("multiplo")) for p in _lista(c.get("serie_multiplos"))
                 if isinstance(p, dict) and _num(p.get("anio")) and _multiplo(p.get("multiplo"))}
            if len(s) >= 3:
                series[str(c.get("id"))] = s
    if not series:
        reg.advertencias.append("Divergencia histórica: ningún comparable de bolsa elegido trae serie de 3 años o más")
        return {"aplica": False, "por_que_no_aplica": "Ningún comparable de bolsa elegido trae serie de múltiplos de 3 años o más"}
    anios = sorted({a for s in series.values() for a in s})
    mediana = {a: _percentil([s[a] for s in series.values() if a in s], 0.5) for a in anios}
    salida = []
    for cid, s in series.items():
        por_anio = [{"anio": a, "multiplo": _r(s[a], 4), "mediana": _r(mediana[a], 4),
                     "divergencia": _r(s[a] / mediana[a] - 1, 4)} for a in sorted(s) if mediana[a]]
        signos = [1 if p["divergencia"] > 0 else -1 if p["divergencia"] < 0 else 0 for p in por_anio]
        if signos and all(x == signos[0] for x in signos) and signos[0] != 0:
            estabilidad = "persistente"
        elif len(signos) >= 2 and len(set(signos[:-1])) == 1 and signos[-1] != signos[0]:
            estabilidad = "reciente"
        else:
            estabilidad = "erratica"
        salida.append({"id": cid, "por_anio": por_anio, "estabilidad": estabilidad,
                       "divergencia_promedio": _r(sum(p["divergencia"] for p in por_anio) / len(por_anio), 4)})
    return {"aplica": True, "series": salida,
            "nota": "Con una sola serie la mediana es la propia serie y la divergencia es cero" if len(series) == 1 else ""}


# ---------------------------------------------------------------------------
# calcular_valoracion
# ---------------------------------------------------------------------------
def calcular_valoracion(payload, cfg):
    cfg_v = config_valoracion()
    sel = _dict(payload.get("seleccion"))
    if not sel:
        raise ValueError("seleccion debe ser la salida JSON del paso A de valoración")
    tesis = _dict(payload.get("tesis"))
    base_t = _dict(_dict(payload.get("base_tesis")).get("base"))
    if not base_t:
        raise ValueError("base_tesis debe ser la salida de preparar_tesis")
    cifras = Cifras(payload.get("cifras"))
    intento = int(_num(payload.get("intento")) or 1)
    max_intentos = int(_num(payload.get("max_intentos")) or cfg_v["max_intentos"])
    reg = _Registro()
    moneda = _Moneda(cifras, como_objeto(payload.get("cifras")), reg)

    # 1. Ancla: la del plan (la misma de la tesis), en el año base de la tesis. El agente no la cambia.
    metrica, ancla_expr = cfg.ancla_desde_texto(payload.get("metrica_ancla_plan"))
    if not metrica:
        metrica, ancla_expr = cfg.ancla_desde_texto(base_t.get("metrica_ancla"))
    if not metrica:
        raise ValueError("No se reconoce la métrica ancla del plan ni la de base_tesis")
    ancla_base = {"EBITDA": "ebitda", "EBIT": "ebit"}.get(metrica, "otra")
    anio_base = int(base_t["anio_base"])
    ancla_sel = _dict(sel.get("ancla"))
    declarada, _ = cfg.ancla_desde_texto(ancla_sel.get("metrica") or ancla_sel.get("concepto_emis"))
    if declarada and declarada != metrica:
        reg.pendiente("CAMBIO_DE_METRICA", "ancla.metrica", "No cambies de métrica por tu cuenta: es una decisión del plan maestro",
                      f"El paso A declara {declarada} y el plan fijó {metrica}", f"Usa {metrica} como métrica ancla")
    if _num(ancla_sel.get("anio")) and int(_num(ancla_sel.get("anio"))) != anio_base:
        reg.advertencias.append(f"El paso A declara el ancla de {int(_num(ancla_sel.get('anio')))}; la tesis y esta "
                                f"valoración usan {anio_base}, el último año con {metrica} y ventas")
    ancla_usd = _valor_o_none("{ANCLA}", cifras, cfg, ancla_expr, anio_base)
    ventas_usd = _valor_o_none("{REV}", cifras, cfg, ancla_expr, anio_base)
    if ancla_usd is None or ventas_usd is None:
        raise ValueError(f"Las cifras no traen {metrica} o ventas en {anio_base}")
    a0, v0 = moneda.local(ancla_usd, anio_base, "resultados"), moneda.local(ventas_usd, anio_base, "resultados")
    ebitda_usd = _valor_o_none("{EBITDA}", cifras, cfg, ancla_expr, anio_base)
    ebit_usd = _valor_o_none("{operating_profit}", cifras, cfg, ancla_expr, anio_base)
    ancla_no_positiva = a0 <= 0

    # 2. Marco: tasas de EMIS (las de la Function mandan) y tasa única de conversión final.
    marco = _dict(sel.get("marco"))
    for t in _lista(marco.get("tasas_emis_por_anio")):
        if not isinstance(t, dict) or not _num(t.get("anio")):
            continue
        a = int(_num(t.get("anio")))
        for campo, seccion in (("promedio_resultados_y_flujo", "resultados"), ("cierre_balance", "balance")):
            dicha, real = _num(t.get(campo)), (cifras.tasas.get(a) or {}).get(seccion)
            if dicha and real and abs(dicha / real - 1) > 0.005:
                reg.advertencias.append(f"Tasa de {a} ({seccion}): el paso A declara {dicha} y EMIS trae {real}; se usa la de EMIS")
    tasa_final = _num(_dict(marco.get("tasa_conversion_final")).get("valor"))
    origen_tasa_final = "paso A"
    if moneda.en_usd:
        tasa_final, origen_tasa_final = 1.0, "la valoración ya está en USD"
    elif not tasa_final or tasa_final <= 0:
        tasa_final = moneda.tasa(anio_base, "balance")
        origen_tasa_final = f"tasa de cierre de EMIS de {anio_base} (el paso A no declaró una)"
        reg.advertencias.append("El paso A no declaró tasa_conversion_final: se usa la tasa de cierre del año base")

    def ambas(v):
        return {"moneda_valoracion": _r(v), "usd": _r(v / tasa_final) if v is not None and tasa_final else None}

    # 3. Comparables, estadísticos y corredor
    estructura = {"ventas": ventas_usd, "ebitda": ebitda_usd, "ebit": ebit_usd, "ancla": ancla_usd}
    traducidos, por_id, muestras, estadisticos = _comparables(sel, ancla_base, estructura, cfg_v, reg)
    corredor = None if ancla_no_positiva else _corredor(sel, por_id, muestras, estadisticos, reg)
    multiplos = {e: corredor[e] for e in ESCENARIOS} if corredor else {}

    # 4. Puente a patrimonio, valor de empresa y patrimonio por escenario
    puente = _puente(sel, cifras, cfg, ancla_expr, anio_base, moneda, reg)
    ev = {e: multiplos[e] * a0 for e in multiplos}
    patrimonio = {e: ev[e] + puente["suma"] for e in ev}

    # 5. Parámetros de retorno
    pr = _dict(sel.get("parametros_retorno"))
    n = int(_num(base_t.get("horizonte_anios")) or cfg_v["horizonte_defecto"])
    if _num(pr.get("horizonte_anios")) and int(_num(pr.get("horizonte_anios"))) != n:
        reg.advertencias.append(f"El paso A declara un horizonte de {int(_num(pr.get('horizonte_anios')))} años; las "
                                f"sendas de la tesis son a {n} y mandan")
    rm = _dict(pr.get("retorno_minimo"))
    rm_valor, rm_moneda = _frac(rm.get("valor")), str(rm.get("moneda") or "").strip()
    if rm_valor is None or not rm_moneda:
        rm_valor, rm_moneda = cfg_v["retorno_minimo_defecto"]["valor"], cfg_v["retorno_minimo_defecto"]["moneda"]
        reg.advertencias.append(f"El paso A no declaró retorno_minimo con su moneda: se usa {rm_valor} en {rm_moneda}")
    inflacion_lp = _dict(_dict(_dict(payload.get("investigacion")).get("mercado_para_valoracion")).get("inflacion_lp"))
    inf_usa, inf_pais = _frac(inflacion_lp.get("usa")), _frac(inflacion_lp.get("pais"))
    inflacion, retorno_local, nota_retorno = 0.0, rm_valor, "sin conversión: ya está en la moneda de valoración"
    if not moneda.en_usd:
        if inf_usa is not None and inf_pais is not None:
            if normalizar(rm_moneda).startswith("usd"):
                retorno_local = (1 + rm_valor) * (1 + inf_pais) / (1 + inf_usa) - 1
                nota_retorno = "(1 + retorno en USD) × (1 + inflación del país) / (1 + inflación de EE. UU.) − 1"
            if cfg_v["tratamiento_sendas"]["valor"] == "nominal_moneda_valoracion":
                inflacion = inf_pais
        else:
            nota_retorno = "sin convertir: la investigación no trae inflacion_lp de los dos países"
            reg.advertencias.append("Falta mercado_para_valoracion.inflacion_lp: el retorno mínimo no se llevó a la moneda "
                                    "de valoración y las sendas quedan en términos reales")
    pais = normalizar(payload.get("pais") or _dict(sel.get("empresa")).get("pais"))
    tasas_pais = cfg_v["tasa_impositiva_estatutaria"]["paises"]
    impuesto_cfg = next((v for k, v in tasas_pais.items() if normalizar(k) == pais), None)
    razones = _razones(sel, cifras, cfg, cfg_v, ancla_expr, anio_base, reg)

    # 6. Guardas del flujo
    base_tesis_usd = _num(base_t.get("valor_ancla"))
    moneda_inconsistente = None
    if base_tesis_usd is None or abs(base_tesis_usd - ancla_usd) > cfg_v["tolerancia_moneda_tesis"] * abs(ancla_usd or 1):
        moneda_inconsistente = {"ancla_base_de_la_tesis_usd": base_tesis_usd, "ancla_de_las_cifras_usd": _r(ancla_usd),
                                "tolerancia": cfg_v["tolerancia_moneda_tesis"]}
    sendas = _sendas(tesis, ancla_usd, ventas_usd, ancla_base, n, reg) if not ancla_no_positiva else {}
    motivos_flujo = []
    if impuesto_cfg is None:
        motivos_flujo.append(f"config/valoracion.json no trae la tasa impositiva estatutaria de '{payload.get('pais')}'")
    motivos_flujo += [f"la razón {k} no se pudo calcular" for k, v in razones.items() if v["valor"] is None]
    if "senda_B" not in sendas or "medio" not in sendas.get("senda_B", {}):
        motivos_flujo.append("la tesis no trae la senda B en su caso medio")

    # 7. Retorno por senda y caso, y despeje del múltiplo máximo sobre la senda B media
    retorno, despeje = {}, {"estado": "no_aplica", "valor": None}
    if not ancla_no_positiva and not moneda_inconsistente and not motivos_flujo:
        for nombre, casos in sendas.items():
            retorno[nombre] = {}
            for caso, filas in casos.items():
                f = _flujo(filas, a0, v0, razones, impuesto_cfg["valor"], inflacion, multiplos)
                if f is None:
                    motivos_flujo.append(f"{nombre} {caso}: la tesis no trae ventas o EBITDA por año")
                    continue
                retorno[nombre][caso] = f
        b_medio = retorno.get("senda_B", {}).get("medio")
        if b_medio:
            despeje = despejar_multiplo_maximo(a0, b_medio["_ancla_n"], b_medio["_caja"], retorno_local, n)
            despeje["sobre"] = "senda B, caso medio"
            if despeje["valor"] is not None:
                despeje["valor_de_empresa"] = ambas(despeje["valor"] * a0)
        else:
            retorno = {}
    for casos in retorno.values():
        for f in casos.values():
            f.pop("_caja", None), f.pop("_ancla_n", None)
    flujo_no_determinable = bool(motivos_flujo) and not ancla_no_positiva and not moneda_inconsistente

    # 8. Football field: bolsa, transacciones y el techo que fija la tesis
    barras = []
    if not ancla_no_positiva:
        for muestra in ("bolsa", "transacciones"):
            e = estadisticos[muestra]
            if e["vacia"]:
                continue
            barras.append({"barra": muestra, "multiplo_min": e["p25"], "multiplo_max": e["p75"],
                           "ev_min": ambas(e["p25"] * a0), "ev_max": ambas(e["p75"] * a0),
                           "indicativa": not e["muestra_suficiente"], "n": e["n"]})
        if despeje.get("valor") is not None:
            barras.append({"barra": "techo_de_la_tesis", "multiplo_max": despeje["valor"], "multiplo_min": None,
                           "ev_max": despeje["valor_de_empresa"], "ev_min": None, "estado": despeje["estado"],
                           "es_piso": despeje["es_piso"], "indicativa": False})

    # 9. Múltiplos implícitos del punto medio, sensibilidad y partidas sensibles
    implicitos, sensibilidad, partidas, tabla_multiplos = None, None, [], None
    if "medio" in ev:
        ev_m, pat_m = ev["medio"], patrimonio["medio"]

        def loc(formula, seccion="resultados"):
            return moneda.local(_valor_o_none(formula, cifras, cfg, ancla_expr, anio_base), anio_base, seccion)

        def sobre(num, den):
            return _r(num / den, 4) if num is not None and den and den > 0 else None

        ebitda_l, ebit_l = loc("{EBITDA}"), loc("{operating_profit}")
        capex_l = loc("(0 - {purchase_of_ppe})", "flujo")
        implicitos = {
            "anio": anio_base, "ev_sobre_ventas": sobre(ev_m, v0), "ev_sobre_ebitda": sobre(ev_m, ebitda_l),
            "ev_sobre_ebit": sobre(ev_m, ebit_l),
            "ev_sobre_ebitda_menos_capex": sobre(ev_m, ebitda_l - capex_l) if None not in (ebitda_l, capex_l) else None,
            "capex_sobre_ebitda": sobre(capex_l, ebitda_l),
            "patrimonio_negativo": pat_m <= 0,
            "patrimonio_sobre_utilidad_neta": sobre(pat_m, loc("{net_profit}")) if pat_m > 0 else None,
            "patrimonio_sobre_patrimonio_contable": sobre(pat_m, loc("{total_equity}", "balance")) if pat_m > 0 else None,
            "nota": "Ventas, EBITDA y EBIT se dividen sobre el valor de empresa; utilidad neta y patrimonio contable, "
                    "sobre el patrimonio"}
        tabla_multiplos = _tabla_multiplos(ev, patrimonio, v0, ebitda_l, ebit_l, loc("{net_profit}"),
                                           loc("{total_equity}", "balance"), traducidos, ancla_base, anio_base, cfg_v)
        s_cfg = {k: _num(_dict(sel.get("sensibilidad")).get(k)) for k in cfg_v["sensibilidad_defecto"]}
        if any(not v or v <= 0 for v in s_cfg.values()):
            reg.pendiente("SENSIBILIDAD_NO_COMPUTABLE", "sensibilidad",
                          "La sensibilidad llega en pasos relativos: paso y número de pasos por lado, todos positivos",
                          str(_dict(sel.get("sensibilidad"))), "Entrega los cuatro campos como números positivos")
            s_cfg = dict(cfg_v["sensibilidad_defecto"])
        pm, pa = int(min(s_cfg["pasos_multiplo_por_lado"], 4)), int(min(s_cfg["pasos_ancla_por_lado"], 4))
        celdas = []
        for i in range(-pm, pm + 1):
            m = multiplos["medio"] + i * s_cfg["paso_multiplo"]
            if m <= 0:
                continue
            for j in range(-pa, pa + 1):
                ancla_j = a0 * (1 + j * _frac(s_cfg["paso_ancla_pct"]))
                celdas.append({"multiplo": _r(m, 4), "variacion_ancla": _r(j * _frac(s_cfg["paso_ancla_pct"]), 4),
                               "ancla": _r(ancla_j), "valor_de_empresa": _r(m * ancla_j),
                               "patrimonio": _r(m * ancla_j + puente["suma"]), "es_base": i == 0 and j == 0})
        usar_patrimonio = pat_m > 0 and pat_m > cfg_v["umbral_patrimonio_sobre_ev"] * ev_m
        sensibilidad = {
            "centro": {"multiplo": multiplos["medio"], "ancla": _r(a0)}, "celdas": celdas,
            "impactos": {
                "ev_por_unidad_de_ancla": multiplos["medio"],
                "ev_por_paso_de_multiplo": _r(s_cfg["paso_multiplo"] * a0),
                "ev_por_paso_de_ancla": _r(multiplos["medio"] * a0 * _frac(s_cfg["paso_ancla_pct"])),
                "lineas_del_puente": [{"concepto_emis": l["concepto_emis"], "efecto_en_patrimonio": l["efecto_en_patrimonio"],
                                       "pct_patrimonio_medio": _r(l["efecto_en_patrimonio"] / pat_m, 4) if usar_patrimonio else None}
                                      for l in puente["lineas"] if l["determinable"]]}}
        for p in _lista(sel.get("partidas_sensibles")):
            if not isinstance(p, dict):
                continue
            concepto = str(p.get("concepto_emis") or "").strip().strip("{}")
            anio = int(_num(p.get("anio")) or anio_base)
            usd = (cifras.series.get(concepto) or {}).get(anio)
            al_ancla = normalizar(p.get("afecta")).startswith("ancla")
            valor = moneda.local(usd, anio, cifras.secciones.get(concepto) or ("resultados" if al_ancla else "balance"))
            impacto = None if valor is None else abs(valor) * (multiplos["medio"] if al_ancla else 1.0)
            partidas.append({
                "concepto_emis": concepto, "etiqueta": p.get("etiqueta"), "anio": anio, "afecta": "ancla" if al_ancla else "puente",
                "direccion_riesgo": p.get("direccion_riesgo"), "valor_partida": _r(valor),
                "impacto_ev": ambas(impacto) if impacto is not None else None,
                "impacto_pct_ev_medio": _r(impacto / ev_m, 4) if impacto is not None else None,
                "impacto_pct_patrimonio_medio": _r(impacto / pat_m, 4) if impacto is not None and usar_patrimonio else None,
                "cuantificada": impacto is not None})
            if impacto is None:
                reg.advertencias.append(f"Partida sensible {{{concepto}}}: EMIS no la trae en {anio}; queda sin cuantificar")

    # 10. Cierre
    reintentar = bool(reg.pendientes) and intento < max_intentos
    motivo = ""
    if reintentar:
        motivo = (f"Se repite el paso A (intento {intento + 1} de {max_intentos}) porque la Function no pudo computar "
                  f"{len(reg.pendientes)} elemento(s): " +
                  " | ".join(f"[{p['codigo']}] {p['elemento']}: {p['detalle']}. Corregir: {p['que_corregir']}"
                             for p in reg.pendientes))
    insuficientes = [m for m, e in estadisticos.items() if not e["muestra_suficiente"]]
    retorno_resumen = {s: {c: {"ancla_salida": f["ancla_salida"], "caja_acumulada": f["caja_acumulada"],
                                **{k: (f["por_entrada"].get("medio") or {}).get(k)
                                   for k in ("valor_de_salida", "moic", "tir")}}
                           for c, f in casos.items()} for s, casos in retorno.items()}
    return {
        "version_valoracion": VERSION_VALORACION,
        "evaluacion": {"intento": intento, "max_intentos": max_intentos,
                       "estado": "con_pendientes" if reintentar else "calculada",
                       "motivo_reintento": motivo, "pendientes": reg.pendientes, "advertencias": reg.advertencias},
        "estados_de_guarda": {
            "ancla_no_positiva": ancla_no_positiva,
            "moneda_tesis_inconsistente": bool(moneda_inconsistente), "detalle_moneda_tesis": moneda_inconsistente,
            "flujo_no_determinable": flujo_no_determinable, "motivos_flujo": motivos_flujo,
            "sin_muestra": corredor is None and not ancla_no_positiva, "muestras_insuficientes": insuficientes},
        "marco": {"moneda_valoracion": moneda.nombre, "unidades": "miles", "anio_base": anio_base,
                  "tasas_emis_por_anio": moneda.por_anio(),
                  "tasa_conversion_final": {"valor": tasa_final, "origen": origen_tasa_final},
                  "tratamiento_sendas": cfg_v["tratamiento_sendas"]["valor"] if inflacion else "como_llegan",
                  "inflacion_largo_plazo": {"pais": inf_pais, "usa": inf_usa}},
        "ancla": {"metrica": metrica, "concepto_emis": ancla_expr, "anio": anio_base, "valor_usd": _r(ancla_usd),
                  "valor": ambas(a0), "ventas": ambas(v0), "margen": _r(a0 / v0, 6) if v0 else None,
                  "es_positiva": not ancla_no_positiva},
        "comparables": {"multiplos_traducidos": traducidos, "estadisticos": estadisticos},
        "corredor": corredor,
        "valor_de_empresa": {e: ambas(v) for e, v in ev.items()},
        "puente_a_patrimonio": puente,
        "patrimonio": {e: ambas(v) for e, v in patrimonio.items()},
        "parametros_retorno": {
            "horizonte_anios": n, "estructura": "libre_de_caja_y_deuda", "multiplo_de_salida": "igual al de entrada",
            "retorno_minimo": {"valor": rm_valor, "moneda": rm_moneda},
            "retorno_minimo_en_moneda_valoracion": {"valor": _r(retorno_local, 6), "como": nota_retorno},
            "tasa_impositiva_estatutaria": impuesto_cfg, "razones_historicas": razones},
        "retorno": retorno,
        "retorno_resumen_entrada_media": retorno_resumen,
        "multiplo_maximo_de_entrada": despeje,
        "football_field": barras,
        "multiplos_implicitos": implicitos,
        "tabla_multiplos": tabla_multiplos,
        "sensibilidad": sensibilidad,
        "partidas_sensibles": partidas,
        "divergencia_historica": _divergencia(sel, reg) if not ancla_no_positiva else {"aplica": False},
    }
