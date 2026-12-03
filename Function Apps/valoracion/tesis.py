"""Tesis y palancas de AGENT-000002 · Fase 2 (rutas preparar_tesis y evaluar_tesis).

El agente de tesis decide y escribe fórmulas; esta Function calcula. Nada de lo que sale de aquí lo produce un LLM.

preparar_tesis (antes del agente)
    La base de la tesis en la métrica ancla del plan, la serie de esa ancla, el crecimiento de continuidad y una
    tabla de referentes por KPI (valor de hoy, mejor año propio, cortes). Convierte las unidades a la convención
    del prompt de tesis: porcentajes como fracción (0.2005 = 20,05 %), múltiplos sin "x", días en días, montos en
    miles de USD.

evaluar_tesis (después del agente)
    Evalúa las fórmulas del agente ({concepto}, {concepto@t-1}, [parametro], + - * /), llena los campos en null
    del prompt, valida las reglas del prompt, decide si hay que reintentar (con el motivo escrito) y clasifica la
    evidencia (solida, especulativa, insuficiente). Los cuestionamientos conceptuales al prompt no están en el
    prompt: se reportan aquí como advertencias_conceptuales.
"""
import copy
import math
import re
from functools import lru_cache

from comunes import dic as _dict, evaluar_expresion, frac as _frac, leer_config, lista as _lista, num as _num  # noqa: F401
from comunes import parametros as _parametros
from configuracion import normalizar
from kpi_engine import Cifras, Contexto, ErrorFormula, calcular_formula, como_objeto

VERSION_TESIS = "1.1"
CONVENCION = ("Montos en miles de USD del año base; porcentajes como fracción (0.2005 = 20,05 %); múltiplos sin 'x' "
              "(1.41); días en días")
MADUREZ = ("PROBADA", "RECUPERACION", "TRANSFORMACION")
DONDE_CAE = ("resultado", "caja", "balance")


@lru_cache(maxsize=1)
def config_tesis():
    return leer_config("tesis.json")


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _r(v, d=4):
    return None if v is None or not math.isfinite(v) else round(v, d)


def _sub(d, clave):
    """El sub-objeto d[clave] como dict (lo crea si falta o no es dict), para llenar sus campos."""
    if not isinstance(d.get(clave), dict):
        d[clave] = {}
    return d[clave]


def _madurez(texto):
    k = normalizar(texto)
    if "transform" in k:
        return "TRANSFORMACION"
    if "recuper" in k:
        return "RECUPERACION"
    if k == "probada":
        return "PROBADA"
    return None


def _clase(palanca):
    """recuperacion | mecanismo. Sin clase declarada (salidas del prompt v1.1) cuenta como recuperación, salvo que
    la cuantificación diga tipo mecanismo."""
    k = normalizar(palanca.get("clase")) or normalizar(_dict(palanca.get("cuantificacion")).get("tipo"))
    return "mecanismo" if "mecan" in k else "recuperacion"


def _familias_de(texto, cfg_t):
    k = normalizar(texto)
    return {f for f, claves in cfg_t["familias"].items() if any(c in k for c in claves)}


# ---------------------------------------------------------------------------
# preparar_tesis
# ---------------------------------------------------------------------------
def _serie(formula, ctx):
    base = {"advertencias": []}
    try:
        calcular_formula(formula, ctx, base)
    except ErrorFormula:
        return {}
    return {p["anio"]: p["valor"] for p in base.get("serie") or [] if p["valor"] is not None}


def _crecimiento_real(serie, anio_fin, ipc, tasas=None):
    """Crecimiento real anual de los últimos (hasta) 3 años, en moneda local y deflactado con el IPC del motor.
    Los montos llegan en USD: cada año se multiplica por la tasa de resultados de EMIS de ese año, como hace EMIS
    en sus tendencias (regla de Notion del 2026-11-26: nunca crecimientos con montos en USD). Devuelve
    (tasa, ventana, deflactado, en_moneda_local)."""
    tasas = tasas or {}
    for k in (3, 2, 1):
        ini = anio_fin - k
        if ini in serie and serie.get(anio_fin) and serie[ini] > 0 and serie[anio_fin] > 0:
            t0, t1 = (tasas.get(ini) or {}).get("resultados"), (tasas.get(anio_fin) or {}).get("resultados")
            en_local = bool(t0 and t1)
            razon = serie[anio_fin] / serie[ini] * (t1 / t0 if en_local else 1)
            anios_ipc = list(range(ini + 1, anio_fin + 1))
            deflactado = all(a in ipc for a in anios_ipc)
            if deflactado:
                for a in anios_ipc:
                    razon /= 1 + ipc[a] / 100
            return razon ** (1 / k) - 1, [ini, anio_fin], deflactado, en_local
    return None, [], False, False


def _referentes(kpis, filas):
    por_fila = {f.get("indicador_id"): f for f in _lista(filas) if isinstance(f, dict)}
    salida = []
    for k in _lista(kpis):
        if not isinstance(k, dict) or not k.get("indicador_id"):
            continue
        fila = por_fila.get(k["indicador_id"]) or {}
        unidad = k.get("unidad")
        factor = 0.01 if unidad == "%" else 1.0
        regla = k.get("serie_regla")
        direccion = fila.get("direccion") or k.get("direccion")

        def conv(v):
            n = _num(v)
            return None if n is None else _r(n * factor, 6)

        if regla == "cagr_3_años":
            anual = [{"anio": p["anio"], "valor": conv(p["valor"])} for p in k.get("crecimiento_real_anual") or []]
            serie, nota_serie = anual, "crecimiento real año contra año anterior (fracción)"
        else:
            serie = [{"anio": p["anio"], "valor": conv(p.get("valor"))} for p in k.get("serie") or []]
            nota_serie = "valor anual del indicador"
        mejor = None
        if regla != "desviacion_5_años" and direccion in ("Mayor es mejor", "Menor es mejor"):
            con_valor = [p for p in serie if p["valor"] is not None]
            if con_valor:
                elegido = (max if direccion == "Mayor es mejor" else min)(con_valor, key=lambda p: p["valor"])
                mejor = {"valor": elegido["valor"], "anio": elegido["anio"]}
        salida.append({
            "indicador_id": k["indicador_id"], "nombre": k.get("nombre"), "eje": k.get("eje"),
            "unidad": unidad, "unidad_entregada": "fraccion" if unidad == "%" else unidad,
            "origen": k.get("origen"), "estado": k.get("estado"), "serie_regla": regla,
            "valor_hoy": conv(k.get("valor_serie")), "anio_hoy": k.get("anio_ultimo"),
            "tendencia_3": k.get("tendencia_3"), "serie": serie, "nota_serie": nota_serie,
            "mejor_anio_propio": mejor, "direccion": direccion,
            "corte_inferior": conv(fila.get("corte_inferior")), "corte_superior": conv(fila.get("corte_superior")),
            "banda": fila.get("banda"), "bandera": fila.get("bandera"),
            "benchmark_proxy": bool(fila.get("benchmark_proxy")),
            # Calidad del scorecard: el prompt de tesis baja la confianza de la brecha que nace de un KPI así.
            "falla_calidad": bool(fila.get("falla_calidad")),
            "ventana_incompleta": bool(fila.get("ventana_incompleta") or k.get("ventana_incompleta")),
            "anio_desfasado": bool(fila.get("anio_desfasado") or k.get("anio_desfasado")),
            "advertencia_selector": (k.get("advertencia_selector") or {}).get("texto"),
            "motivo": k.get("motivo") or k.get("motivo_serie") or "",
        })
    return salida


def preparar_tesis(payload, cfg):
    cfg_t = config_tesis()
    cifras = Cifras(payload.get("cifras"))
    advertencias = []
    recibida = payload.get("metrica_ancla_plan")
    ancla, expr = cfg.ancla_desde_texto(recibida)
    if not ancla:
        respaldo = payload.get("metrica_ancla_respaldo")
        ancla, expr = cfg.ancla_desde_texto(respaldo)
        advertencias.append(f"La métrica ancla del plan ('{recibida}') no se reconoce: se usa "
                            f"'{ancla or 'EBITDA'}' ({'la del cálculo de KPIs' if ancla else 'por defecto'})")
        if not ancla:
            ancla, expr = "EBITDA", cfg.formulas["anclas"]["EBITDA"]
    ipc_serie, ipc_ficha = cfg.ipc_de_pais(payload.get("pais"))
    ctx = Contexto(cifras, cfg.formulas.get("macros"), expr, ipc_serie, cfg.umbral_cambiario,
                   cfg.vigencia_empleados, ipc_ficha)
    serie_ancla, serie_ventas = _serie("{ANCLA}", ctx), _serie("{REV}", ctx)
    anios = sorted(a for a in serie_ancla if a in serie_ventas)
    if not anios:
        raise ValueError(f"No hay ningún año con {ancla} y ventas: no se puede armar la base de la tesis")
    anio_base = anios[-1]

    por_anio = []
    for a in anios:
        v = serie_ventas[a]
        por_anio.append({"anio": a, "ancla": _r(serie_ancla[a], 2), "ventas": _r(v, 2),
                         "margen": _r(serie_ancla[a] / v, 6) if v else None})
    con_margen = [p for p in por_anio if p["margen"] is not None]
    mejor_margen = max(con_margen, key=lambda p: p["margen"]) if con_margen else None
    cambiarios = {m["anio"] for m in cifras.movimientos_cambiarios(cfg.umbral_cambiario)}
    atipico, motivo_atipico = False, ""
    if mejor_margen:
        otros = sorted((p["margen"] for p in con_margen if p["anio"] != mejor_margen["anio"]), reverse=True)
        if otros and otros[0] > 0 and mejor_margen["margen"] > otros[0] * (1 + cfg_t["umbral_mejor_anio_atipico"]):
            atipico, motivo_atipico = True, "supera al segundo mejor año en más del umbral de config/tesis.json"
        if mejor_margen["anio"] in cambiarios:
            atipico = True
            motivo_atipico = (motivo_atipico + "; " if motivo_atipico else "") + "año con movimiento cambiario fuerte"
    mejor_nivel = max(por_anio, key=lambda p: p["ancla"])

    g_ancla, ventana_a, defl_a, local_a = _crecimiento_real(serie_ancla, anio_base, ctx.ipc, cifras.tasas)
    g_ventas, ventana_v, defl_v, _ = _crecimiento_real(serie_ventas, anio_base, ctx.ipc, cifras.tasas)
    if g_ancla is not None and not local_a:
        advertencias.append("EMIS no trae las tasas de la ventana: la continuidad quedó sobre montos en USD e incluye "
                            "el efecto del tipo de cambio")
    capex = (cifras.series.get("purchase_of_ppe") or {}).get(anio_base)
    capex_ventas = _r(-capex / serie_ventas[anio_base], 6) if capex is not None and serie_ventas[anio_base] else None

    parametros = _dict(payload.get("parametros"))
    horizonte = _num(parametros.get("horizonte_anios"))
    origen_h = parametros.get("origen") or "recibido"
    if not horizonte or horizonte <= 0:
        horizonte, origen_h = 4, "supuesto (no llegó del plan)"
    horizonte = int(horizonte)

    ancla_kpis, _ = cfg.ancla_desde_texto(payload.get("metrica_ancla_kpis"))
    if ancla_kpis and ancla_kpis != ancla:
        advertencias.append(f"Los KPIs que usan la métrica ancla (margen_metrica_ancla, deuda_neta_sobre_ancla, "
                            f"conversion_a_caja) vienen en {ancla_kpis}, la ancla del catálogo; la base de la tesis y "
                            f"serie_ancla están en {ancla}, la del plan")

    negativos = sorted(c for c, s in cifras.series.items() if s and all(v <= 0 for v in s.values())
                       and any(v < 0 for v in s.values()))
    return {
        "version_tesis": VERSION_TESIS,
        "convencion_unidades": CONVENCION,
        "base": {
            "metrica_ancla": ancla, "metrica_ancla_recibida": recibida, "concepto_emis": expr,
            "anio_base": anio_base, "valor_ancla": _r(serie_ancla[anio_base], 2),
            "ventas": _r(serie_ventas[anio_base], 2),
            "margen_ancla": _r(serie_ancla[anio_base] / serie_ventas[anio_base], 6) if serie_ventas[anio_base] else None,
            "horizonte_anios": horizonte, "horizonte_origen": origen_h, "anio_n": anio_base + horizonte,
            "moneda": "USD constantes del año base (miles)",
        },
        "serie_ancla": {
            "por_anio": por_anio,
            "mejor_margen": {"valor": mejor_margen["margen"], "anio": mejor_margen["anio"], "atipico": atipico,
                             "motivo_atipico": motivo_atipico} if mejor_margen else None,
            "mejor_nivel": {"valor": mejor_nivel["ancla"], "anio": mejor_nivel["anio"]},
        },
        "continuidad": {
            "crecimiento_real_ancla_anual": _r(g_ancla, 6), "ventana_ancla": ventana_a,
            "crecimiento_real_ventas_anual": _r(g_ventas, 6), "ventana_ventas": ventana_v,
            "deflactado": bool(defl_a), "deflactor": {k: ipc_ficha.get(k) for k in ("pais", "medida", "fuente")},
            "moneda_crecimiento": "local" if local_a else "usd",
            "compra_equipos_sobre_ventas": capex_ventas,
            "movimientos_cambiarios": sorted(cambiarios),
        },
        "referentes": _referentes(payload.get("kpis"), payload.get("filas")),
        "conceptos_disponibles": sorted(cifras.series),
        "conceptos_negativos": negativos,
        "advertencias": advertencias,
    }


# ---------------------------------------------------------------------------
# evaluar_tesis
# ---------------------------------------------------------------------------
class _Registro:
    def __init__(self):
        self.pendientes, self.advertencias, self.conceptuales = [], [], []

    def pendiente(self, codigo, elemento, regla, detalle, que_corregir):
        self.pendientes.append({"codigo": codigo, "elemento": elemento, "regla_del_prompt": regla,
                                "detalle": detalle, "que_corregir": que_corregir})

    def conceptual(self, codigo, detalle):
        self.conceptuales.append({"codigo": codigo, "detalle": detalle})


def _anio_de(valor, defecto, cifras):
    a = _num(valor)
    a = int(a) if a else None
    return a if a in cifras.anios else defecto


def _trayectoria(base, tasa, anio_base, n):
    return [{"anio": anio_base + k, "valor": _r(base * (1 + tasa) ** k, 2)} for k in range(1, n + 1)]


def _margenes_declarados(valor, anio_base, n):
    """margen_ebitda_por_anio del agente -> {anio: fracción}. Acepta lista de números (año base+1 en adelante),
    lista de {anio, valor} o dict {anio: valor}."""
    valor = como_objeto(valor)
    salida = {}
    if isinstance(valor, dict):
        pares = valor.items()
    elif isinstance(valor, list):
        pares = [((p.get("anio"), p.get("valor")) if isinstance(p, dict) else (anio_base + i + 1, p))
                 for i, p in enumerate(valor)]
    else:
        return salida
    for a, v in pares:
        a, v = _num(a), _frac(v)
        if a and v is not None and anio_base < int(a) <= anio_base + n:
            salida[int(a)] = v
    return salida


def _ventas_y_ebitda(senda, es_b, ventas_base, margen_base, ventas_n, n, ancla_k, da_ventas, anio_base, reg):
    """Ventas y EBITDA por año y por caso de una senda (D2, para la valoración).

    Ventas: en la senda B, interpolación geométrica entre las ventas del año base y las implícitas del año N
    (caso medio); en la senda A, margen constante del año base. Los casos bajo y alto conservan el margen de cada
    año del caso medio. EBITDA: igual a la ancla si la ancla es EBITDA; EBIT + depreciación y amortización sobre
    ventas del año base si es EBIT; ventas × margen_ebitda_por_anio declarado si es otra."""
    tray = senda.get("trayectoria") or {}
    if not tray or not ventas_base:
        return None, None
    medio = tray.get("medio") or []
    margen_k = {}
    for k, punto in enumerate(medio, start=1):
        if es_b and ventas_n and ventas_n > 0 and ventas_base > 0:
            v = ventas_base * (ventas_n / ventas_base) ** (k / n)
            margen_k[punto["anio"]] = punto["valor"] / v if v and punto["valor"] is not None else None
        else:
            margen_k[punto["anio"]] = margen_base
    ventas = {}
    for caso, puntos in tray.items():
        lista = []
        for p in puntos:
            m = margen_k.get(p["anio"], margen_base)
            lista.append({"anio": p["anio"], "valor": _r(p["valor"] / m, 2) if p["valor"] is not None and m else None})
        ventas[caso] = lista
    if ancla_k == "ebitda":
        ebitda = {caso: [dict(p) for p in puntos] for caso, puntos in tray.items()}
    elif ancla_k == "ebit":
        if da_ventas is None:
            return ventas, None
        ebitda = {caso: [{"anio": p["anio"], "valor": _r(p["valor"] + da_ventas * v["valor"], 2)
                          if p["valor"] is not None and v["valor"] is not None else None}
                         for p, v in zip(puntos, ventas[caso])] for caso, puntos in tray.items()}
    else:
        declarados = _margenes_declarados(senda.get("margen_ebitda_por_anio"), anio_base, n)
        if not declarados:
            reg.advertencias.append(f"{senda.get('senda')}: la ancla no es EBITDA ni EBIT y no trae "
                                    "margen_ebitda_por_anio; ebitda_por_anio queda en null")
            return ventas, None
        ebitda = {caso: [{"anio": v["anio"], "valor": _r(v["valor"] * declarados[v["anio"]], 2)
                          if v["valor"] is not None and v["anio"] in declarados else None}
                         for v in lista] for caso, lista in ventas.items()}
    return ventas, ebitda


def _mercado(investigacion):
    texto = str((_dict(investigacion).get("mercado_base") or {}).get("crecimiento") or "")
    m = re.search(r"(-?\d+(?:[.,]\d+)?)\s*%", texto)
    return float(m.group(1).replace(",", ".")) / 100 if m else None


def evaluar_tesis(payload, cfg):
    cfg_t = config_tesis()
    tesis = _dict(payload.get("tesis"))
    if not tesis:
        raise ValueError("tesis debe ser la salida JSON del agente de tesis y palancas")
    base_t = _dict(payload.get("base_tesis"))
    if not base_t.get("base"):
        raise ValueError("base_tesis debe ser la salida de preparar_tesis")
    cifras = Cifras(payload.get("cifras"))
    intento = int(_num(payload.get("intento")) or 1)
    max_intentos = int(_num(payload.get("max_intentos")) or cfg_t["max_intentos"])
    reg = _Registro()
    res = copy.deepcopy(tesis)

    b = base_t["base"]
    anio_base, base_ancla, n = b["anio_base"], b["valor_ancla"], b["horizonte_anios"]
    macros, ancla_expr = cfg.formulas.get("macros"), b["concepto_emis"]
    ref_por_id = {r["indicador_id"]: r for r in base_t.get("referentes") or []}
    mejor_margen = (base_t.get("serie_ancla") or {}).get("mejor_margen") or {}
    continuidad = base_t.get("continuidad") or {}

    # Base: la fija la Function con la ancla del plan.
    base_agente = _dict(res.get("base"))
    if base_agente.get("metrica_ancla") and normalizar(base_agente["metrica_ancla"]) != normalizar(b["metrica_ancla"]):
        reg.advertencias.append(f"El agente escribió la métrica ancla '{base_agente['metrica_ancla']}'; la base usa "
                                f"'{b['metrica_ancla']}' (la del plan)")
    res["base"] = {"metrica_ancla": b["metrica_ancla"], "concepto_emis": ancla_expr, "valor_ultimo_anio": base_ancla,
                   "anio_base": anio_base, "horizonte_anios": n}

    def evaluar(formula, parametros, anio, codigo, elemento, regla):
        try:
            valor, usada, conceptos, raras = evaluar_expresion(formula, _parametros(parametros), cifras, macros,
                                                               ancla_expr, anio)
        except ErrorFormula as e:
            reg.pendiente(codigo, elemento, regla, f"La fórmula '{formula}' no se puede evaluar: {e}",
                          "Escribe la fórmula solo con ids de conceptos_disponibles, {concepto@t-1}, [parametros] "
                          "declarados y + - * /")
            return None, []
        if raras:
            reg.advertencias.append(f"{elemento}: la fórmula usa constantes poco habituales {raras}; los supuestos "
                                    "deben ir como [parametros]")
        return valor, conceptos

    # 1. Brechas. El premio máximo suma solo las que caen en el resultado (prompt v1.2): las de caja y balance se
    # evalúan y se reportan aparte, porque no están en la métrica ancla.
    brechas = _lista(res.get("brechas"))
    ids_brecha, premio, premio_fuera = set(), 0.0, {}
    for g in brechas:
        gid = g.get("id") or "?"
        ids_brecha.add(gid)
        donde = normalizar(g.get("donde_cae")) or "resultado"
        if donde not in DONDE_CAE:
            reg.advertencias.append(f"{gid}: donde_cae '{g.get('donde_cae')}' no reconocido; se trata como resultado")
            donde = "resultado"
        t = _sub(g, "tamano")
        anio = _anio_de(t.get("anio_base"), anio_base, cifras)
        valor, _ = evaluar(t.get("formula_calculo"), t.get("parametros"), anio, "FORMULA_BRECHA", gid,
                           "Fase 1: el tamaño de cada brecha se escribe como fórmula con sus parámetros")
        t["valor"] = _r(valor, 2)
        if valor is not None:
            if valor < 0:
                reg.advertencias.append(f"{gid}: tamaño negativo ({_r(valor, 2)}); no suma al premio")
            elif donde == "resultado":
                premio += valor
            else:
                premio_fuera[donde] = premio_fuera.get(donde, 0.0) + valor
        ref = _dict(g.get("referente"))
        anio_ref = _num(ref.get("anio"))
        if anio_ref and int(anio_ref) > anio_base:
            reg.pendiente("REFERENTE_POSTERIOR", gid, "El referente nunca es de un año posterior al año base",
                          f"El referente es de {int(anio_ref)} y el año base de la tesis es {anio_base}",
                          f"Usa un referente de {anio_base} o anterior, o di que no hay brecha")
        if "propio" in normalizar(ref.get("tipo")):
            anio_ref = _num(ref.get("anio"))
            if mejor_margen.get("atipico") and anio_ref and int(anio_ref) == mejor_margen.get("anio"):
                reg.conceptual("MEJOR_ANIO_ATIPICO",
                               f"{gid} usa como referente {int(anio_ref)}, marcado como atípico "
                               f"({mejor_margen.get('motivo_atipico')}): puede no ser repetible")
            elif anio_ref and int(anio_ref) in (continuidad.get("movimientos_cambiarios") or []):
                reg.conceptual("MEJOR_ANIO_ATIPICO",
                               f"{gid} usa como referente {int(anio_ref)}, año con movimiento cambiario fuerte")
        if normalizar(ref.get("tipo")) == "scorecard" and (ref_por_id.get(g.get("indicador_id")) or {}).get("benchmark_proxy"):
            reg.advertencias.append(f"{gid}: el referente es un corte de una industria proxy o fuera del catálogo")
    res["premio_maximo_teorico"] = _r(premio, 2)

    # 2. Palancas. Dos clases (prompt v1.2): las de recuperación nacen de un KPI y cierran brechas; las de mecanismo
    # nacen de un hecho o un síntoma, pueden traer cierra vacío y son NO PROBADAS por definición.
    palancas = _lista(res.get("palancas"))
    captura, deltas, madurez_por_id, clase_por_id = {}, {}, {}, {}
    for p in palancas:
        pid = p.get("id") or "?"
        clase = _clase(p)
        clase_por_id[pid] = clase
        origen = _dict(p.get("origen")).get("indicador_id")
        ref = ref_por_id.get(origen)
        if clase == "mecanismo":
            hecho = p.get("hecho_que_la_soporta")
            hecho = _dict(hecho).get("dato") if isinstance(como_objeto(hecho), dict) else hecho
            if not ref and not str(hecho or "").strip():
                reg.pendiente("ORIGEN", pid, "Una palanca sin un dato o un síntoma que la origine no existe",
                              "Palanca de mecanismo sin hecho_que_la_soporta.dato ni indicador de origen",
                              "Escribe en hecho_que_la_soporta el dato o el síntoma que la señala, con su año o fuente")
            elif origen and not ref:
                reg.advertencias.append(f"{pid}: el indicador de origen '{origen}' no está entre los KPIs; la palanca "
                                        "de mecanismo se sostiene en su hecho_que_la_soporta")
        elif not ref:
            reg.pendiente("ORIGEN", pid, "Una palanca de recuperación nace de un indicador",
                          f"El indicador de origen '{origen}' no está entre los KPIs recibidos",
                          "Usa un indicador_id de kpis como origen, o clasifícala como mecanismo con su hecho")
        if ref and ref.get("estado") != "calculado":
            reg.advertencias.append(f"{pid}: el indicador de origen '{origen}' no está calculado ({ref.get('estado')})")
        for c in _lista(p.get("cierra")):
            gid = c.get("brecha")
            if gid not in ids_brecha:
                reg.pendiente("BRECHA_INEXISTENTE", pid, "Cada palanca cierra una porción de una brecha de la Fase 1",
                              f"Cita la brecha '{gid}', que no existe", "Cita el id de una brecha de la Fase 1")
                continue
            captura[gid] = captura.get(gid, 0.0) + (_frac(c.get("pct_capturado")) or 0.0)
        q = _sub(p, "cuantificacion")
        anio = _anio_de(q.get("anio_base"), anio_base, cifras)
        delta, conceptos = evaluar(q.get("formula_calculo"), q.get("parametros"), anio, "FORMULA_PALANCA", pid,
                                   "Fase 3: cada palanca se cuantifica con fórmula, parámetros y concepto base")
        if delta is not None and delta <= 0:
            reg.pendiente("DELTA_NO_POSITIVO", pid, "Una palanca mejora la métrica ancla",
                          f"La fórmula da {_r(delta, 2)} miles de USD (cero o negativo)",
                          "Revisa el signo: en EMIS los gastos vienen negativos (conceptos_negativos)")
        q["delta"] = _r(delta, 2)
        deltas[pid] = delta if delta and delta > 0 else 0.0
        p["_conceptos"] = conceptos
        iniciativas = _lista(p.get("iniciativas"))
        pesos = [_num(i.get("peso")) or 0.0 for i in iniciativas]
        if pesos and sum(pesos) > 1.5:
            pesos = [w / 100 for w in pesos]
        if iniciativas and abs(sum(pesos) - 1) > cfg_t["tolerancia_pesos_iniciativas"]:
            reg.pendiente("INICIATIVAS", pid, "Las iniciativas de cada palanca suman su delta medio",
                          f"Los pesos de las iniciativas suman {_r(sum(pesos), 3)}",
                          "Ajusta los pesos para que sumen 1")
        for i, w in zip(iniciativas, pesos):
            i["aporte"] = _r(deltas[pid] * w, 2) if delta is not None else None
        m = _madurez(p.get("madurez"))
        if not m:
            reg.pendiente("MADUREZ", pid, "Fase 4: cada palanca se clasifica por madurez",
                          f"Madurez '{p.get('madurez')}' no reconocida",
                          "Usa PROBADA, NO PROBADA · RECUPERACIÓN o NO PROBADA · TRANSFORMACIÓN")
            m = "TRANSFORMACION"
        if m == "PROBADA" and clase == "mecanismo":
            reg.conceptual("MADUREZ_RECLASIFICADA",
                           f"{pid} es de mecanismo (la empresa nunca lo hizo) y viene como PROBADA: para la madurez "
                           "agregada cuenta como TRANSFORMACIÓN")
            m = "TRANSFORMACION"
        if m == "PROBADA":
            refs = [_dict(g.get("referente")).get("tipo") for g in brechas
                    if g.get("id") in {c.get("brecha") for c in _lista(p.get("cierra"))}]
            if refs and not any("propio" in normalizar(t) for t in refs):
                reg.conceptual("MADUREZ_RECLASIFICADA",
                               f"{pid} es PROBADA pero cierra brechas sin referente propio ({refs}): para la "
                               "madurez agregada cuenta como RECUPERACIÓN")
                m = "RECUPERACION"
        madurez_por_id[pid] = m
        p["madurez_verificada"] = m
        familias = _familias_de(p.get("familia"), cfg_t)
        if familias & set(cfg_t["familias_que_exigen_inversion"]):
            if not str(_dict(p.get("exige")).get("inversion") or "").strip():
                reg.conceptual("INVERSION_NO_DECLARADA",
                               f"{pid} es de crecimiento o utilización y no declara la inversión que exige: el delta "
                               "sube la ancla sin su costo de capital")
            elif (continuidad.get("compra_equipos_sobre_ventas") or 0) >= cfg_t["umbral_intensidad_capital"]:
                reg.conceptual("INTENSIDAD_DE_CAPITAL",
                               f"{pid}: la compra de equipos fue {_r(continuidad['compra_equipos_sobre_ventas'] * 100, 1)} % "
                               "de las ventas del año base; la inversión de esta palanca debe cuantificarse en la valoración")
    for gid, total in captura.items():
        if total > 1.0001:
            reg.pendiente("CAPTURA", gid, "Entre todas las palancas no capturan más del 100 % de ninguna brecha",
                          f"Las palancas capturan {_r(total * 100, 1)} % de {gid}",
                          "Reparte la brecha para que la suma no pase de 1 (100 %)")

    # Doble conteo: dos palancas que mueven los mismos conceptos (además de las ventas).
    ids = [p.get("id") for p in palancas]
    for i, p in enumerate(palancas):
        for q2 in palancas[i + 1:]:
            comunes = set(p.get("_conceptos") or []) & set(q2.get("_conceptos") or []) - {"net_sales_revenue",
                                                                                         "total_operating_revenue"}
            if comunes and not (str(p.get("no_doble_conteo") or "").strip() or str(q2.get("no_doble_conteo") or "").strip()):
                reg.advertencias.append(f"{p.get('id')} y {q2.get('id')} usan los mismos conceptos {sorted(comunes)} "
                                        "sin explicar el reparto en no_doble_conteo")
    for p in palancas:
        p.pop("_conceptos", None)

    # 3. Familias obligatorias
    cubiertas = set()
    for f in _lista(res.get("familias_evaluadas")):
        if f.get("aplica") or str(f.get("por_que_no_aplica") or "").strip():
            cubiertas |= _familias_de(f.get("familia"), cfg_t)
    for f in cfg_t["familias"]:
        if f not in cubiertas:
            reg.pendiente("FAMILIA", f, "Fase 2: evalúa todas las familias; si una no aplica, di por qué",
                          f"La familia '{f}' no aparece evaluada en familias_evaluadas",
                          "Agrégala con aplica true o con su por_que_no_aplica")

    # 4. Madurez agregada
    total = sum(deltas.values())
    no_probado = sum(d for pid, d in deltas.items() if madurez_por_id.get(pid) != "PROBADA")
    transf = sum(d for pid, d in deltas.items() if madurez_por_id.get(pid) == "TRANSFORMACION")
    ma = _sub(res, "madurez_agregada")
    ma["pct_delta_no_probado"] = _r(no_probado / total, 4) if total else None
    ma["pct_delta_transformacion"] = _r(transf / total, 4) if total else None
    ma["palancas_no_probadas"] = [pid for pid in deltas if madurez_por_id.get(pid) != "PROBADA"]
    ma["palancas_transformacion"] = [pid for pid in deltas if madurez_por_id.get(pid) == "TRANSFORMACION"]

    # 5. Puente
    pu = _sub(res, "puente")
    orden = _lista(pu.get("orden"))
    en_orden = [o.get("palanca") for o in orden]
    for o in orden:
        o["delta"] = _r(deltas.get(o.get("palanca")), 2)
        if normalizar(o.get("aplicado_sobre")) == normalizar("resultado_del_paso_anterior"):
            reg.advertencias.append(f"{o.get('palanca')}: 'resultado_del_paso_anterior' no está soportado; el delta se "
                                    "evaluó sobre el año base")
    llegada = base_ancla + total
    pu.update(concepto_de_partida=b["metrica_ancla"], anio_de_partida=anio_base, punto_de_partida=base_ancla,
              punto_de_llegada=_r(llegada, 2),
              cierra_aritmeticamente=sorted(en_orden) == sorted(ids) and len(set(en_orden)) == len(en_orden))
    if not pu["cierra_aritmeticamente"]:
        reg.advertencias.append(f"El orden del puente {en_orden} no coincide con las palancas {ids}: la llegada suma "
                                "todas las palancas")
    vi = _sub(pu, "ventas_implicitas_anio_n")
    ventas_n, _ = evaluar(vi.get("formula_calculo"), vi.get("parametros"), anio_base, "FORMULA_VENTAS",
                          "ventas_implicitas_anio_n",
                          "Fase 5: escribe la fórmula de las ventas implícitas al año N")
    vi["valor"] = _r(ventas_n, 2)
    margen_n = llegada / ventas_n if ventas_n else None
    pu["margen_implicito"] = _r(margen_n, 6)
    pu["mejor_margen_de_la_serie"] = {"valor": mejor_margen.get("valor"), "anio": mejor_margen.get("anio")}
    pu["pct_del_premio_capturado"] = _r(total / premio, 4) if premio else None
    # Veredicto del margen (prompt v1.2): lo pone la Function. Superar el pico no es pendiente del paso A: lo revisa
    # el paso B (D1) o, mientras no exista, una persona (va a brechas materiales). El nivel no se compara: una
    # empresa que crece supera su mejor nivel sin que eso diga nada.
    supera = margen_n is not None and mejor_margen.get("valor") is not None and margen_n > mejor_margen["valor"] + 0.0005
    pu["veredicto"] = None if margen_n is None or mejor_margen.get("valor") is None else (
        "supera_el_pico" if supera else "recupera")
    g_mercado = _mercado(payload.get("investigacion"))
    if ventas_n and b.get("ventas") and g_mercado is not None:
        g_ventas = (ventas_n / b["ventas"]) ** (1 / n) - 1 if ventas_n > 0 else None
        if g_ventas is not None and g_ventas > g_mercado:
            reg.conceptual("VENTAS_SOBRE_MERCADO",
                           f"Las ventas implícitas crecen {_r(g_ventas * 100, 1)} % por año y el mercado base "
                           f"{_r(g_mercado * 100, 1)} %: el plan supone ganar participación")
    elif ventas_n:
        reg.conceptual("MERCADO_NO_VERIFICABLE", "La investigación no trae un crecimiento numérico del mercado base: "
                                                 "no se pudo contrastar el crecimiento de ventas del puente")

    # 6. Palancas fuera del puente
    for f in _lista(res.get("palancas_fuera_del_puente")):
        if str(f.get("formula_calculo") or "").strip():
            mag, _ = evaluar(f.get("formula_calculo"), f.get("parametros"), anio_base, "FORMULA_FUERA_PUENTE",
                             f.get("id") or "?", "Las palancas fuera del puente se reportan con su magnitud")
            f["magnitud"] = _r(mag, 2)
        else:
            reg.advertencias.append(f"{f.get('id')}: palanca fuera del puente sin fórmula; magnitud sin calcular")
    if not _lista(res.get("palancas_fuera_del_puente")):
        reg.advertencias.append("No hay palancas fuera del puente; el prompt pide buscar al menos una o decir por qué no")

    # 6b. Capa adicional: se cuantifica igual que una palanca, pero nunca entra al puente, a las sendas ni al retorno.
    capas = como_objeto(res.get("capa_adicional"))
    if isinstance(capas, dict):
        capas = [capas]
        res["capa_adicional"] = capas
    capa_total = 0.0
    for c in capas if isinstance(capas, list) else []:
        if not isinstance(c, dict):
            continue
        cid = c.get("id") or "?"
        q = _sub(c, "cuantificacion")
        if not str(q.get("formula_calculo") or "").strip():
            reg.advertencias.append(f"{cid}: capa adicional sin fórmula; delta sin calcular")
            q["delta"] = None
            continue
        d, _ = evaluar(q.get("formula_calculo"), q.get("parametros"), _anio_de(q.get("anio_base"), anio_base, cifras),
                       "FORMULA_CAPA", cid, "La capa adicional se cuantifica con fórmula y parámetros, fuera del caso base")
        q["delta"] = _r(d, 2)
        capa_total += d or 0.0
        if not _lista(c.get("llaves_de_ejercicio")):
            reg.advertencias.append(f"{cid}: capa adicional sin llaves_de_ejercicio")

    # 7. Sendas del agente: trayectorias de la ancla y, para la valoración (D2), ventas y EBITDA por año.
    tasa_b_implicita = (llegada / base_ancla) ** (1 / n) - 1 if base_ancla and base_ancla > 0 and llegada > 0 else None
    g_function = continuidad.get("crecimiento_real_ancla_anual")
    ventas_base, margen_base = b.get("ventas"), b.get("margen_ancla")
    ancla_k = normalizar(b["metrica_ancla"])
    da_ventas = None
    if ancla_k == "ebit" and ventas_base:
        # Depreciación y amortización sobre ventas del año base; si ese año no trae EBITDA, la del último año que sí.
        for a in sorted((x for x in cifras.anios if x <= anio_base), reverse=True):
            try:
                ebitda_a, ebit_a, ventas_a = (evaluar_expresion(f, {}, cifras, macros, ancla_expr, a)[0]
                                              for f in ("{EBITDA}", "{operating_profit}", "{REV}"))
            except ErrorFormula:
                continue
            if ventas_a:
                da_ventas = (ebitda_a - ebit_a) / ventas_a
                if a != anio_base:
                    reg.advertencias.append(f"{anio_base} no trae EBITDA: ebitda_por_anio usa la depreciación sobre "
                                            f"ventas de {a} ({_r(da_ventas * 100, 2)} %)")
                break
        if da_ventas is None:
            reg.advertencias.append("Ningún año trae EBITDA: ebitda_por_anio queda en null")
    a_n = b_n = a_alto_n = None
    for s in _lista(res.get("sendas")):
        tasas = {k: _frac(v) for k, v in _dict(s.get("tasas_anuales")).items()}
        s["trayectoria"] = {k: _trayectoria(base_ancla, t, anio_base, n) for k, t in tasas.items() if t is not None}
        medio = tasas.get("medio")
        s["valor_ancla_anio_n"] = _r(base_ancla * (1 + medio) ** n, 2) if medio is not None else None
        nombre = normalizar(s.get("senda"))
        es_b = nombre.startswith("b")
        if es_b and medio is not None:
            b_n = s["valor_ancla_anio_n"]
            if tasa_b_implicita is not None and abs(medio - tasa_b_implicita) > cfg_t["tolerancia_tasa_senda"]:
                reg.advertencias.append(f"Senda B: la tasa media declarada ({_r(medio * 100, 2)} %) no lleva al punto de "
                                        f"llegada del puente; la implícita es {_r(tasa_b_implicita * 100, 2)} %")
        if nombre.startswith("a"):
            a_n = s["valor_ancla_anio_n"]
            if tasas.get("alto") is not None:
                a_alto_n = _r(base_ancla * (1 + tasas["alto"]) ** n, 2)
            cont = _dict(s.get("continuidad"))
            tf = _frac(cont.get("tasa_function"))
            if tf is not None and g_function is not None and abs(tf - g_function) > 0.0005:
                reg.advertencias.append(f"Senda A: continuidad.tasa_function ({_r(tf * 100, 2)} %) no es la que entregó la "
                                        f"Function ({_r(g_function * 100, 2)} %)")
            if medio is not None and g_function is not None and abs(medio - g_function) > 0.01 \
                    and not str(cont.get("razon_de_la_diferencia") or "").strip():
                reg.advertencias.append(f"Senda A: la tasa media ({_r(medio * 100, 2)} %) se aparta del crecimiento real "
                                        f"de la Function ({_r(g_function * 100, 2)} %) sin razon_de_la_diferencia")
        s["ventas_por_anio"], s["ebitda_por_anio"] = _ventas_y_ebitda(
            s, es_b, ventas_base, margen_base, ventas_n, n, ancla_k, da_ventas, anio_base, reg)
    if a_alto_n is not None and b_n is not None and a_alto_n > b_n:
        reg.pendiente("SENDA_INCOHERENTE", "sendas",
                      "Una senda A en su caso alto que supera a la senda B en su caso medio es una incoherencia",
                      f"Senda A alto al año N: {a_alto_n}; senda B medio: {b_n}",
                      "Revisa las tasas de la senda A (continuidad.tasa_propia y su rango) o las de la senda B")

    # 8. Lectura de la Function: senda B ajustada = continuidad + palancas en rampa por madurez (T2, T3)
    g_cont = continuidad.get("crecimiento_real_ancla_anual")
    if g_cont is None:
        g_cont = 0.0
    amplitud = cfg_t["continuidad_amplitud"]
    meses = {p.get("id"): _num(p.get("tiempo_a_maduracion_meses")) or 0 for p in palancas}
    ajustada = {}
    for caso, g in (("bajo", g_cont - amplitud), ("medio", g_cont), ("alto", g_cont + amplitud)):
        pesos = cfg_t["pesos_madurez"][caso]
        tray = []
        for k in range(1, n + 1):
            valor = base_ancla * (1 + g) ** k
            for pid, d in deltas.items():
                rampa = 1.0 if meses[pid] <= 0 else min(1.0, 12 * k / meses[pid])
                valor += d * pesos[madurez_por_id.get(pid, "TRANSFORMACION")] * rampa
            tray.append({"anio": anio_base + k, "valor": _r(valor, 2)})
        ajustada[caso] = {"tasa_continuidad": _r(g, 6), "trayectoria": tray}
    senda_a_n = _r(base_ancla * (1 + g_cont) ** n, 2)
    if a_n is not None and b_n is not None and b_n < a_n:
        reg.conceptual("SENDA_B_BAJO_A", f"La senda B del agente ({b_n}) queda por debajo de su senda A ({a_n}) al año N")
    reg.conceptual("USD_CONSTANTES", "Puente y sendas en USD del año base; la valoración decide cómo llevarlos a nominal")

    # 9. Banderas del scorecard sin respuesta (C15)
    sc = _dict(payload.get("scorecard"))
    atendidos = {g.get("indicador_id") for g in brechas} | \
                {_dict(p.get("origen")).get("indicador_id") for p in palancas} | \
                {_dict(f.get("origen")).get("indicador") for f in _lista(res.get("palancas_fuera_del_puente"))} | \
                {_dict(f.get("origen")).get("indicador_id") for f in _lista(res.get("palancas_fuera_del_puente"))}
    eliminatorias = [a.get("indicador_id") for a in _lista(sc.get("alertas_eliminatorias"))]
    sin_respuesta = [i for i in list(dict.fromkeys(_lista(sc.get("banderas_rojas")) + eliminatorias)) if i not in atendidos]
    for i in sin_respuesta:
        reg.conceptual("BANDERA_NO_ATENDIDA", f"La bandera de '{i}'" + (" (alerta eliminatoria)" if i in eliminatorias else "")
                       + " no aparece en ninguna brecha ni palanca")

    # 10. Número y clase de palancas. Menos de tres sigue siendo evidencia insuficiente (T5); el rango del plan
    # (planificador v1.7: [4, 6]) y la palanca de mecanismo obligatoria se reportan sin reintento.
    if len(palancas) < 3:
        reg.conceptual("MENOS_DE_TRES_PALANCAS", f"La tesis trae {len(palancas)} palancas: evidencia insuficiente")
    rango = [int(x) for x in (_num(v) for v in _lista(payload.get("rango_de_palancas"))) if x]
    minimo, maximo = (rango[0], rango[-1]) if len(rango) >= 2 else tuple(cfg_t["rango_de_palancas"])
    if not minimo <= len(palancas) <= maximo:
        reg.conceptual("PALANCAS_FUERA_DE_RANGO", f"La tesis trae {len(palancas)} palancas y el plan pide de {minimo} "
                                                  f"a {maximo}")
    if palancas and "mecanismo" not in clase_por_id.values():
        reg.conceptual("SIN_PALANCA_DE_MECANISMO", "Todas las palancas son de recuperación: el plan exige al menos una "
                                                   "de mecanismo o la razón de por qué ninguna se defiende")

    # 11. Clasificación
    reintentar = bool(reg.pendientes) and intento < max_intentos
    motivo = ""
    if reintentar:
        motivo = (f"Se repite el agente (intento {intento + 1} de {max_intentos}) porque la evaluación encontró "
                  f"{len(reg.pendientes)} incumplimiento(s) de reglas del prompt: " +
                  " | ".join(f"[{p['codigo']}] {p['elemento']}: {p['detalle']}. Corregir: {p['que_corregir']}"
                             for p in reg.pendientes))
    pct_np = ma["pct_delta_no_probado"]
    if reg.pendientes or len(palancas) < 3 or total <= 0:
        evidencia = "insuficiente"
    elif pct_np is not None and pct_np >= cfg_t["umbral_especulativa"]:
        evidencia = "especulativa"
    else:
        evidencia = "solida"
    materiales = []
    if not reintentar:
        materiales += [{"tipo": "pendiente_sin_resolver", "detalle": f"[{p['codigo']}] {p['elemento']}: {p['detalle']}"}
                       for p in reg.pendientes]
    materiales += [{"tipo": "bandera_no_atendida", "detalle": c["detalle"]} for c in reg.conceptuales
                   if c["codigo"] == "BANDERA_NO_ATENDIDA"]
    if supera:
        justificacion = pu.get("justificacion_si_supera") or "la que el agente dejó en los supuestos de sus palancas"
        materiales.append({"tipo": "supera_pico", "detalle": f"Margen implícito {_r(margen_n * 100, 1)} % sobre el pico "
                                                              f"propio {_r(mejor_margen['valor'] * 100, 1)} % "
                                                              f"({mejor_margen.get('anio')}); justificación: {justificacion}. "
                                                              "Sin paso B, lo revisa una persona"})
    if continuidad.get("crecimiento_real_ancla_anual") is not None and continuidad["crecimiento_real_ancla_anual"] < 0:
        materiales.append({"tipo": "senda_A_cae", "detalle": f"La ancla cae {_r(continuidad['crecimiento_real_ancla_anual'] * 100, 2)} % "
                                                             "real por año sin palancas"})
    # tesis_especulativa no es brecha material (prompt v1.2): es un dato para el precio, y va en evidencia y en la
    # marca de entrega_a_valoracion.
    materiales += [{"tipo": "inversion", "detalle": c["detalle"]} for c in reg.conceptuales
                   if c["codigo"] in ("INVERSION_NO_DECLARADA", "INTENSIDAD_DE_CAPITAL")]

    _sub(res, "entrega_a_valoracion")["tesis_especulativa"] = evidencia == "especulativa"
    return {
        "version_tesis": VERSION_TESIS,
        "evaluacion": {
            "intento": intento, "max_intentos": max_intentos,
            "estado": "con_pendientes" if reintentar else "evaluada",
            "motivo_reintento": motivo,
            "pendientes": reg.pendientes,
            "evidencia": evidencia,
            "brechas_materiales": materiales,
            "advertencias": reg.advertencias,
            "advertencias_conceptuales": reg.conceptuales,
            "resumen": {"premio_maximo_teorico": _r(premio, 2),
                        "brechas_fuera_del_resultado": {k: _r(v, 2) for k, v in premio_fuera.items()},
                        "delta_total": _r(total, 2), "ancla_base": base_ancla, "ancla_llegada": _r(llegada, 2),
                        "veredicto_margen": pu.get("veredicto"), "pct_delta_no_probado": pct_np,
                        "palancas": len(palancas),
                        "palancas_por_clase": {c: sum(1 for v in clase_por_id.values() if v == c)
                                               for c in ("recuperacion", "mecanismo")},
                        "capa_adicional_delta": _r(capa_total, 2)},
        },
        "lecturas_function": {
            "senda_B_ajustada": ajustada,
            "senda_A_continuidad_anio_n": senda_a_n,
            "tasa_B_implicita_del_puente": _r(tasa_b_implicita, 6),
            "nota": ("Lectura propia de la Function (decisiones T2 y T3): continuidad + palancas en rampa por meses de "
                     "maduración, ponderadas por madurez según config/tesis.json. No reemplaza la senda B del agente."),
        },
        "tesis": res,
    }
